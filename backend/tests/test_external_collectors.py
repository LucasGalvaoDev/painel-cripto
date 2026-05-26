"""
Testes dos collectors externos (Fase 4).
Todas as chamadas HTTP são mockadas — sem dependências de rede.
"""

from __future__ import annotations

import asyncio
import time
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.cache.rate_limit import RateLimitGuard
from app.collectors.store import MarketStore


# ── Rate Limit Guard ──────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_guard_permite_dentro_do_limite():
    guard = RateLimitGuard("test", per_minute=10)
    for _ in range(8):  # 80% de 10 = 8
        assert await guard.acquire() is True


@pytest.mark.asyncio
async def test_guard_bloqueia_no_limite():
    guard = RateLimitGuard("test", per_minute=10)
    for _ in range(8):
        await guard.acquire()
    # 9ª request deve ser bloqueada (80% = 8)
    assert await guard.acquire() is False


@pytest.mark.asyncio
async def test_guard_reseta_apos_janela():
    guard = RateLimitGuard("test", per_minute=10)
    for _ in range(8):
        await guard.acquire()

    # Força reset manualmente alterando o timestamp interno
    guard._minute_ts = time.monotonic() - 61  # simula 61s atrás
    assert await guard.acquire() is True


@pytest.mark.asyncio
async def test_guard_limite_diario():
    guard = RateLimitGuard("test", per_day=10)
    for _ in range(8):  # 80% de 10 = 8
        await guard.acquire()
    assert await guard.acquire() is False


@pytest.mark.asyncio
async def test_guard_sem_limite_sempre_permite():
    guard = RateLimitGuard("test")  # sem per_minute nem per_day
    for _ in range(1000):
        assert await guard.acquire() is True


@pytest.mark.asyncio
async def test_guard_conta_requisicoes():
    guard = RateLimitGuard("test", per_minute=100)
    for _ in range(5):
        await guard.acquire()
    assert guard.minute_count == 5


# ── MarketStore — novos campos ────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_store_sentiment_set_get():
    store = MarketStore()
    await store.set_sentiment({"value": 30, "classification": "Fear", "source": "alternative.me"})
    s = store.sentiment()
    assert s is not None
    assert s["value"] == 30
    assert s["classification"] == "Fear"


@pytest.mark.asyncio
async def test_store_sentiment_vazio_retorna_none():
    store = MarketStore()
    assert store.sentiment() is None


@pytest.mark.asyncio
async def test_store_regime_set_get():
    store = MarketStore()
    await store.set_regime({
        "btc": {"regime": "BULL", "confidence": 0.85},
        "eth": {"regime": "BEAR", "confidence": 0.72},
    })
    r = store.regime()
    assert r is not None
    assert r["btc"]["regime"] == "BULL"
    assert r["eth"]["confidence"] == 0.72


@pytest.mark.asyncio
async def test_store_regime_vazio_retorna_none():
    store = MarketStore()
    assert store.regime() is None


@pytest.mark.asyncio
async def test_store_dominance_set_get():
    store = MarketStore()
    await store.set_dominance({
        "btc_pct": 54.3,
        "eth_pct": 17.2,
        "top_sectors": [{"name": "Layer 2", "change_24h": 3.2}],
    })
    d = store.dominance()
    assert d is not None
    assert d["btc_pct"] == 54.3
    assert len(d["top_sectors"]) == 1


@pytest.mark.asyncio
async def test_store_dominance_vazio_retorna_none():
    store = MarketStore()
    assert store.dominance() is None


@pytest.mark.asyncio
async def test_store_dominance_merge_incremental():
    """Dominância e categorias são escritas em momentos distintos — não devem sobrescrever."""
    store = MarketStore()
    await store.set_dominance({"btc_pct": 54.3, "eth_pct": 17.2})
    existing = store.dominance() or {}
    existing["top_sectors"] = [{"name": "DeFi"}]
    await store.set_dominance(existing)

    d = store.dominance()
    assert d is not None
    assert d["btc_pct"] == 54.3
    assert d["top_sectors"][0]["name"] == "DeFi"


# ── Parsing Alternative.me ────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_sentiment_alternative_me_parse():
    """Verifica que a função de fetch parseia a resposta corretamente."""
    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = {
        "data": [{"value": "25", "value_classification": "Fear", "timestamp": "1234567890"}]
    }

    with patch("httpx.AsyncClient.get", new=AsyncMock(return_value=mock_response)):
        import httpx
        async with httpx.AsyncClient() as client:
            from app.collectors.sentiment import _fetch_alternative_me
            result = await _fetch_alternative_me(client)

    assert result is not None
    assert result["value"] == 25
    assert result["classification"] == "Fear"
    assert result["source"] == "alternative.me"


@pytest.mark.asyncio
async def test_sentiment_alternative_me_falha_retorna_none():
    with patch("httpx.AsyncClient.get", new=AsyncMock(side_effect=Exception("timeout"))):
        import httpx
        async with httpx.AsyncClient() as client:
            from app.collectors.sentiment import _fetch_alternative_me
            result = await _fetch_alternative_me(client)

    assert result is None


