import asyncio
import json
import os

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app import database
from backend.app.database import get_db
from backend.app.auth import get_current_user, require_csrf
from backend.app.models import PipelineEvent, Project, User, Version
from backend.app.pipeline import PipelineSetupError
from backend.app.security import rate_limit
from backend.app.schemas import (
    ProjectCreate,
    ManifestRead,
    ManifestVerificationRead,
    ProjectRead,
    PublicPackRead,
    ReviewInviteCreate,
    ReviewInviteRead,
    UsageRead,
    VersionCreate,
    VersionDetailRead,
    VersionRead,
)
from backend.app.services import (
    archive_project,
    approve_project_version,
    create_review_invite,
    create_project,
    create_project_version,
    delete_project,
    generate_project_version,
    list_projects,
    load_review_pack,
    load_public_pack,
    load_version_manifest,
    load_project,
    load_project_version,
    prepare_generation_job,
    publish_project,
    usage_status,
    verify_version_manifest,
)

router = APIRouter(prefix="/api/projects", tags=["projects"])


@router.post("", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
def create_project_endpoint(
    payload: ProjectCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    _: None = Depends(require_csrf),
    __: None = Depends(rate_limit("project-create", limit=30, window_seconds=60)),
) -> ProjectRead:
    return create_project(db, payload, user.id)


@router.get("", response_model=list[ProjectRead])
def list_projects_endpoint(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[ProjectRead]:
    return list_projects(db, user.id)


@router.get("/{project_id}", response_model=ProjectRead)
def get_project_endpoint(
    project_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ProjectRead:
    project = load_project(db, project_id, user.id)

    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )

    return project


@router.post(
    "/{project_id}/versions",
    response_model=VersionRead,
    status_code=status.HTTP_201_CREATED,
)
def create_project_version_endpoint(
    project_id: str,
    payload: VersionCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    _: None = Depends(require_csrf),
    __: None = Depends(rate_limit("version-create", limit=30, window_seconds=60)),
) -> VersionRead:
    version = create_project_version(db, project_id, payload, user.id)

    if version is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )

    return version


@router.get("/{project_id}/versions/{version_id}", response_model=VersionDetailRead)
def get_project_version_endpoint(
    project_id: str,
    version_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> VersionDetailRead:
    version = load_project_version(db, project_id, version_id, user.id)

    if version is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Version not found",
        )

    return version


@router.post(
    "/{project_id}/versions/{version_id}/generate",
    response_model=VersionRead,
)
def generate_project_version_endpoint(
    project_id: str,
    version_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    _: None = Depends(require_csrf),
    __: None = Depends(rate_limit("version-generate", limit=8, window_seconds=60)),
) -> VersionRead:
    generation_mode = os.getenv("GENERATION_MODE", "mock").lower()
    if generation_mode == "gmi" and not os.getenv("GMI_API_KEY", ""):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "GENERATION_MODE=gmi requires GMI_API_KEY. "
                "Set GMI_API_KEY or switch GENERATION_MODE=mock."
            ),
        )

    if generation_mode == "genblaze":
        if not os.getenv("GENBLAZE_API_KEY", ""):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "GENERATION_MODE=genblaze requires GENBLAZE_API_KEY. "
                    "Set GENBLAZE_API_KEY or switch GENERATION_MODE=mock."
                ),
            )
        if not os.getenv("GENBLAZE_API_URL", ""):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "GENERATION_MODE=genblaze requires GENBLAZE_API_URL. "
                    "Set GENBLAZE_API_URL to the Genblaze production-pack endpoint."
                ),
            )

    try:
        version = prepare_generation_job(db, project_id, version_id, user)
    except PipelineSetupError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=str(error),
        ) from error

    if version is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Version not found",
        )

    background_tasks.add_task(run_generation_job, project_id, version_id, user.id)
    return version


def run_generation_job(project_id: str, version_id: str, owner_user_id: str) -> None:
    with database.SessionLocal() as db:
        try:
            generate_project_version(db, project_id, version_id, owner_user_id)
        except Exception as error:
            version = db.scalar(
                select(Version).where(
                    Version.project_id == project_id,
                    Version.id == version_id,
                )
            )
            if version is not None:
                version.status = "failed"
                db.add(version)
            db.add(
                PipelineEvent(
                    project_id=project_id,
                    version_id=version_id,
                    step="Pipeline failed",
                    status="failed",
                    message=str(error),
                )
            )
            db.commit()


@router.get(
    "/{project_id}/versions/{version_id}/manifest",
    response_model=ManifestRead,
)
def get_project_version_manifest_endpoint(
    project_id: str,
    version_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ManifestRead:
    manifest = load_version_manifest(db, project_id, version_id, user.id)

    if manifest is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Manifest not found",
        )

    return manifest


