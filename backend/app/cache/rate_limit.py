"""
Rate Limit Guard — para em 80% do limite configurado.
Sliding window em memória, thread-safe via asyncio.Lock.
"""

from __future__ import annotations

import asyncio
import time
from datetime import datetime, timezone

from loguru import logger


class RateLimitGuard:
    """
    Sliding window rate limiter com reset automático.

    Uso:
        guard = RateLimitGuard("coingecko", per_minute=30)
        if await guard.acquire():
            # pode fazer a request
        else:
            logger.warning("rate limit atingido")
    """

    def __init__(
        self,
        name: str,
        per_minute: int = 0,
        per_day: int = 0,
    ) -> None:
        self.name = name
        # Para em 80% do limite declarado
        self._limit_minute = int(per_minute * 0.8) if per_minute else 0
        self._limit_day = int(per_day * 0.8) if per_day else 0

        self._minute_count = 0
        self._day_count = 0
        self._minute_ts = time.monotonic()
        self._day_date = datetime.now(timezone.utc).date()

        self._lock = asyncio.Lock()

    async def acquire(self) -> bool:
        """Verifica e registra atomicamente. Retorna True se a request pode prosseguir."""
        async with self._lock:
            now = time.monotonic()

            if now - self._minute_ts >= 60:
                self._minute_count = 0
                self._minute_ts = now

            today = datetime.now(timezone.utc).date()
            if today != self._day_date:
                self._day_count = 0
                self._day_date = today

            if self._limit_minute and self._minute_count >= self._limit_minute:
                logger.warning(
                    f"[{self.name}] rate limit/minuto atingido "
                    f"({self._minute_count}/{self._limit_minute})"
                )
                return False

            if self._limit_day and self._day_count >= self._limit_day:
                logger.warning(
                    f"[{self.name}] rate limit/dia atingido "
                    f"({self._day_count}/{self._limit_day})"
                )
                return False

            self._minute_count += 1
            self._day_count += 1
            return True

    @property
    def minute_count(self) -> int:
        return self._minute_count

    @property
    def day_count(self) -> int:
        return self._day_count
