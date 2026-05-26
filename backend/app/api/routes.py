"""
Endpoints REST do Painel 2.0.
Todos os dados vêm do MarketStore (em memória) — sem I/O aqui.
"""

from __future__ import annotations

import asyncio
import time

from fastapi import APIRouter

from app.cache.redis_client import cache_get, cache_set
from app.collectors.store import market_store
from app.indicators.ta import calc_volume_anomaly, klines_to_df
from app.score.overview import build_overview
from app.score.precomputed import get_overview, get_snapshots, wait_ready
from app.score.snapshot import build_all_snapshots

router = APIRouter(prefix="/api", tags=["API"])

_SNAP_TTL     = 30   # segundos — alinhado com o broadcast do WebSocket
_OVERVIEW_TTL = 15

# Fallback in-memory cache quando Redis não está disponível
_mem_cache: dict[str, tuple[object, float]] = {}


async def _snapshots(tf: str) -> list[dict]:
    """
    Retorna snapshots na ordem de prioridade:
    1. Cache do worker (instantâneo)
    2. Aguarda worker se 1h ainda não pronto
    3. Redis fallback
    4. In-memory fallback
    5. Computa em executor (não bloqueia o event loop)
    """
    # 1. Worker pré-computou → retorna imediatamente
    precomputed = get_snapshots(tf)
    if precomputed is not None:
        return precomputed

    # 2. Para tf=1h, aguarda worker (evita computação dupla)
    if tf == "1h":
        await wait_ready(timeout=90.0)
        precomputed = get_snapshots(tf)
        if precomputed is not None:
            return precomputed

    key = f"snapshots:{tf}"

    # 3. Redis
    cached = await cache_get(key)
    if cached is not None:
        return cached  # type: ignore[return-value]

    # 4. In-memory fallback
    if key in _mem_cache:
        data, ts = _mem_cache[key]
        if time.monotonic() - ts < _SNAP_TTL:
            return data  # type: ignore[return-value]

    # 5. Computa em executor — event loop fica livre durante os ~67s
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(None, build_all_snapshots, tf)
    await cache_set(key, result, _SNAP_TTL)
    _mem_cache[key] = (result, time.monotonic())
    return result

_RANGE_PHASES = frozenset({"RANGE", "ACCUMULATION_HINT", "DISTRIBUTION_HINT"})


# ── Mapa dos Tubarões ─────────────────────────────────────────────────────────

@router.get("/market/overview")
async def market_overview() -> dict:
    """
    Dados globais para o Mapa dos Tubarões:
    regime, F&G, dominância BTC, BTC/ETH resumo, liquidações, anomalias de volume.
    """
    # 1. Worker pré-computou → retorna imediatamente
    precomputed = get_overview()
    if precomputed is not None:
        return precomputed

    # 2. Redis
    cached = await cache_get("overview")
    if cached is not None:
        return cached  # type: ignore[return-value]

    # 3. In-memory fallback
    if "overview" in _mem_cache:
        data, ts = _mem_cache["overview"]
        if time.monotonic() - ts < _OVERVIEW_TTL:
            return data  # type: ignore[return-value]

    # 4. Computa em executor — não bloqueia o event loop
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(None, build_overview)
    await cache_set("overview", result, _OVERVIEW_TTL)
    _mem_cache["overview"] = (result, time.monotonic())
    return result


# ── Gatilho Tático ────────────────────────────────────────────────────────────

@router.get("/gatilho/long")
async def gatilho_long(tf: str = "1h") -> list:
    """Top Long: RSI >= 60 no TF selecionado, ordenado por RSI decrescente."""
    snaps = await _snapshots(tf)
    longs = [
        s for s in snaps
        if (rsi := (s.get("rsi_tf") or {}).get(tf)) is not None and rsi >= 60
    ]
    return sorted(longs, key=lambda x: (x.get("rsi_tf") or {}).get(tf, 0), reverse=True)[:20]


@router.get("/gatilho/short")
async def gatilho_short(tf: str = "1h") -> list:
    """Top Short: RSI <= 40 no TF selecionado, ordenado por RSI crescente."""
    snaps = await _snapshots(tf)
    shorts = [
        s for s in snaps
        if (rsi := (s.get("rsi_tf") or {}).get(tf)) is not None and rsi <= 40
    ]
    return sorted(shorts, key=lambda x: (x.get("rsi_tf") or {}).get(tf, 100))[:20]


@router.get("/gatilho/lateral")
async def gatilho_lateral(tf: str = "1h") -> list:
    """Mercado Lateral: fase RANGE/ACCUMULATION_HINT/DISTRIBUTION_HINT, ordenado por quality."""
    snaps = await _snapshots(tf)
    lateral = [s for s in snaps if s.get("phase") in _RANGE_PHASES]
    return sorted(lateral, key=lambda x: x.get("quality", 0), reverse=True)[:20]


# ── Tabela de Ativos ──────────────────────────────────────────────────────────

@router.get("/assets")
async def assets(tf: str = "1h") -> list:
    """Tabela completa: todos os ativos com score, RSI multi-tf, derivativos."""
    return await _snapshots(tf)


# ── Força Relativa vs BTC ─────────────────────────────────────────────────────

@router.get("/forca-relativa")
async def forca_relativa(tf: str = "1h") -> list:
    """Força relativa vs BTC, ordenado do mais forte ao mais fraco."""
    snaps = await _snapshots(tf)
    with_force = [s for s in snaps if s.get("force_vs_btc") is not None]
    return sorted(with_force, key=lambda x: x.get("force_vs_btc", 0), reverse=True)


# ── Sparkline ─────────────────────────────────────────────────────────────────

@router.get("/sparkline/{symbol}")
async def sparkline(symbol: str, tf: str = "1h", n: int = 50) -> list[float]:
    """Últimos N preços de fechamento para sparkline (n entre 10 e 200)."""
    n = max(10, min(n, 200))
    kls = market_store.klines(symbol.upper(), tf)
    return [float(k["close"]) for k in kls[-n:] if "close" in k]
