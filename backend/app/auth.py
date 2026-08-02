import hashlib
import hmac
import os
import re
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import Cookie, Depends, Header, HTTPException, Response, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models import SessionToken, User
from backend.app.schemas import UserCreate, UserLogin, UserUpdate

SESSION_COOKIE_NAME = "slate_session"
CSRF_COOKIE_NAME = "slate_csrf"
SESSION_DAYS = 7
PBKDF2_ITERATIONS = 210_000


def normalize_email(email: str) -> str:
    return email.strip().lower()


def validate_email(email: str) -> bool:
    return re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) is not None


def hash_password(password: str, salt: str | None = None) -> str:
    salt_value = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt_value.encode(),
        PBKDF2_ITERATIONS,
    ).hex()
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt_value}${digest}"


def verify_password(password: str, password_hash: str) -> bool:
    try:
        algorithm, iterations, salt, expected_digest = password_hash.split("$", 3)
    except ValueError:
        return False

    if algorithm != "pbkdf2_sha256":
        return False

    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        int(iterations),
    ).hex()
    return hmac.compare_digest(digest, expected_digest)


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def app_secret() -> str:
    return os.getenv("APP_SECRET", "slate-development-secret")


def csrf_token_for_session(session_token: str) -> str:
    return hmac.new(
        app_secret().encode(),
        session_token.encode(),
        hashlib.sha256,
    ).hexdigest()


def create_user(db: Session, payload: UserCreate) -> User:
    email = normalize_email(payload.email)

    if not validate_email(email):
        raise ValueError("Enter a valid email address")

    if len(payload.password) < 8:
        raise ValueError("Password must be at least 8 characters")

    existing = db.scalar(select(User).where(User.email == email))
    if existing is not None:
        raise ValueError("An account already exists for this email")

    user = User(
        email=email,
        display_name=payload.display_name.strip() or email.split("@", 1)[0],
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, payload: UserLogin) -> User | None:
    email = normalize_email(payload.email)
    user = db.scalar(select(User).where(User.email == email))

    if user is None or not verify_password(payload.password, user.password_hash):
        return None

    return user


def create_session(db: Session, user: User) -> str:
    delete_expired_sessions(db)
    token = secrets.token_urlsafe(32)
    session = SessionToken(
        user_id=user.id,
        token_hash=token_digest(token),
        expires_at=datetime.now(timezone.utc) + timedelta(days=SESSION_DAYS),
    )
    db.add(session)
    db.commit()
    return token


def session_expired(expires_at: datetime) -> bool:
    if expires_at.tzinfo is None:
        return expires_at < datetime.now(timezone.utc).replace(tzinfo=None)

    return expires_at < datetime.now(timezone.utc)


def set_session_cookie(response: Response, token: str) -> None:
    secure_cookie = os.getenv("APP_ENV", "development") == "production"
    response.set_cookie(
        SESSION_COOKIE_NAME,
        token,
        httponly=True,
        secure=secure_cookie,
        samesite="lax",
        max_age=SESSION_DAYS * 24 * 60 * 60,
        path="/",
    )


def set_csrf_cookie(response: Response, session_token: str) -> None:
    secure_cookie = os.getenv("APP_ENV", "development") == "production"
    response.set_cookie(
        CSRF_COOKIE_NAME,
        csrf_token_for_session(session_token),
        httponly=False,
        secure=secure_cookie,
        samesite="lax",
        max_age=SESSION_DAYS * 24 * 60 * 60,
        path="/",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(SESSION_COOKIE_NAME, path="/")


def clear_csrf_cookie(response: Response) -> None:
    response.delete_cookie(CSRF_COOKIE_NAME, path="/")


def user_read(user: User) -> dict[str, str]:
    return {
        "id": user.id,
        "email": user.email,
        "display_name": user.display_name,
        "plan": user.plan,
    }


def update_user(db: Session, user: User, payload: UserUpdate) -> User:
    user.display_name = payload.display_name.strip() or user.email.split("@", 1)[0]
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def get_current_user(
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
    db: Session = Depends(get_db),
) -> User:
    if not session_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sign in required",
        )

    session = db.scalar(
        select(SessionToken).where(SessionToken.token_hash == token_digest(session_token))
    )

    if session is None or session_expired(session.expires_at):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired. Sign in again.",
        )

    user = db.scalar(select(User).where(User.id == session.user_id))
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session user not found",
        )

    return user


def require_csrf(
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
    csrf_cookie: str | None = Cookie(default=None, alias=CSRF_COOKIE_NAME),
    csrf_header: str | None = Header(default=None, alias="X-CSRF-Token"),
) -> None:
    if not session_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sign in required",
        )

    if not csrf_cookie or not csrf_header:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF token missing",
        )

    expected = csrf_token_for_session(session_token)

    if not hmac.compare_digest(csrf_cookie, expected) or not hmac.compare_digest(
        csrf_header,
        expected,
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF token invalid",
        )


def get_optional_current_user(
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
    db: Session = Depends(get_db),
) -> User | None:
    if not session_token:
        return None

    session = db.scalar(
        select(SessionToken).where(SessionToken.token_hash == token_digest(session_token))
    )

    if session is None or session_expired(session.expires_at):
        return None

    return db.scalar(select(User).where(User.id == session.user_id))


def delete_current_session(db: Session, token: str | None) -> None:
    if not token:
        return

    db.execute(delete(SessionToken).where(SessionToken.token_hash == token_digest(token)))
    db.commit()


def delete_expired_sessions(db: Session) -> None:
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    db.execute(delete(SessionToken).where(SessionToken.expires_at < now))
    db.commit()
