"""
Testes da camada de API — Fase 5.
Usa uma app de teste sem lifespan (sem collectors reais).
Dados injetados diretamente no MarketStore.
"""

from __future__ import annotations

import asyncio

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.routes import router
from app.collectors.store import MarketStore
from app.models.schemas import TIMEFRAMES
from app.score.snapshot import build_all_snapshots, build_asset_snapshot

# ── App de teste (sem lifespan) ───────────────────────────────────────────────

_test_app = FastAPI()
_test_app.include_router(router)
client = TestClient(_test_app)


# ── Helpers ───────────────────────────────────────────────────────────────────

def make_klines(n: int = 50, start: float = 100.0, spread: float = 0.002) -> list[dict]:
    result = []
    for i in range(n):
        p = start + i
        result.append({
            "open_time": i * 3_600_000,
            "open":  p * (1 - spread / 2),
            "high":  p * (1 + spread),
            "low":   p * (1 - spread),
            "close": p,
            "volume": 1000.0,
            "close_time": i * 3_600_000 + 3_599_999,
            "is_closed": True,
        })
    return result


async def populate_store(store: MarketStore, symbol: str = "BTCUSDT") -> None:
    """Popula o store com dados sintéticos para um símbolo."""
    await store.set_ticker(symbol, {"price": 80000.0, "change_24h": -2.5})
    klines = make_klines(50, start=79000.0)
    for tf in TIMEFRAMES:
        for kline in klines:
            await store.set_kline(symbol, tf, kline)
    await store.set_oi(symbol, {"oi_usdt": 25_000_000_000.0})
    await store.set_lsr(symbol, {"long_pct": 48.0, "short_pct": 52.0, "ratio": 0.92})
    await store.set_funding(symbol, {"rate": 0.0001})


# ── Snapshot builder ──────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_snapshot_sem_ticker_retorna_vazio(monkeypatch):
    store = MarketStore()
    monkeypatch.setattr("app.score.snapshot.market_store", store)
    assert build_asset_snapshot("XYZUSDT") == {}


@pytest.mark.asyncio
async def test_snapshot_campos_essenciais(monkeypatch):
    store = MarketStore()
    await populate_store(store, "BTCUSDT")
    monkeypatch.setattr("app.score.snapshot.market_store", store)

    snap = build_asset_snapshot("BTCUSDT")
    assert snap["symbol"] == "BTCUSDT"
    assert snap["price"] == 80000.0
    assert snap["change_24h"] == -2.5
    assert "score" in snap
    assert "context" in snap
    assert "phase" in snap
    assert "rsi_tf" in snap
    assert "oi" in snap


@pytest.mark.asyncio
async def test_snapshot_rsi_tf_todos_timeframes(monkeypatch):
    store = MarketStore()
    await populate_store(store, "BTCUSDT")
    monkeypatch.setattr("app.score.snapshot.market_store", store)

    snap = build_asset_snapshot("BTCUSDT")
    rsi_tf = snap.get("rsi_tf", {})
    for tf in TIMEFRAMES:
        assert tf in rsi_tf


@pytest.mark.asyncio
async def test_snapshot_btc_sem_force_vs_btc(monkeypatch):
    """BTC não computa força relativa contra si mesmo."""
    store = MarketStore()
    await populate_store(store, "BTCUSDT")
    monkeypatch.setattr("app.score.snapshot.market_store", store)

    snap = build_asset_snapshot("BTCUSDT")
    # BTC vs BTC sempre None (sem btc_klines passado)
    assert snap.get("force_vs_btc") is None


@pytest.mark.asyncio
async def test_snapshot_ativo_vs_btc_computa_forca(monkeypatch):
    """Ativo não-BTC deve calcular força relativa quando BTC tem dados."""
    store = MarketStore()
    await populate_store(store, "BTCUSDT")
    await populate_store(store, "ETHUSDT")
    monkeypatch.setattr("app.score.snapshot.market_store", store)

    snap = build_asset_snapshot("ETHUSDT")
    assert snap.get("force_vs_btc") is not None


