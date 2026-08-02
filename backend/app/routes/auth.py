from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from backend.app.auth import (
    SESSION_COOKIE_NAME,
    clear_csrf_cookie,
    authenticate_user,
    clear_session_cookie,
    create_session,
    create_user,
    delete_current_session,
    get_current_user,
    require_csrf,
    set_csrf_cookie,
    set_session_cookie,
    update_user,
    user_read,
)
from backend.app.database import get_db
from backend.app.models import User
from backend.app.schemas import UserCreate, UserLogin, UserRead, UserUpdate
from backend.app.security import rate_limit

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/signup", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def signup(
    payload: UserCreate,
    response: Response,
    db: Session = Depends(get_db),
    _: None = Depends(rate_limit("auth-signup", limit=20, window_seconds=60)),
) -> UserRead:
    try:
        user = create_user(db, payload)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error

    token = create_session(db, user)
    set_session_cookie(response, token)
    set_csrf_cookie(response, token)
    return user_read(user)


@router.post("/signin", response_model=UserRead)
def signin(
    payload: UserLogin,
    response: Response,
    db: Session = Depends(get_db),
    _: None = Depends(rate_limit("auth-signin", limit=30, window_seconds=60)),
) -> UserRead:
    user = authenticate_user(db, payload)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    token = create_session(db, user)
    set_session_cookie(response, token)
    set_csrf_cookie(response, token)
    return user_read(user)


@router.post("/signout")
def signout(
    response: Response,
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
    db: Session = Depends(get_db),
    _: None = Depends(require_csrf),
) -> dict[str, str]:
    delete_current_session(db, session_token)
    clear_session_cookie(response)
    clear_csrf_cookie(response)
    return {"status": "ok"}


@router.get("/me", response_model=UserRead)
def me(
    response: Response,
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
    user: User = Depends(get_current_user),
) -> UserRead:
    if session_token:
        set_csrf_cookie(response, session_token)
    return user_read(user)


@router.patch("/me", response_model=UserRead)
def update_me(
    payload: UserUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    _: None = Depends(require_csrf),
) -> UserRead:
    return user_read(update_user(db, user, payload))
