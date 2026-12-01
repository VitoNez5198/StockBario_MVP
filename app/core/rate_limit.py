from collections import defaultdict, deque
import time

from fastapi import HTTPException, Request, status

_buckets: dict[tuple[str, str], deque[float]] = defaultdict(deque)


def get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def check_rate_limit(
    request: Request,
    bucket: str,
    max_requests: int,
    window_seconds: int,
    detail: str,
) -> None:
    if max_requests <= 0 or window_seconds <= 0:
        return

    now = time.monotonic()
    cutoff = now - window_seconds
    key = (bucket, get_client_ip(request))
    hits = _buckets[key]

    while hits and hits[0] <= cutoff:
        hits.popleft()

    if len(hits) >= max_requests:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=detail,
        )

    hits.append(now)


def clear_rate_limits() -> None:
    _buckets.clear()
