import asyncio
from datetime import datetime

import ccxt.async_support as ccxt
import httpx
from loguru import logger

from app.cache.redis_client import cache_set
from app.collectors.store import market_store
from app.models.schemas import TIMEFRAMES

FUTURES_BASE = "https://fapi.binance.com"
POLL_INTERVAL = 60   # segundos entre cada rodada de polling (OI/LSR/FR)
TICKER_INTERVAL = 15  # segundos entre polls de ticker (fallback quando WS não flui)
KLINE_LIMIT = 200    # velas históricas a buscar no startup
KLINE_SEMAPHORE = 30  # máx de símbolos carregando klines simultaneamente


# ── Descoberta dinâmica de símbolos ─────────────────────────────────────────

async def fetch_all_futures_symbols() -> list[str]:
    """Retorna todos os USDT-M perpétuos ativos na Binance Futures."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        r = await client.get(f"{FUTURES_BASE}/fapi/v1/exchangeInfo")
        r.raise_for_status()
        symbols = [
            s["symbol"] for s in r.json()["symbols"]
            if s["status"] == "TRADING"
            and s["contractType"] == "PERPETUAL"
            and s["quoteAsset"] == "USDT"
        ]
    logger.info(f"Binance Futures: {len(symbols)} USDT perpétuos ativos descobertos")
    return sorted(symbols)


# ── Klines iniciais via CCXT ────────────────────────────────────────────────

async def _fetch_initial_klines_ccxt(
    exchange: ccxt.binanceusdm, symbol: str, sem: asyncio.Semaphore
) -> None:
    """Busca klines históricas para todos os timeframes no startup."""
    # BTC/USDT format expected by CCXT — works for all *USDT perps
    ccxt_symbol = symbol[:-4] + "/USDT"
    async with sem:
        for tf in TIMEFRAMES:
            try:
                rows = await exchange.fetch_ohlcv(ccxt_symbol, tf, limit=KLINE_LIMIT)
                for row in rows:
                    kline = {
                        "open_time": row[0],
                        "open": float(row[1]),
                        "high": float(row[2]),
                        "low": float(row[3]),
                        "close": float(row[4]),
                        "volume": float(row[5]),
                        "close_time": row[0] + 1,
                        "is_closed": True,
                    }
                    await market_store.set_kline(symbol, tf, kline)
            except Exception as e:
                logger.debug(f"Klines {symbol} {tf}: {e}")
        logger.debug(f"Klines carregadas: {symbol}")


# ── Polling REST (OI + LSR + FR) ─────────────────────────────────────────────

async def _poll_oi(client: httpx.AsyncClient, symbol: str) -> None:
    try:
        r = await client.get(
            f"{FUTURES_BASE}/fapi/v1/openInterest",
            params={"symbol": symbol},
        )
        r.raise_for_status()
        data = r.json()
        payload = {
            "symbol": symbol,
            "oi_usdt": float(data["openInterest"]),
            "updated_at": datetime.utcnow().isoformat(),
        }
        await market_store.set_oi(symbol, payload)
        await cache_set(f"oi:{symbol}", payload, ttl=90)
    except Exception as e:
        logger.warning(f"OI {symbol}: {e}")


async def _poll_lsr(client: httpx.AsyncClient, symbol: str) -> None:
    try:
        r = await client.get(
            f"{FUTURES_BASE}/futures/data/globalLongShortAccountRatio",
            params={"symbol": symbol, "period": "5m", "limit": 1},
        )
        r.raise_for_status()
        rows = r.json()
        if not rows:
            return  # símbolo sem dados de LSR — silencioso
        row = rows[0]
        long_pct = float(row["longAccount"])
        short_pct = float(row["shortAccount"])
        payload = {
            "symbol": symbol,
            "long_pct": round(long_pct * 100, 2),
            "short_pct": round(short_pct * 100, 2),
            "ratio": round(long_pct / short_pct, 4) if short_pct else 1.0,
            "updated_at": datetime.utcnow().isoformat(),
        }
        await market_store.set_lsr(symbol, payload)
        await cache_set(f"lsr:{symbol}", payload, ttl=90)
    except httpx.HTTPStatusError:
        pass  # símbolo sem suporte a LSR — normal para minor symbols
    except Exception as e:
        logger.debug(f"LSR {symbol}: {e}")


async def _poll_funding(client: httpx.AsyncClient, symbol: str) -> None:
    try:
        r = await client.get(
            f"{FUTURES_BASE}/fapi/v1/premiumIndex",
            params={"symbol": symbol},
        )
        r.raise_for_status()
        data = r.json()
        payload = {
            "symbol": symbol,
            "rate": float(data["lastFundingRate"]),
            "updated_at": datetime.utcnow().isoformat(),
        }
        await market_store.set_funding(symbol, payload)
        await cache_set(f"fr:{symbol}", payload, ttl=90)
    except Exception as e:
        logger.warning(f"FR {symbol}: {e}")


# ── Ticker REST (fallback quando WS não flui) ────────────────────────────────

async def _poll_tickers(client: httpx.AsyncClient, symbols: set[str]) -> None:
    """Busca 24h ticker para todos os símbolos em uma única chamada REST."""
    try:
        r = await client.get(f"{FUTURES_BASE}/fapi/v1/ticker/24hr")
        r.raise_for_status()
        for item in r.json():
            sym = item.get("symbol", "")
            if sym not in symbols:
                continue
            open_price = float(item["openPrice"])
            last_price = float(item["lastPrice"])
            change = round((last_price - open_price) / open_price * 100, 2) if open_price else 0.0
            payload = {
                "symbol": sym,
                "price": last_price,
                "change_24h": change,
                "high_24h": float(item["highPrice"]),
                "low_24h": float(item["lowPrice"]),
                "volume_quote_24h": float(item["quoteVolume"]),
            }
            await market_store.set_ticker(sym, payload)
        logger.debug(f"Ticker REST poll OK — {len(symbols)} ativos")
    except Exception as e:
        logger.warning(f"Ticker REST poll erro: {e}")


# ── Worker principal ─────────────────────────────────────────────────────────

async def run_rest_collector(symbols: list[str]) -> None:
    sym_set = set(symbols)

    # 1. Carrega klines históricas via CCXT no startup
    exchange = ccxt.binanceusdm({"enableRateLimit": True})
    try:
        logger.info(f"Carregando klines históricas para {len(symbols)} ativos...")
        sem = asyncio.Semaphore(KLINE_SEMAPHORE)
        tasks = [_fetch_initial_klines_ccxt(exchange, sym, sem) for sym in symbols]
        await asyncio.gather(*tasks)
        logger.info(f"Klines históricas carregadas ({len(symbols)} ativos).")
    finally:
        await exchange.close()

    # 2. Loop de polling REST
    limits = httpx.Limits(max_keepalive_connections=50, max_connections=100, keepalive_expiry=30)
    async with httpx.AsyncClient(timeout=15.0, limits=limits) as client:
        # Poll inicial imediato (tickers + OI/LSR/FR)
        await _poll_tickers(client, sym_set)
        init_tasks = []
        for sym in symbols:
            init_tasks.extend([_poll_oi(client, sym), _poll_lsr(client, sym), _poll_funding(client, sym)])
        await asyncio.gather(*init_tasks)
        logger.debug(f"REST poll OK — {len(symbols)} ativos")

        loop = asyncio.get_event_loop()
        last_oi_poll = loop.time()

        while True:
            try:
                await asyncio.sleep(TICKER_INTERVAL)
                now = loop.time()

                await _poll_tickers(client, sym_set)

                if now - last_oi_poll >= POLL_INTERVAL:
                    poll_tasks = []
                    for sym in symbols:
                        poll_tasks.extend([
                            _poll_oi(client, sym),
                            _poll_lsr(client, sym),
                            _poll_funding(client, sym),
                        ])
                    await asyncio.gather(*poll_tasks)
                    logger.debug(f"REST poll OK — {len(symbols)} ativos")
                    last_oi_poll = now

            except asyncio.CancelledError:
                logger.info("REST collector encerrado.")
                break
            except Exception as e:
                logger.warning(f"REST poll erro geral: {e}")
