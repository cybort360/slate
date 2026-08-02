from collections import deque
from threading import Lock
from time import monotonic
from typing import Callable

from fastapi import HTTPException, Request, status

from backend.app.auth import SESSION_COOKIE_NAME, token_digest

_rate_limit_lock = Lock()
_rate_limit_windows: dict[tuple[str, str], deque[float]] = {}


def _request_principal(request: Request) -> str:
    session_token = request.cookies.get(SESSION_COOKIE_NAME)

    if session_token:
        return f"session:{token_digest(session_token)}"

    client_host = request.client.host if request.client else "unknown"
    return f"ip:{client_host}"


def rate_limit(
    scope: str,
    limit: int,
    window_seconds: int,
) -> Callable[[Request], None]:
    def dependency(request: Request) -> None:
        now = monotonic()
        key = (scope, _request_principal(request))

        with _rate_limit_lock:
            window = _rate_limit_windows.setdefault(key, deque())

            while window and now - window[0] > window_seconds:
                window.popleft()

            if len(window) >= limit:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many requests. Try again soon.",
                )

            window.append(now)

    return dependency


def reset_rate_limits() -> None:
    with _rate_limit_lock:
        _rate_limit_windows.clear()
