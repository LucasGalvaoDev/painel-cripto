import asyncio
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import ORJSONResponse
from loguru import logger

from app.api.routes import router
from app.api.websocket import broadcast_loop, ws_router
from app.cache.redis_client import close_redis
from app.collectors.binance_rest import fetch_all_futures_symbols, run_rest_collector
from app.collectors.binance_ws import run_ws_collector
from app.collectors.coingecko import run_coingecko_collector
from app.collectors.regime import run_regime_collector
from app.collectors.sentiment import run_sentiment_collector
from app.collectors.store import market_store
from app.config import settings
from app.score.precomputed import snapshot_worker, get_snapshots, get_overview

_tasks: list[asyncio.Task] = []


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    symbols = settings.watchlist_symbols
    if not symbols:
        symbols = await fetch_all_futures_symbols()
    logger.info(f"Painel 2.0 iniciando | {len(symbols)} ativos")

    _tasks.append(asyncio.create_task(run_rest_collector(symbols),    name="rest-collector"))
    _tasks.append(asyncio.create_task(run_ws_collector(symbols),      name="ws-collector"))
    _tasks.append(asyncio.create_task(run_sentiment_collector(),      name="sentiment-collector"))
    _tasks.append(asyncio.create_task(run_coingecko_collector(),      name="coingecko-collector"))
    _tasks.append(asyncio.create_task(run_regime_collector(),         name="regime-collector"))
    _tasks.append(asyncio.create_task(snapshot_worker(),              name="snapshot-worker"))
    _tasks.append(asyncio.create_task(broadcast_loop(),               name="ws-broadcast"))

    yield

    logger.info("Encerrando collectors...")
    for t in _tasks:
        t.cancel()
    await asyncio.gather(*_tasks, return_exceptions=True)
    await close_redis()
    logger.info("Painel 2.0 encerrado.")


app = FastAPI(
    title="Painel 2.0",
    version="0.1.0",
    description="Painel de análise de criptomoedas em tempo real",
    lifespan=lifespan,
    default_response_class=ORJSONResponse,
)

app.add_middleware(GZipMiddleware, minimum_size=1000, compresslevel=4)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
app.include_router(ws_router)


@app.get("/health", tags=["Sistema"])
async def health() -> dict:
    symbols = market_store.active_symbols()
    return {
        "status":             "ok",
        "version":            "0.1.0",
        "ativos_com_ticker":  len(symbols),
        "symbols":            symbols[:5],
        "sentiment":          market_store.sentiment(),
        "regime":             market_store.regime(),
        "dominance_btc_pct":  (market_store.dominance() or {}).get("btc_pct"),
    }


# ── Debug (controlado por DEBUG_MODE=true) ────────────────────────────────────

if settings.debug_mode:
    @app.get("/api/debug/snapshot/{symbol}", tags=["Debug"])
    async def debug_snapshot(symbol: str) -> dict:
        sym = symbol.upper()
        return {
            "symbol":       sym,
            "ticker":       market_store.ticker(sym),
            "oi":           market_store.oi(sym),
            "lsr":          market_store.lsr(sym),
            "funding":      market_store.funding(sym),
            "klines_count": market_store.klines_count(sym),
            "liquidations": market_store.liquidations(sym.replace("USDT", "")),
        }

    @app.get("/api/debug/cache", tags=["Debug"])
    async def debug_cache() -> dict:
        import app.score.precomputed as pre
        return {
            "cache_keys":     list(pre._cache.keys()),
            "cache_1h_len":   len(pre._cache.get("1h", [])),
            "overview_set":   pre._overview is not None,
            "ready_is_set":   pre._ready.is_set(),
            "get_snapshots_1h_len": len(get_snapshots("1h") or []),
            "get_overview_set":     get_overview() is not None,
        }

    @app.get("/api/debug/klines/{symbol}/{timeframe}", tags=["Debug"])
    async def debug_klines(symbol: str, timeframe: str) -> dict:
        sym = symbol.upper()
        klines = market_store.klines(sym, timeframe)
        return {
            "symbol":    sym,
            "timeframe": timeframe,
            "total":     len(klines),
            "last_5":    klines[-5:],
        }
