"""
WebSocket hub — push de atualizações em tempo real para o frontend.

Mensagens enviadas:
  {"type": "tickers",       "data": {symbol: ticker},  "ts": ms}  — a cada 2s
  {"type": "full_snapshot", "data": "<gzip+b64>",       "ts": ms}  — a cada 2s

full_snapshot.data é base64(gzip(orjson({snapshots: {tf: [AssetSnapshot]}, overview: ...})))
O frontend descomprime com DecompressionStream nativo e popula o cache TanStack Query.
"""

from __future__ import annotations

import asyncio
import base64
import gzip
import time

import orjson
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from loguru import logger

from app.collectors.store import market_store
from app.score.precomputed import get_overview, get_snapshots

ws_router = APIRouter()

_TFS = ("1h", "15m", "30m", "4h", "1d", "5m", "1m")


def _build_full_snapshot_b64() -> str | None:
    """
    Serializa + comprime todos os snapshots de todos os TFs.
    Síncrono — deve ser chamado via run_in_executor para não bloquear o event loop.
    Retorna None se nenhum TF estiver pronto ainda.
    """
    snapshots: dict[str, list] = {}
    for tf in _TFS:
        data = get_snapshots(tf)
        if data:
            snapshots[tf] = data
    if not snapshots:
        return None
    raw = orjson.dumps({"snapshots": snapshots, "overview": get_overview()})
    return base64.b64encode(gzip.compress(raw, compresslevel=4)).decode()


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: list[WebSocket] = []

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self._connections.append(ws)
        logger.info(f"[ws] cliente conectado ({len(self._connections)} total)")

    def disconnect(self, ws: WebSocket) -> None:
        if ws in self._connections:
            self._connections.remove(ws)
            logger.info(f"[ws] cliente desconectado ({len(self._connections)} restantes)")

    async def broadcast(self, data: dict) -> None:
        dead: list[WebSocket] = []
        for ws in list(self._connections):
            try:
                await ws.send_json(data)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)

    async def broadcast_text(self, text: str) -> None:
        """Envia texto pré-serializado para todos os clientes (evita N serializações)."""
        dead: list[WebSocket] = []
        for ws in list(self._connections):
            try:
                await ws.send_text(text)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)

    @property
    def count(self) -> int:
        return len(self._connections)


manager = ConnectionManager()


@ws_router.websocket("/ws/live")
async def ws_live(websocket: WebSocket) -> None:
    await manager.connect(websocket)
    try:
        # Envia snapshot completo imediatamente ao conectar — sem esperar REST
        loop = asyncio.get_event_loop()
        b64 = await loop.run_in_executor(None, _build_full_snapshot_b64)
        if b64:
            msg = orjson.dumps({
                "type": "full_snapshot",
                "data": b64,
                "ts":   int(time.time() * 1000),
            }).decode()
            await websocket.send_text(msg)
        # Mantém a conexão viva aguardando mensagens do cliente (ping/pong)
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception:
        manager.disconnect(websocket)


async def broadcast_loop() -> None:
    """
    Background task iniciado pelo lifespan do FastAPI.
    Tickers a cada 2s; full_snapshot a cada 2s (gzip+b64, todos os TFs).
    """
    loop = asyncio.get_event_loop()
    while True:
        t0 = time.monotonic()

        if manager.count > 0:
            # Tickers — payload pequeno, serializado por send_json
            tickers = market_store.all_tickers()
            if tickers:
                await manager.broadcast({
                    "type": "tickers",
                    "data": tickers,
                    "ts":   int(time.time() * 1000),
                })

            # Full snapshot — comprime em thread pool para não bloquear o event loop
            b64 = await loop.run_in_executor(None, _build_full_snapshot_b64)
            if b64:
                msg = orjson.dumps({
                    "type": "full_snapshot",
                    "data": b64,
                    "ts":   int(time.time() * 1000),
                }).decode()
                await manager.broadcast_text(msg)

        elapsed = time.monotonic() - t0
        await asyncio.sleep(max(0.1, 2.0 - elapsed))
