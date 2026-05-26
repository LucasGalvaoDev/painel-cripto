"""
Collector Sharpe Terminal (sharpe.ai).
Coleta: liquidações multi-exchange (Binance, Bybit, OKX, dYdX…).
OI continua vindo da Binance via binance_rest.py.
Intervalo: 10 min.
Rate limit: 10K/mês ≈ 333/dia → guard em 266/dia.

Budget: 2 símbolos × 1 endpoint × 144 polls/dia = 288 req/dia
→ guard bloqueia ao atingir 266 (fim do dia), reseta meia-noite.

⚠️  Verifique os endpoints na documentação de sharpe.ai ao ativar sua chave.
    Os caminhos abaixo seguem o padrão REST observado na v1 da API deles.
"""

from __future__ import annotations

import asyncio

import httpx
from loguru import logger

from app.cache.rate_limit import RateLimitGuard
from app.collectors.store import market_store
from app.config import settings

_BASE_URL = "https://api.sharpe.ai"
_TIMEOUT = 15.0
_INTERVAL = 600        # 10 min
_SYMBOLS = ("BTC", "ETH")

# 10K/mês → 333/dia → guard em 80% = 266/dia
_guard = RateLimitGuard("sharpe", per_day=333)


def _headers() -> dict[str, str]:
    return {
        "accept": "application/json",
        "x-api-key": settings.sharpe_api_key,
    }


async def _fetch_liquidations(client: httpx.AsyncClient, symbol: str) -> dict | None:
    """
    GET /v1/metrics/liquidations?symbol={symbol}
    Retorna resumo de liquidações das últimas 24h em USD, por exchange.
    """
    if not await _guard.acquire():
        return None
    try:
        resp = await client.get(
            f"{_BASE_URL}/v1/metrics/liquidations",
            params={"symbol": symbol},
            headers=_headers(),
            timeout=_TIMEOUT,
        )
        resp.raise_for_status()
        data = resp.json()

        long_liq  = float(data.get("long_liquidations_24h") or data.get("longLiq24h") or 0)
        short_liq = float(data.get("short_liquidations_24h") or data.get("shortLiq24h") or 0)
        total     = float(
            data.get("total_liquidations_24h")
            or data.get("totalLiq24h")
            or (long_liq + short_liq)
        )
        exchanges = data.get("exchanges") or data.get("breakdown") or {}

        return {
            "symbol":    symbol,
            "long_24h":  long_liq,
            "short_24h": short_liq,
            "total_24h": total,
            "exchanges": {
                k: float(v) if isinstance(v, (int, float)) else v
                for k, v in exchanges.items()
            },
        }
    except httpx.HTTPStatusError as exc:
        logger.warning(f"[sharpe] liquidações {symbol}: HTTP {exc.response.status_code}")
        return None
    except Exception as exc:
        logger.warning(f"[sharpe] liquidações {symbol}: {exc}")
        return None


async def run_sharpe_collector() -> None:
    """A cada 10 min coleta liquidações multi-exchange para BTC e ETH."""
    if not settings.sharpe_api_key:
        logger.warning("[sharpe] SHARPE_API_KEY não configurada — collector desativado")
        return

    logger.info("[sharpe] collector iniciado")
    limits = httpx.Limits(max_keepalive_connections=5, max_connections=10, keepalive_expiry=30)
    async with httpx.AsyncClient(limits=limits) as client:
        while True:
            for sym in _SYMBOLS:
                liq = await _fetch_liquidations(client, sym)
                if liq:
                    await market_store.set_liquidations(sym, liq)
                    logger.info(
                        f"[sharpe] Liq {sym} 24h=${liq['total_24h']:,.0f} "
                        f"(long=${liq['long_24h']:,.0f} short=${liq['short_24h']:,.0f})"
                    )

            await asyncio.sleep(_INTERVAL)
