import asyncio
import json

import websockets
from loguru import logger

from app.collectors.store import market_store
from app.models.schemas import TIMEFRAMES

WS_BASE = "wss://fstream.binance.com/stream"
MAX_BACKOFF     = 60   # segundos máximos entre reconexões
STREAMS_PER_CONN = 200  # limite seguro por conexão (Binance aceita até 1024)


def _build_stream_urls(symbols: list[str]) -> list[str]:
    """Divide os streams em blocos de STREAMS_PER_CONN para evitar HTTP 414."""
    all_streams: list[str] = []
    for sym in symbols:
        s = sym.lower()
        all_streams.append(f"{s}@miniTicker")
        for tf in TIMEFRAMES:
            all_streams.append(f"{s}@kline_{tf}")

    urls: list[str] = []
    for i in range(0, len(all_streams), STREAMS_PER_CONN):
        chunk = all_streams[i : i + STREAMS_PER_CONN]
        urls.append(f"{WS_BASE}?streams={'/'.join(chunk)}")
    return urls


def _parse_kline(k: dict) -> dict:
    return {
        "open_time": k["t"],
        "open":      float(k["o"]),
        "high":      float(k["h"]),
        "low":       float(k["l"]),
        "close":     float(k["c"]),
        "volume":    float(k["v"]),
        "close_time": k["T"],
        "is_closed": k["x"],
    }


async def _handle_message(msg: dict) -> None:
    data  = msg.get("data", {})
    event = data.get("e", "")

    if event == "24hrMiniTicker":
        symbol     = data["s"]
        open_price = float(data["o"])
        close_price = float(data["c"])
        change = round((close_price - open_price) / open_price * 100, 2) if open_price else 0.0
        await market_store.set_ticker(symbol, {
            "symbol":           symbol,
            "price":            close_price,
            "change_24h":       change,
            "high_24h":         float(data["h"]),
            "low_24h":          float(data["l"]),
            "volume_quote_24h": float(data["q"]),
        })

    elif event == "kline":
        symbol = data["s"]
        tf: str = data["k"]["i"]
        await market_store.set_kline(symbol, tf, _parse_kline(data["k"]))


async def _connect_one(url: str, conn_id: int) -> None:
    """Uma conexão WS com backoff exponencial independente."""
    backoff = 1
    while True:
        try:
            async with websockets.connect(
                url,
                ping_interval=20,
                ping_timeout=10,
                open_timeout=15,
            ) as ws:
                backoff = 1
                logger.debug(f"[ws-{conn_id}] conectado")
                async for raw in ws:
                    msg = json.loads(raw)
                    await _handle_message(msg)

        except asyncio.CancelledError:
            logger.debug(f"[ws-{conn_id}] encerrado")
            break
        except Exception as e:
            logger.debug(f"[ws-{conn_id}] desconectado: {e}. Reconectando em {backoff}s...")
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, MAX_BACKOFF)


async def run_ws_collector(symbols: list[str]) -> None:
    urls = _build_stream_urls(symbols)
    total_streams = len(symbols) * (1 + len(TIMEFRAMES))
    logger.info(
        f"WS iniciando: {len(symbols)} ativos, "
        f"{total_streams} streams, {len(urls)} conexões"
    )

    tasks = [
        asyncio.create_task(_connect_one(url, i), name=f"ws-conn-{i}")
        for i, url in enumerate(urls)
    ]
    try:
        await asyncio.gather(*tasks)
    except asyncio.CancelledError:
        for t in tasks:
            t.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        logger.info("WS collector encerrado.")