# ── Parsing CoinGecko ─────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_coingecko_dominance_parse():
    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = {
        "data": {"market_cap_percentage": {"btc": 54.3, "eth": 17.2, "bnb": 3.1}}
    }

    with patch("httpx.AsyncClient.get", new=AsyncMock(return_value=mock_response)):
        import httpx
        async with httpx.AsyncClient() as client:
            from app.collectors.coingecko import _fetch_dominance
            result = await _fetch_dominance(client)

    assert result is not None
    assert result["btc"] == 54.3
    assert result["eth"] == 17.2


@pytest.mark.asyncio
async def test_coingecko_categories_parse():
    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = [
        {"id": "layer-2", "name": "Layer 2", "market_cap": 5e9, "market_cap_change_24h": 3.2},
        {"id": "defi", "name": "DeFi", "market_cap": 3e9, "market_cap_change_24h": -1.5},
    ]

    with patch("httpx.AsyncClient.get", new=AsyncMock(return_value=mock_response)):
        import httpx
        async with httpx.AsyncClient() as client:
            from app.collectors.coingecko import _fetch_categories
            result = await _fetch_categories(client)

    assert result is not None
    assert len(result) == 2
    assert result[0]["name"] == "Layer 2"  # maior market_cap primeiro
    assert result[0]["change_24h"] == 3.2


@pytest.mark.asyncio
async def test_coingecko_falha_retorna_none():
    with patch("httpx.AsyncClient.get", new=AsyncMock(side_effect=Exception("timeout"))):
        import httpx
        async with httpx.AsyncClient() as client:
            from app.collectors.coingecko import _fetch_dominance
            result = await _fetch_dominance(client)

    assert result is None


# ── Parsing Regime API ────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_regime_parse():
    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = {"regime": "BULL", "confidence": 0.85}

    with patch("httpx.AsyncClient.get", new=AsyncMock(return_value=mock_response)):
        import httpx
        async with httpx.AsyncClient() as client:
            from app.collectors.regime import _fetch_regime
            result = await _fetch_regime(client, "BTC")

    assert result is not None
    assert result["regime"] == "BULL"
    assert result["confidence"] == 0.85


@pytest.mark.asyncio
async def test_regime_campos_alternativos():
    """Regime API pode usar nomes diferentes — garante normalização."""
    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = {"classification": "bear", "score": 0.72}

    with patch("httpx.AsyncClient.get", new=AsyncMock(return_value=mock_response)):
        import httpx
        async with httpx.AsyncClient() as client:
            from app.collectors.regime import _fetch_regime
            result = await _fetch_regime(client, "ETH")

    assert result is not None
    assert result["regime"] == "BEAR"
    assert result["confidence"] == 0.72


@pytest.mark.asyncio
async def test_regime_falha_retorna_none():
    with patch("httpx.AsyncClient.get", new=AsyncMock(side_effect=Exception("timeout"))):
        import httpx
        async with httpx.AsyncClient() as client:
            from app.collectors.regime import _fetch_regime
            result = await _fetch_regime(client, "BTC")

    assert result is None


# ── Parsing Sharpe Terminal ───────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_sharpe_liquidations_parse():
    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = {
        "long_liquidations_24h": 180_000_000.0,
        "short_liquidations_24h": 70_000_000.0,
        "total_liquidations_24h": 250_000_000.0,
        "exchanges": {"binance": 120_000_000.0, "bybit": 80_000_000.0},
    }

    with patch("httpx.AsyncClient.get", new=AsyncMock(return_value=mock_response)):
        import httpx
        async with httpx.AsyncClient() as client:
            from app.collectors.sharpe import _fetch_liquidations
            result = await _fetch_liquidations(client, "BTC")

    assert result is not None
    assert result["symbol"] == "BTC"
    assert result["long_24h"] == 180_000_000.0
    assert result["short_24h"] == 70_000_000.0
    assert result["total_24h"] == 250_000_000.0
    assert result["exchanges"]["binance"] == 120_000_000.0


@pytest.mark.asyncio
async def test_sharpe_liquidations_total_calculado_se_ausente():
    """Se total não vier na resposta, calcula como long + short."""
    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = {
        "long_liquidations_24h": 100_000_000.0,
        "short_liquidations_24h": 50_000_000.0,
        # sem total_liquidations_24h
    }

    with patch("httpx.AsyncClient.get", new=AsyncMock(return_value=mock_response)):
        import httpx
        async with httpx.AsyncClient() as client:
            from app.collectors.sharpe import _fetch_liquidations
            result = await _fetch_liquidations(client, "BTC")

    assert result is not None
    assert result["total_24h"] == 150_000_000.0


@pytest.mark.asyncio
async def test_sharpe_falha_retorna_none():
    with patch("httpx.AsyncClient.get", new=AsyncMock(side_effect=Exception("timeout"))):
        import httpx
        async with httpx.AsyncClient() as client:
            from app.collectors.sharpe import _fetch_liquidations
            assert await _fetch_liquidations(client, "BTC") is None


@pytest.mark.asyncio
async def test_store_liquidations_set_get():
    store = MarketStore()
    await store.set_liquidations("ETH", {
        "symbol": "ETH", "long_24h": 50e6, "short_24h": 20e6,
        "total_24h": 70e6, "exchanges": {},
    })
    d = store.liquidations("ETH")
    assert d is not None
    assert d["total_24h"] == 70e6


@pytest.mark.asyncio
async def test_store_liquidations_missing_retorna_none():
    store = MarketStore()
    assert store.liquidations("XYZUSDT") is None
