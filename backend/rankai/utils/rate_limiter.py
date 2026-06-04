import asyncio
from collections import defaultdict, deque
from datetime import datetime, timedelta


class InMemoryRateLimiter:
    def __init__(self, max_requests: int, window_seconds: int):
        self.max_requests = max_requests
        self.window = timedelta(seconds=window_seconds)
        self._buckets: dict[str, deque] = defaultdict(deque)
        self._lock = asyncio.Lock()

    async def is_allowed(self, key: str) -> bool:
        async with self._lock:
            now = datetime.utcnow()
            bucket = self._buckets[key]
            # Evict expired timestamps
            while bucket and now - bucket[0] > self.window:
                bucket.popleft()
            if len(bucket) >= self.max_requests:
                return False
            bucket.append(now)
            return True

    async def remaining(self, key: str) -> int:
        async with self._lock:
            now = datetime.utcnow()
            bucket = self._buckets[key]
            while bucket and now - bucket[0] > self.window:
                bucket.popleft()
            return max(0, self.max_requests - len(bucket))
