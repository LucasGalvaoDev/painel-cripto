import pytest

from app.collectors.store import MarketStore


@pytest.fixture
def store() -> MarketStore:
    return MarketStore()


# ── Ticker ────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_ticker_set_and_get(store: MarketStore) -> None:
    await store.set_ticker("BTCUSDT", {"price": 80000.0, "change_24h": -2.5})
    t = store.ticker("BTCUSDT")
    assert t is not None
    assert t["price"] == 80000.0
    assert t["change_24h"] == -2.5


@pytest.mark.asyncio
async def test_ticker_missing_returns_none(store: MarketStore) -> None:
    assert store.ticker("XYZUSDT") is None


# ── Klines ────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_kline_append(store: MarketStore) -> None:
    kline = {"open_time": 1000, "open": 80000.0, "high": 81000.0,
             "low": 79000.0, "close": 80500.0, "volume": 100.0,
             "close_time": 1899, "is_closed": True}
    await store.set_kline("BTCUSDT", "1h", kline)
    k = store.klines("BTCUSDT", "1h")
    assert len(k) == 1
    assert k[0]["close"] == 80500.0


@pytest.mark.asyncio
async def test_kline_in_progress_replaces(store: MarketStore) -> None:
    """Vela aberta com mesmo open_time deve substituir, não adicionar."""
    kline = {"open_time": 1000, "open": 80000.0, "high": 81000.0,
             "low": 79000.0, "close": 80500.0, "volume": 100.0,
             "close_time": 1899, "is_closed": False}
    await store.set_kline("BTCUSDT", "1h", kline)
    kline_updated = {**kline, "close": 80900.0, "high": 82000.0}
    await store.set_kline("BTCUSDT", "1h", kline_updated)

    k = store.klines("BTCUSDT", "1h")
    assert len(k) == 1
    assert k[0]["close"] == 80900.0
    assert k[0]["high"] == 82000.0


@pytest.mark.asyncio
async def test_kline_different_open_time_appends(store: MarketStore) -> None:
    """Velas com open_time diferente devem acumular."""
    for i in range(3):
        kline = {"open_time": i * 1000, "open": 80000.0, "high": 81000.0,
                 "low": 79000.0, "close": 80000.0 + i, "volume": 10.0,
                 "close_time": i * 1000 + 999, "is_closed": True}
        await store.set_kline("BTCUSDT", "15m", kline)

    k = store.klines("BTCUSDT", "15m")
    assert len(k) == 3


# ── Derivativos ───────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_oi_lsr_funding(store: MarketStore) -> None:
    await store.set_oi("BTCUSDT", {"oi_usdt": 131_000_000_000.0})
    await store.set_lsr("BTCUSDT", {"long_pct": 49.5, "short_pct": 50.5, "ratio": 0.98})
    await store.set_funding("BTCUSDT", {"rate": 0.0001})

    assert store.oi("BTCUSDT")["oi_usdt"] == 131_000_000_000.0
    assert store.lsr("BTCUSDT")["short_pct"] == 50.5
    assert store.funding("BTCUSDT")["rate"] == 0.0001


# ── Store geral ───────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_active_symbols(store: MarketStore) -> None:
    await store.set_ticker("BTCUSDT", {"price": 80000.0})
    await store.set_ticker("ETHUSDT", {"price": 3000.0})
    symbols = store.active_symbols()
    assert "BTCUSDT" in symbols
    assert "ETHUSDT" in symbols


@pytest.mark.asyncio
async def test_klines_count(store: MarketStore) -> None:
    for i in range(5):
        kline = {"open_time": i, "open": 1.0, "high": 1.0, "low": 1.0,
                 "close": 1.0, "volume": 1.0, "close_time": i + 1, "is_closed": True}
        await store.set_kline("SOLUSDT", "4h", kline)

    counts = store.klines_count("SOLUSDT")
    assert counts["4h"] == 5
    assert counts["1h"] == 0
