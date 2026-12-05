import threading
import time
from collections import defaultdict, deque
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from .config import settings
from .database import get_db
from .models import User, UserRole
from .security import decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/token")
optional_oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/token", auto_error=False)

DbSession = Annotated[Session, Depends(get_db)]


def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], db: DbSession) -> User:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    payload = decode_access_token(token)
    if not payload:
        raise credentials_error
    try:
        user_id = int(payload.get("sub"))
    except (TypeError, ValueError):
        raise credentials_error from None
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise credentials_error
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_optional_user(token: Annotated[str | None, Depends(optional_oauth2_scheme)], db: DbSession) -> User | None:
    """The logged-in user, or None for guests. A token that is present but invalid still gives 401."""
    return get_current_user(token, db) if token else None


OptionalUser = Annotated[User | None, Depends(get_optional_user)]


def require_role(role: UserRole):
    def checker(user: CurrentUser) -> User:
        if user.role != role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"This action requires a {role.value} account",
            )
        return user

    return checker


CurrentCustomer = Annotated[User, Depends(require_role(UserRole.CUSTOMER))]
CurrentSeller = Annotated[User, Depends(require_role(UserRole.SELLER))]
CurrentAdmin = Annotated[User, Depends(require_role(UserRole.ADMIN))]


class RateLimiter:
    """Simple in-memory sliding window limiter (per client IP).

    Suitable for a single process. For multi-instance deployments use a shared
    store (e.g. Redis) or rate limit at the reverse proxy.
    """

    def __init__(self, max_calls: int, period_seconds: float) -> None:
        self.max_calls = max_calls
        self.period = period_seconds
        self._calls: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def __call__(self, request: Request) -> None:
        key = request.client.host if request.client else "unknown"
        now = time.monotonic()
        with self._lock:
            calls = self._calls[key]
            while calls and now - calls[0] > self.period:
                calls.popleft()
            if len(calls) >= self.max_calls:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many attempts. Please try again in a minute.",
                )
            calls.append(now)


auth_rate_limit = RateLimiter(settings.auth_rate_limit_per_minute, 60)
chat_rate_limit = RateLimiter(settings.chat_rate_limit_per_minute, 60)