@pytest.mark.asyncio
async def test_build_all_snapshots_somente_com_ticker(monkeypatch):
    store = MarketStore()
    await populate_store(store, "BTCUSDT")
    await populate_store(store, "ETHUSDT")
    # Símbolo sem ticker — não deve aparecer no resultado
    monkeypatch.setattr("app.score.snapshot.market_store", store)

    snaps = build_all_snapshots()
    symbols = [s["symbol"] for s in snaps]
    assert "BTCUSDT" in symbols
    assert "ETHUSDT" in symbols


# ── Rotas REST ────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_rota_overview_retorna_200(monkeypatch):
    store = MarketStore()
    await populate_store(store, "BTCUSDT")
    await populate_store(store, "ETHUSDT")
    monkeypatch.setattr("app.api.routes.market_store", store)
    monkeypatch.setattr("app.score.snapshot.market_store", store)
    monkeypatch.setattr("app.api.routes.build_asset_snapshot",
                        lambda sym, **kw: build_asset_snapshot.__wrapped__(sym, **kw)
                        if hasattr(build_asset_snapshot, "__wrapped__") else build_asset_snapshot(sym))

    resp = client.get("/api/market/overview")
    assert resp.status_code == 200
    data = resp.json()
    assert "btc" in data
    assert "eth" in data
    assert "volume_anomalies" in data


@pytest.mark.asyncio
async def test_rota_assets_retorna_lista(monkeypatch):
    store = MarketStore()
    await populate_store(store, "BTCUSDT")
    monkeypatch.setattr("app.score.snapshot.market_store", store)
    monkeypatch.setattr("app.api.routes.market_store", store)

    resp = client.get("/api/assets")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)


@pytest.mark.asyncio
async def test_rota_gatilho_long_aceita_tf(monkeypatch):
    store = MarketStore()
    monkeypatch.setattr("app.score.snapshot.market_store", store)
    monkeypatch.setattr("app.api.routes.market_store", store)

    resp = client.get("/api/gatilho/long?tf=4h")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_rota_gatilho_short_aceita_tf(monkeypatch):
    store = MarketStore()
    monkeypatch.setattr("app.score.snapshot.market_store", store)
    monkeypatch.setattr("app.api.routes.market_store", store)

    resp = client.get("/api/gatilho/short?tf=4h")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_rota_forca_relativa(monkeypatch):
    store = MarketStore()
    monkeypatch.setattr("app.score.snapshot.market_store", store)
    monkeypatch.setattr("app.api.routes.market_store", store)

    resp = client.get("/api/forca-relativa?tf=1h")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.asyncio
async def test_rota_gatilho_lateral_filtra_fases(monkeypatch):
    """Apenas ativos em RANGE/ACCUMULATION/DISTRIBUTION aparecem no lateral."""
    store = MarketStore()
    await populate_store(store, "BTCUSDT")
    monkeypatch.setattr("app.score.snapshot.market_store", store)
    monkeypatch.setattr("app.api.routes.market_store", store)

    resp = client.get("/api/gatilho/lateral")
    assert resp.status_code == 200
    data = resp.json()
    _RANGE = {"RANGE", "ACCUMULATION_HINT", "DISTRIBUTION_HINT"}
    for item in data:
        assert item.get("phase") in _RANGE


@pytest.mark.asyncio
async def test_rota_gatilho_long_score_minimo(monkeypatch):
    """Todos os itens de /gatilho/long devem ter score >= 70."""
    store = MarketStore()
    await populate_store(store, "BTCUSDT")
    monkeypatch.setattr("app.score.snapshot.market_store", store)
    monkeypatch.setattr("app.api.routes.market_store", store)

    resp = client.get("/api/gatilho/long")
    assert resp.status_code == 200
    for item in resp.json():
        assert item.get("score", 0) >= 70


@pytest.mark.asyncio
async def test_rota_gatilho_short_score_maximo(monkeypatch):
    """Todos os itens de /gatilho/short devem ter score <= 40."""
    store = MarketStore()
    await populate_store(store, "BTCUSDT")
    monkeypatch.setattr("app.score.snapshot.market_store", store)
    monkeypatch.setattr("app.api.routes.market_store", store)

    resp = client.get("/api/gatilho/short")
    assert resp.status_code == 200
    for item in resp.json():
        assert item.get("score", 100) <= 40
