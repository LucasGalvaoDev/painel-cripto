import json
import time
from typing import Any

import redis.asyncio as aioredis
from loguru import logger

from app.config import settings

_client: aioredis.Redis | None = None
_redis_ok = True          # circuit breaker
_next_retry = 0.0         # timestamp para próxima tentativa de reconexão
_RETRY_AFTER = 30.0       # segundos antes de tentar Redis de novo após falha


def get_redis() -> aioredis.Redis:
    global _client
    if _client is None:
        _client = aioredis.from_url(
            settings.redis_url,
            decode_responses=True,
            socket_connect_timeout=0.5,
            socket_timeout=0.5,
        )
    return _client


async def cache_set(key: str, value: Any, ttl: int) -> None:
    global _redis_ok, _next_retry
    if not _redis_ok and time.monotonic() < _next_retry:
        return
    try:
        await get_redis().setex(key, ttl, json.dumps(value, default=str))
        _redis_ok = True
    except Exception as e:
        if _redis_ok:
            logger.warning(f"Redis indisponível — usando cache em memória como fallback")
        _redis_ok = False
        _next_retry = time.monotonic() + _RETRY_AFTER


async def cache_get(key: str) -> Any | None:
    global _redis_ok, _next_retry
    if not _redis_ok and time.monotonic() < _next_retry:
        return None
    try:
        data = await get_redis().get(key)
        _redis_ok = True
        return json.loads(data) if data else None
    except Exception:
        if _redis_ok:
            logger.warning(f"Redis indisponível — usando cache em memória como fallback")
        _redis_ok = False
        _next_retry = time.monotonic() + _RETRY_AFTER
        return None


async def close_redis() -> None:
    global _client
    if _client:
        await _client.aclose()
        _client = None
        logger.info("Redis desconectado.")
