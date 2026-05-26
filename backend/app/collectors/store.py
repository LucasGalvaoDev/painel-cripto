import asyncio
from collections import defaultdict, deque

from app.models.schemas import KLINE_BUFFER_SIZE, TIMEFRAMES


class MarketStore:
    """Store central em memória. Collectors escrevem, API lê."""

    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._tickers: dict[str, dict] = {}
        self._klines: dict[str, dict[str, deque]] = defaultdict(
            lambda: {tf: deque(maxlen=KLINE_BUFFER_SIZE) for tf in TIMEFRAMES}
        )
        self._oi: dict[str, dict] = {}
        self._lsr: dict[str, dict] = {}
        self._funding: dict[str, dict] = {}
        # Fase 4 — dados externos
        self._sentiment: dict = {}
        self._regime: dict = {}
        self._dominance: dict = {}
        self._liquidations: dict[str, dict] = {}

    # ── Writes ────────────────────────────────────────────────────────────────

    async def set_ticker(self, symbol: str, data: dict) -> None:
        async with self._lock:
            self._tickers[symbol] = data

    async def set_kline(self, symbol: str, tf: str, kline: dict) -> None:
        async with self._lock:
            buf = self._klines[symbol][tf]
            # Substitui a última vela se for a mesma (vela em andamento)
            if buf and buf[-1]["open_time"] == kline["open_time"]:
                buf[-1] = kline
            else:
                buf.append(kline)

    async def set_oi(self, symbol: str, data: dict) -> None:
        async with self._lock:
            self._oi[symbol] = data

    async def set_lsr(self, symbol: str, data: dict) -> None:
        async with self._lock:
            self._lsr[symbol] = data

    async def set_funding(self, symbol: str, data: dict) -> None:
        async with self._lock:
            self._funding[symbol] = data

    async def set_sentiment(self, data: dict) -> None:
        async with self._lock:
            self._sentiment = data

    async def set_regime(self, data: dict) -> None:
        async with self._lock:
            self._regime = data

    async def set_dominance(self, data: dict) -> None:
        async with self._lock:
            self._dominance = data

    async def set_liquidations(self, symbol: str, data: dict) -> None:
        async with self._lock:
            self._liquidations[symbol] = data

    # ── Reads ─────────────────────────────────────────────────────────────────

    def ticker(self, symbol: str) -> dict | None:
        return self._tickers.get(symbol)

    def klines(self, symbol: str, tf: str) -> list[dict]:
        return list(self._klines[symbol][tf])

    def oi(self, symbol: str) -> dict | None:
        return self._oi.get(symbol)

    def lsr(self, symbol: str) -> dict | None:
        return self._lsr.get(symbol)

    def funding(self, symbol: str) -> dict | None:
        return self._funding.get(symbol)

    def sentiment(self) -> dict | None:
        return self._sentiment or None

    def regime(self) -> dict | None:
        return self._regime or None

    def dominance(self) -> dict | None:
        return self._dominance or None

    def liquidations(self, symbol: str) -> dict | None:
        return self._liquidations.get(symbol)

    def all_tickers(self) -> dict[str, dict]:
        return dict(self._tickers)

    def active_symbols(self) -> list[str]:
        return sorted(self._tickers.keys())

    def klines_count(self, symbol: str) -> dict[str, int]:
        return {tf: len(self._klines[symbol][tf]) for tf in TIMEFRAMES}


# Singleton — importar de qualquer lugar
market_store = MarketStore()
