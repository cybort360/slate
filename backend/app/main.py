import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy import select

from backend.app import database
from backend.app.auth import get_optional_current_user, token_digest
from backend.app.database import init_database
from backend.app.models import Asset, Project, ReviewInvite, User
from backend.app.routes.auth import router as auth_router
from backend.app.routes.dev import router as dev_router
from backend.app.routes.projects import (
    public_router,
    review_router,
    router as projects_router,
)
from backend.app.storage import LocalStorageService


def get_generation_mode() -> str:
    return os.getenv("GENERATION_MODE", "mock")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_database(seed=True)
    yield


app = FastAPI(title="Slate API", lifespan=lifespan)

frontend_origin = os.getenv("FRONTEND_ORIGIN", "http://localhost:3000")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[frontend_origin],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(projects_router)
app.include_router(public_router)
app.include_router(review_router)
app.include_router(dev_router)


@app.middleware("http")
async def security_headers(request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "same-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    return response


@app.get("/local-assets/{storage_key:path}")
def local_asset(
    storage_key: str,
    review_token: str = Query(default=""),
    user: User | None = Depends(get_optional_current_user),
) -> FileResponse:
    with database.SessionLocal() as db:
        asset = db.scalar(select(Asset).where(Asset.storage_key == storage_key))

        if asset is None or asset.deleted_at is not None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Asset not found",
            )

        project = db.scalar(select(Project).where(Project.id == asset.project_id))

        if project is None or project.deleted_at is not None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found",
            )

        is_owner = user is not None and project.owner_user_id == user.id
        is_public = (
            project.published_at is not None
            and project.approved_version_id == asset.version_id
        )
        is_review_invite = False

        if review_token:
            invite = db.scalar(
                select(ReviewInvite).where(
                    ReviewInvite.token_hash == token_digest(review_token),
                    ReviewInvite.project_id == asset.project_id,
                    ReviewInvite.version_id == asset.version_id,
                    ReviewInvite.revoked_at.is_(None),
                )
            )
            now = datetime.now(timezone.utc).replace(tzinfo=None)
            is_review_invite = (
                invite is not None
                and (invite.expires_at is None or invite.expires_at >= now)
            )

        if not is_owner and not is_public and not is_review_invite:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Asset not found",
            )

        storage = LocalStorageService()
        path = storage.asset_path(asset.project_id, asset.version_id, asset.filename)

        if not path.is_file():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Asset file missing",
            )

        return FileResponse(path, media_type=asset.content_type, filename=asset.filename)


@app.get("/health")
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "service": "slate-api",
        "generation_mode": get_generation_mode(),
    }
