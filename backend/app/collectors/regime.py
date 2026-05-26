"""
Collector Regime API (getregime.com).
Retorna regime de mercado (BULL/BEAR/CHOP) para BTC e ETH.
Intervalo: 15 min. Rate limit: 500/dia → guard em 400/dia.

⚠️  Verifique o endpoint exato na documentação de getregime.com
    ao ativar sua chave gratuita. O padrão implementado aqui é:
    GET {BASE_URL}/regime?symbol=BTC  com  Authorization: Bearer {key}
"""

from __future__ import annotations

import asyncio

import httpx
from loguru import logger

from app.cache.rate_limit import RateLimitGuard
from app.collectors.store import market_store
from app.config import settings

_BASE_URL = "https://api.getregime.com"
_TIMEOUT = 15.0
_INTERVAL = 900  # 15 min
_SYMBOLS = ("BTC", "ETH")

_guard = RateLimitGuard("regime", per_day=500)


def _headers() -> dict[str, str]:
    return {
        "accept": "application/json",
        "Authorization": f"Bearer {settings.regime_api_key}",
    }


async def _fetch_regime(client: httpx.AsyncClient, symbol: str) -> dict | None:
    """Faz GET /regime?symbol={symbol} e retorna o resultado normalizado."""
    if not await _guard.acquire():
        return None
    try:
        resp = await client.get(
            f"{_BASE_URL}/regime",
            params={"symbol": symbol},
            headers=_headers(),
            timeout=_TIMEOUT,
        )
        resp.raise_for_status()
        data = resp.json()

        # Normaliza campos comuns de respostas de API de regime
        regime = (
            data.get("regime")
            or data.get("classification")
            or data.get("status")
            or "UNKNOWN"
        )
        confidence = data.get("confidence") or data.get("score") or 0.0

        return {
            "regime":     str(regime).upper(),
            "confidence": round(float(confidence), 3),
            "raw":        data,
        }
    except httpx.HTTPStatusError as exc:
        logger.warning(f"[regime] HTTP {exc.response.status_code} para {symbol}")
        return None
    except Exception as exc:
        logger.warning(f"[regime] {symbol}: {exc}")
        return None


async def run_regime_collector() -> None:
    """Polling a cada 15 min para BTC e ETH."""
    if not settings.regime_api_key:
        logger.warning("[regime] REGIME_API_KEY não configurada — collector desativado")
        return

    logger.info("[regime] collector iniciado")
    limits = httpx.Limits(max_keepalive_connections=5, max_connections=10, keepalive_expiry=30)
    async with httpx.AsyncClient(limits=limits) as client:
        while True:
            result: dict[str, dict] = {}
            for sym in _SYMBOLS:
                data = await _fetch_regime(client, sym)
                if data:
                    result[sym.lower()] = data
                    logger.info(
                        f"[regime] {sym} → {data['regime']} "
                        f"(confidence={data['confidence']})"
                    )
            if result:
                await market_store.set_regime(result)
            await asyncio.sleep(_INTERVAL)
