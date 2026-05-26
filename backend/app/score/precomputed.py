"""
Worker de pré-computação de snapshots.

Processa símbolos em batches de _BATCH_SIZE para liberar o event loop
entre cada batch — requests REST completam em <100ms mesmo durante computo.
"""
from __future__ import annotations

import asyncio
import time
from typing import TYPE_CHECKING

from loguru import logger

from app.collectors.store import market_store
from app.score.overview import build_overview
from app.score.snapshot import build_asset_snapshot, update_prev_state

if TYPE_CHECKING:
    pass

_cache: dict[str, list[dict]] = {}   # tf -> snapshots
_updated_at: dict[str, float] = {}   # tf -> monotonic timestamp
_ready: asyncio.Event = asyncio.Event()  # sinaliza quando 1h está pronto
_overview: dict | None = None        # cache do Mapa dos Tubarões

_INTERVAL    = 60.0   # segundos entre ciclos
_MIN_SYMBOLS = 50     # aguarda esse mínimo antes de iniciar
_BATCH_SIZE  = 50     # símbolos por batch (libera GIL entre batches)
_TFS_EAGER   = ("1h", "15m", "30m", "4h", "1d", "5m", "1m")


def get_snapshots(tf: str = "1h") -> list[dict] | None:
    """Retorna snapshots pré-computados, ou None se ainda não prontos."""
    return _cache.get(tf) or None


def get_overview() -> dict | None:
    """Retorna overview pré-computado, ou None se ainda não pronto."""
    return _overview


async def wait_ready(timeout: float = 90.0) -> bool:
    """Aguarda o 1h estar pronto. Retorna True se ok, False se timeout."""
    try:
        await asyncio.wait_for(asyncio.shield(_ready.wait()), timeout=timeout)
        return True
    except asyncio.TimeoutError:
        return False


def _compute_batch(symbols: list[str], tf: str) -> list[dict]:
    """Computa snapshots para um batch de símbolos (roda em thread pool)."""
    result = []
    for sym in symbols:
        snap = build_asset_snapshot(sym, tf)
        if snap:
            result.append(snap)
    return result


async def _build_tf_batched(tf: str, loop: asyncio.AbstractEventLoop) -> list[dict]:
    """
    Computa snapshots de TODOS os símbolos para o TF dado,
    em batches de _BATCH_SIZE — libera o event loop entre cada batch.
    """
    symbols = market_store.active_symbols()
    result: list[dict] = []
    for i in range(0, len(symbols), _BATCH_SIZE):
        batch = symbols[i : i + _BATCH_SIZE]
        batch_result = await loop.run_in_executor(None, _compute_batch, batch, tf)
        result.extend(batch_result)
    return result


async def snapshot_worker() -> None:
    """
    Task de background iniciada pelo lifespan do FastAPI.
    Processa cada TF em batches de _BATCH_SIZE símbolos,
    liberando o event loop entre cada batch.
    """
    logger.info("[snapshot-worker] aguardando dados iniciais...")
    while len(market_store.active_symbols()) < _MIN_SYMBOLS:
        await asyncio.sleep(5)

    logger.info(
        f"[snapshot-worker] iniciando | {len(market_store.active_symbols())} ativos | "
        f"TFs: {_TFS_EAGER} | batch={_BATCH_SIZE}"
    )

    loop = asyncio.get_event_loop()

    while True:
        t0 = time.monotonic()
        global _overview

        # Captura estado de OI/LSR antes de iniciar — garante delta consistente
        # para todos os TFs do ciclo (evita que TFs subsequentes vejam delta ≈ 0)
        update_prev_state()

        for tf in _TFS_EAGER:
            try:
                snaps = await _build_tf_batched(tf, loop)
                if snaps:
                    _cache[tf] = snaps
                    _updated_at[tf] = time.monotonic()
                    if tf == "1h":
                        # Overview logo após 1h — dados mais relevantes prontos
                        try:
                            ov = await loop.run_in_executor(None, build_overview)
                            if ov:
                                _overview = ov
                        except Exception as exc:
                            logger.error(f"[snapshot-worker] erro overview: {exc}")
                        if not _ready.is_set():
                            _ready.set()
                            logger.info("[snapshot-worker] 1h + overview prontos — endpoints desbloqueados")
            except Exception as exc:
                logger.error(f"[snapshot-worker] erro tf={tf}: {exc}")

        # Atualiza overview ao final do ciclo (dados frescos de todos os TFs)
        try:
            ov = await loop.run_in_executor(None, build_overview)
            if ov:
                _overview = ov
        except Exception as exc:
            logger.error(f"[snapshot-worker] erro overview final: {exc}")

        elapsed = time.monotonic() - t0
        logger.info(
            f"[snapshot-worker] {elapsed:.1f}s | "
            f"cache: {list(_cache.keys())} | overview={'ok' if _overview else 'none'} | "
            f"1h={len(_cache.get('1h', []))} ativos"
        )

        await asyncio.sleep(max(10.0, _INTERVAL - elapsed))
