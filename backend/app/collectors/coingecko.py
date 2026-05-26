"""
Collector CoinGecko Demo API (free tier).
Coleta: dominância BTC/ETH + top setores por market cap.
Intervalo: 10 min (dominância) / 15 min (categorias).
Rate limit: 30 req/min → guard em 24/min.
"""

from __future__ import annotations

import asyncio

import httpx
from loguru import logger

from app.cache.rate_limit import RateLimitGuard
from app.collectors.store import market_store
from app.config import settings

_BASE_URL = "https://api.coingecko.com/api/v3"
_TIMEOUT = 15.0
_INTERVAL_DOMINANCE = 600    # 10 min
_INTERVAL_CATEGORIES = 900   # 15 min
_TOP_SECTORS_N = 10

_guard = RateLimitGuard("coingecko", per_minute=30)


def _headers() -> dict[str, str]:
    h: dict[str, str] = {"accept": "application/json"}
    if settings.coingecko_api_key:
        h["x-cg-demo-api-key"] = settings.coingecko_api_key
    return h


async def _fetch_dominance(client: httpx.AsyncClient) -> dict | None:
    if not await _guard.acquire():
        return None
    try:
        resp = await client.get(f"{_BASE_URL}/global", headers=_headers(), timeout=_TIMEOUT)
        resp.raise_for_status()
        pct = resp.json()["data"]["market_cap_percentage"]
        return {
            "btc": round(pct.get("btc", 0), 2),
            "eth": round(pct.get("eth", 0), 2),
        }
    except Exception as exc:
        logger.warning(f"[coingecko] dominância: {exc}")
        return None


async def _fetch_categories(client: httpx.AsyncClient) -> list[dict] | None:
    if not await _guard.acquire():
        return None
    try:
        resp = await client.get(
            f"{_BASE_URL}/coins/categories",
            headers=_headers(),
            timeout=_TIMEOUT,
        )
        resp.raise_for_status()
        data = resp.json()
        top = sorted(data, key=lambda x: x.get("market_cap") or 0, reverse=True)
        return [
            {
                "id":          cat.get("id", ""),
                "name":        cat.get("name", ""),
                "change_24h":  round(cat.get("market_cap_change_24h") or 0, 2),
                "market_cap":  cat.get("market_cap") or 0,
            }
            for cat in top[:_TOP_SECTORS_N]
        ]
    except Exception as exc:
        logger.warning(f"[coingecko] categorias: {exc}")
        return None


async def _dominance_loop(client: httpx.AsyncClient) -> None:
    while True:
        dominance = await _fetch_dominance(client)
        if dominance:
            current = market_store.dominance() or {}
            current["btc_pct"] = dominance["btc"]
            current["eth_pct"] = dominance["eth"]
            await market_store.set_dominance(current)
            logger.info(f"[coingecko] dominância BTC={dominance['btc']}% ETH={dominance['eth']}%")
        await asyncio.sleep(_INTERVAL_DOMINANCE)


async def _categories_loop(client: httpx.AsyncClient) -> None:
    await asyncio.sleep(30)  # pequeno offset para não bater junto com dominância
    while True:
        categories = await _fetch_categories(client)
        if categories:
            current = market_store.dominance() or {}
            current["top_sectors"] = categories
            await market_store.set_dominance(current)
            logger.info(f"[coingecko] {len(categories)} setores atualizados")
        await asyncio.sleep(_INTERVAL_CATEGORIES)


async def run_coingecko_collector() -> None:
    """Inicia os loops de dominância e categorias em paralelo."""
    if not settings.coingecko_api_key:
        logger.warning("[coingecko] COINGECKO_API_KEY não configurada — collector desativado")
        return

    logger.info("[coingecko] collector iniciado")
    limits = httpx.Limits(max_keepalive_connections=5, max_connections=10, keepalive_expiry=30)
    async with httpx.AsyncClient(limits=limits) as client:
        await asyncio.gather(
            _dominance_loop(client),
            _categories_loop(client),
        )
