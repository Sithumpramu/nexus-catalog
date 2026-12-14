"""In-memory limits for the public chat endpoint.

Counts live in this process only, so they reset when the backend restarts.
"""

import math
import threading
import time
from collections import deque

from fastapi import HTTPException, Request, status

from app.core.config import settings

MINUTE = 60
DAY = 24 * 60 * 60

# One (time, visitor) entry per accepted chat message in the last 24 hours
_accepted: deque[tuple[float, str]] = deque()
_lock = threading.Lock()  # requests run in parallel threads


def get_visitor_ip(request: Request) -> str:
    """Use the proxy's client IP header when configured, otherwise the direct address."""
    if settings.CLIENT_IP_HEADER:
        value = request.headers.get(settings.CLIENT_IP_HEADER)
        if value:
            return value.strip()
    return request.client.host if request.client else "unknown"


def _reject(message: str, retry_after: float) -> None:
    raise HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail=message,
        headers={"Retry-After": str(max(1, math.ceil(retry_after)))},
    )


def enforce_chat_limits(request: Request) -> None:
    """Record one chat message, or raise 429 if a limit has been reached."""
    visitor = get_visitor_ip(request)

    with _lock:
        now = time.monotonic()

        # Forget messages older than 24 hours
        while _accepted and now - _accepted[0][0] >= DAY:
            _accepted.popleft()

        mine = [sent for sent, who in _accepted if who == visitor] #collect all timestamps for a visitor
        last_minute = [sent for sent in mine if now - sent < MINUTE] #filters mine down to only timestamps sent less than 60 seconds ago.

        if len(last_minute) >= settings.CHAT_LIMIT_PER_MINUTE:
            _reject("Too many messages. Please wait a minute.", last_minute[0] + MINUTE - now)

        if len(mine) >= settings.CHAT_LIMIT_PER_DAY:
            _reject("You have reached your daily chat limit. Please try again tomorrow.", mine[0] + DAY - now)

        if len(_accepted) >= settings.CHAT_LIMIT_TOTAL_PER_DAY:
            _reject("The assistant has reached its daily limit. Please try again later.", _accepted[0][0] + DAY - now)

        _accepted.append((now, visitor))
