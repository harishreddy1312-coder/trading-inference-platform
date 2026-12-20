"""Cache layer with Redis + in-memory fallback.

If REDIS_URL is empty or set to 'memory://', or if Redis is unreachable at
startup, the module falls back to a TTL in-memory dict so the API still runs
standalone (useful for local demos without Docker).
"""
import json
import logging
import time
from typing import Optional

import redis.asyncio as redis

log = logging.getLogger("cache")

_client: Optional[redis.Redis] = None
_mem: dict[str, tuple[float, str]] = {}  # key -> (expires_at, json_value)
_use_memory = False


async def init(url: str) -> None:
    global _client, _use_memory
    if not url or url.startswith("memory://"):
        _use_memory = True
        log.warning("Cache: using in-memory store (no REDIS_URL)")
        return
    try:
        _client = redis.from_url(url, decode_responses=True, socket_connect_timeout=2)
        await _client.ping()
        log.info("Cache: connected to Redis at %s", url)
    except Exception as e:  # noqa: BLE001
        log.warning("Cache: Redis unreachable (%s) — falling back to in-memory", e)
        _client = None
        _use_memory = True


async def close() -> None:
    if _client is not None:
        await _client.aclose()


async def ping() -> bool:
    if _use_memory:
        return True
    if _client is None:
        return False
    try:
        return bool(await _client.ping())
    except Exception:  # noqa: BLE001
        return False


async def get_json(key: str):
    if _use_memory:
        entry = _mem.get(key)
        if not entry:
            return None
        expires_at, raw = entry
        if expires_at < time.time():
            _mem.pop(key, None)
            return None
        return json.loads(raw)
    raw = await _client.get(key)
    return json.loads(raw) if raw else None


async def set_json(key: str, value: dict, ttl: int) -> None:
    if _use_memory:
        _mem[key] = (time.time() + ttl, json.dumps(value))
        return
    await _client.set(key, json.dumps(value), ex=ttl)


def backend() -> str:
    return "memory" if _use_memory else "redis"
