import redis.asyncio as aioredis
from core.config import settings
_pool: aioredis.Redis | None = None
def getRedis() -> aioredis.Redis:
  global _pool
  if _pool is None:
    _pool = aioredis.from_url(settings.redis_url, decode_responses=True)
  return _pool
async def setOtp(key: str, code: str, ttl: int = 900) -> None:
  r = getRedis()
  await r.set(key, code, ex=ttl)
async def getOtp(key: str) -> str | None:
  r = getRedis()
  return await r.get(key)
async def deleteOtp(key: str) -> None:
  r = getRedis()
  await r.delete(key)