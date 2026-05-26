"""
Collector Fear & Greed.
Primário : Alternative.me  (sem chave, sem limite estrito)
Fallback  : CoinyBubble    (sem chave — endpoint verificado abaixo)
Intervalo : 5 min.
"""

from __future__ import annotations

import asyncio

import httpx
from loguru import logger

from app.collectors.store import market_store

_TIMEOUT = 10.0
_INTERVAL = 300  # 5 min

# Alternative.me — API pública e bem documentada
_ALT_ME_URL = "https://api.alternative.me/fng/?limit=1"

# CoinyBubble — endpoint baseado na API pública deles
_COINYBUBBLE_URL = "https://coinybubble.com/api/v1/fear-greed-index"


async def _fetch_alternative_me(client: httpx.AsyncClient) -> dict | None:
    try:
        resp = await client.get(_ALT_ME_URL, timeout=_TIMEOUT)
        resp.raise_for_status()
        entry = resp.json()["data"][0]
        return {
            "value":          int(entry["value"]),
            "classification": entry["value_classification"],
            "source":         "alternative.me",
        }
    except Exception as exc:
        logger.debug(f"[sentiment] alternative.me: {exc}")
        return None


async def _fetch_coinybubble(client: httpx.AsyncClient) -> dict | None:
    try:
        resp = await client.get(_COINYBUBBLE_URL, timeout=_TIMEOUT)
        resp.raise_for_status()
        data = resp.json()

        # Tenta formatos comuns de resposta
        value = (
            data.get("value")
            or data.get("fear_greed_index")
            or data.get("index")
        )
        classification = (
            data.get("classification")
            or data.get("label")
            or data.get("sentiment")
            or ""
        )
        if value is None:
            return None
        return {
            "value":          int(value),
            "classification": str(classification),
            "source":         "coinybubble",
        }
    except Exception as exc:
        logger.debug(f"[sentiment] coinybubble: {exc}")
        return None


async def _fetch_fear_greed(client: httpx.AsyncClient) -> dict | None:
    """Tenta Alternative.me primeiro, depois CoinyBubble."""
    result = await _fetch_alternative_me(client)
    if result:
        return result
    result = await _fetch_coinybubble(client)
    return result


async def run_sentiment_collector() -> None:
    """Polling a cada 5 min para Fear & Greed global."""
    logger.info("[sentiment] collector iniciado")
    limits = httpx.Limits(max_keepalive_connections=5, max_connections=10, keepalive_expiry=30)
    async with httpx.AsyncClient(limits=limits) as client:
        while True:
            data = await _fetch_fear_greed(client)
            if data:
                await market_store.set_sentiment(data)
                logger.info(
                    f"[sentiment] F&G={data['value']} "
                    f"({data['classification']}) via {data['source']}"
                )
            else:
                logger.warning("[sentiment] ambas as fontes falharam")
            await asyncio.sleep(_INTERVAL)