@router.post(
    "/{project_id}/versions/{version_id}/verify",
    response_model=ManifestVerificationRead,
)
def verify_project_version_manifest_endpoint(
    project_id: str,
    version_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    _: None = Depends(require_csrf),
    __: None = Depends(rate_limit("manifest-verify", limit=30, window_seconds=60)),
) -> ManifestVerificationRead:
    result = verify_version_manifest(db, project_id, version_id, user.id)

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Manifest not found",
        )

    return result


@router.post(
    "/{project_id}/versions/{version_id}/approve",
    response_model=VersionDetailRead,
)
def approve_project_version_endpoint(
    project_id: str,
    version_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    _: None = Depends(require_csrf),
    __: None = Depends(rate_limit("version-approve", limit=30, window_seconds=60)),
) -> VersionDetailRead:
    version = approve_project_version(db, project_id, version_id, user.id)

    if version is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Version not found",
        )

    return version


@router.post("/{project_id}/publish", response_model=ProjectRead)
def publish_project_endpoint(
    project_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    _: None = Depends(require_csrf),
    __: None = Depends(rate_limit("project-publish", limit=20, window_seconds=60)),
) -> ProjectRead:
    project = publish_project(db, project_id, user.id)

    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Approved project not found",
        )

    return project


@router.get("/usage/me", response_model=UsageRead)
def get_usage_endpoint(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> UsageRead:
    return usage_status(db, user)


@router.post("/{project_id}/archive", response_model=ProjectRead)
def archive_project_endpoint(
    project_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    _: None = Depends(require_csrf),
) -> ProjectRead:
    project = archive_project(db, project_id, user.id)

    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )

    return project


@router.delete("/{project_id}", response_model=ProjectRead)
def delete_project_endpoint(
    project_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    _: None = Depends(require_csrf),
) -> ProjectRead:
    project = delete_project(db, project_id, user.id)

    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )

    return project


@router.post("/{project_id}/invites", response_model=ReviewInviteRead)
def create_review_invite_endpoint(
    project_id: str,
    payload: ReviewInviteCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    _: None = Depends(require_csrf),
) -> ReviewInviteRead:
    version_id = payload.version_id or ""
    if not version_id:
        project = load_project(db, project_id, user.id)
        version_id = project.versions[-1].id if project and project.versions else ""

    result = create_review_invite(db, project_id, version_id, payload.label, user.id)

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project version not found",
        )

    invite, token = result
    return {
        "id": invite.id,
        "project_id": invite.project_id,
        "version_id": invite.version_id,
        "label": invite.label,
        "review_url": f"/review/{token}",
        "created_at": invite.created_at,
    }


@router.get("/{project_id}/versions/{version_id}/events")
async def stream_project_version_events(
    project_id: str,
    version_id: str,
    user: User = Depends(get_current_user),
) -> StreamingResponse:
    headers = {
        "Cache-Control": "no-cache",
        "Connection": "keep-alive",
    }

    async def event_generator():
        sent_event_ids: set[str] = set()

        while True:
            with database.SessionLocal() as db:
                version = db.scalar(
                    select(Version)
                    .join(Project, Project.id == Version.project_id)
                    .where(
                        Version.project_id == project_id,
                        Version.id == version_id,
                        Project.owner_user_id == user.id,
                    )
                )

                if version is None:
                    payload = {"status": "failed", "message": "Version not found"}
                    yield f"event: error\ndata: {json.dumps(payload)}\n\n"
                    return

                events = list(
                    db.scalars(
                        select(PipelineEvent)
                        .where(
                            PipelineEvent.project_id == project_id,
                            PipelineEvent.version_id == version_id,
                        )
                        .order_by(PipelineEvent.created_at.asc(), PipelineEvent.id.asc())
                    ).all()
                )

                for event in events:
                    if event.id in sent_event_ids:
                        continue

                    sent_event_ids.add(event.id)
                    payload = {
                        "id": event.id,
                        "project_id": event.project_id,
                        "version_id": event.version_id,
                        "step": event.step,
                        "status": event.status,
                        "message": event.message,
                        "created_at": event.created_at.isoformat(),
                    }
                    yield f"event: pipeline_event\ndata: {json.dumps(payload)}\n\n"

                if version.status in {"ready_for_review", "failed"}:
                    yield f"event: version_status\ndata: {json.dumps({'status': version.status})}\n\n"
                    return

            yield ": keep-alive\n\n"
            await asyncio.sleep(0.5)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers=headers,
    )


public_router = APIRouter(prefix="/api/public/packs", tags=["public"])


@public_router.get("/{slug}", response_model=PublicPackRead)
def get_public_pack_endpoint(
    slug: str,
    db: Session = Depends(get_db),
) -> PublicPackRead:
    pack = load_public_pack(db, slug)

    if pack is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Published pack not found",
        )

    return pack


review_router = APIRouter(prefix="/api/public/review", tags=["public"])


@review_router.get("/{token}", response_model=PublicPackRead)
def get_review_pack_endpoint(
    token: str,
    db: Session = Depends(get_db),
) -> PublicPackRead:
    pack = load_review_pack(db, token)

    if pack is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Review link not found",
        )

    return pack
