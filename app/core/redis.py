"""Singleton async Redis pool, managed via FastAPI lifespan."""
from __future__ import annotations

from redis.asyncio import Redis, from_url
from app.core.config import settings

_redis_pool: Redis | None = None


async def init_redis_pool() -> None:
    global _redis_pool
    _redis_pool = from_url(settings.REDIS_URL, decode_responses=False)


async def close_redis_pool() -> None:
    global _redis_pool
    if _redis_pool is not None:
        await _redis_pool.aclose()
        _redis_pool = None


async def get_redis() -> Redis:
    """FastAPI dependency — yields the shared Redis pool."""
    if _redis_pool is None:
        await init_redis_pool()
    return _redis_pool  # type: ignore[return-value]
