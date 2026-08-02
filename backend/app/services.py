import json
import os
import re
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from backend.app.auth import token_digest
from backend.app.models import (
    Approval,
    Asset,
    PipelineEvent,
    Project,
    ReviewInvite,
    UsageEvent,
    User,
    Version,
)
from backend.app.pipeline import select_pipeline_runner
from backend.app.schemas import ProjectCreate, VersionCreate
from backend.app.storage import LocalStorageService


def active_storage_mode() -> str:
    return "b2" if LocalStorageService().is_b2_active else "local"


def generation_limit() -> int:
    return int(os.getenv("FREE_GENERATION_LIMIT", "20"))


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "project"


def unique_slug(db: Session, title: str) -> str:
    base_slug = slugify(title)
    slug = base_slug
    suffix = 2

    while db.scalar(select(Project).where(Project.slug == slug)) is not None:
        slug = f"{base_slug}-{suffix}"
        suffix += 1

    return slug


def create_project(db: Session, payload: ProjectCreate, owner_user_id: str) -> Project:
    storage_mode = active_storage_mode()
    project = Project(
        owner_user_id=owner_user_id,
        title=payload.title,
        slug=unique_slug(db, payload.title),
        logline=payload.logline,
        source_scene=payload.source_scene,
        genre=payload.genre,
        visual_style=payload.visual_style,
        aspect_ratio=payload.aspect_ratio,
        storyboard_frame_count=payload.storyboard_frame_count,
        storage_mode=storage_mode,
    )
    version = Version(
        project=project,
        version_number=1,
        title="Version 1",
        status="draft",
        storage_mode=storage_mode,
        director_note=payload.director_note,
    )
    event = PipelineEvent(
        project=project,
        version=version,
        step="project-created",
        status="complete",
        message="Project record and first version created.",
    )

    db.add(project)
    db.add(version)
    db.add(event)
    db.commit()
    db.refresh(project)
    return load_project(db, project.id)


def list_projects(db: Session, owner_user_id: str) -> list[Project]:
    statement = (
        select(Project)
        .where(Project.owner_user_id == owner_user_id)
        .where(Project.deleted_at.is_(None))
        .options(selectinload(Project.versions))
        .order_by(Project.created_at.desc(), Project.title.asc())
    )
    return list(db.scalars(statement).all())


def load_project(db: Session, project_id: str, owner_user_id: str | None = None) -> Project | None:
    statement = (
        select(Project)
        .where(Project.id == project_id)
        .options(
            selectinload(Project.versions),
            selectinload(Project.assets),
            selectinload(Project.pipeline_events),
            selectinload(Project.approvals),
        )
    )
    if owner_user_id is not None:
        statement = statement.where(Project.owner_user_id == owner_user_id)
    statement = statement.where(Project.deleted_at.is_(None))
    return db.scalar(statement)


def load_project_by_slug(db: Session, slug: str) -> Project | None:
    statement = (
        select(Project)
        .where(Project.slug == slug)
        .where(Project.deleted_at.is_(None))
        .options(
            selectinload(Project.versions),
            selectinload(Project.assets),
            selectinload(Project.approvals),
        )
    )
    return db.scalar(statement)


def create_project_version(
    db: Session,
    project_id: str,
    payload: VersionCreate,
    owner_user_id: str,
) -> Version | None:
    project = load_project(db, project_id, owner_user_id)

    if project is None:
        return None

    max_version_number = db.scalar(
        select(func.max(Version.version_number)).where(Version.project_id == project_id)
    )
    next_version_number = (max_version_number or 0) + 1
    latest_director_note = project.versions[-1].director_note if project.versions else ""
    director_note = payload.director_note or latest_director_note

    version = Version(
        project_id=project_id,
        version_number=next_version_number,
        title=f"Version {next_version_number}",
        status="draft",
        storage_mode=active_storage_mode(),
        director_note=director_note,
    )
    event = PipelineEvent(
        project_id=project_id,
        version=version,
        step="version-created",
        status="complete",
        message="Version record created. Generation has not started.",
    )

    db.add(version)
    db.add(event)
    db.commit()
    db.refresh(version)
    return load_project_version(db, project_id, version.id)


def load_project_version(
    db: Session,
    project_id: str,
    version_id: str,
    owner_user_id: str | None = None,
) -> Version | None:
    statement = (
        select(Version)
        .join(Project, Project.id == Version.project_id)
        .where(
            Version.project_id == project_id,
            Version.id == version_id,
        )
        .options(selectinload(Version.assets))
    )
    if owner_user_id is not None:
        statement = statement.where(Project.owner_user_id == owner_user_id)
    return db.scalar(statement)


def generate_project_version(
    db: Session,
    project_id: str,
    version_id: str,
    owner_user_id: str,
) -> Version | None:
    project = load_project(db, project_id, owner_user_id)

    if project is None:
        return None

    version = load_project_version(db, project_id, version_id, owner_user_id)

    if version is None:
        return None

    storage_mode = active_storage_mode()
    project.storage_mode = storage_mode
    version.storage_mode = storage_mode
    db.add(project)
    db.add(version)
    db.commit()
    db.refresh(version)

    pipeline = select_pipeline_runner(db)
    return pipeline.run(project, version)


def usage_status(db: Session, user: User) -> dict:
    start = datetime.now(timezone.utc).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    count = db.scalar(
        select(func.count(UsageEvent.id)).where(
            UsageEvent.user_id == user.id,
            UsageEvent.event_type == "generation",
            UsageEvent.created_at >= start.replace(tzinfo=None),
        )
    ) or 0
    limit = generation_limit()

    return {
        "plan": user.plan,
        "generation_limit": limit,
        "generation_count": count,
        "generation_remaining": max(limit - count, 0),
    }


def prepare_generation_job(
    db: Session,
    project_id: str,
    version_id: str,
    user: User,
) -> Version | None:
    project = load_project(db, project_id, user.id)
    version = load_project_version(db, project_id, version_id, user.id)

    if project is None or version is None:
        return None

    current_usage = usage_status(db, user)
    if current_usage["generation_remaining"] <= 0:
        raise ValueError("Generation limit reached for this billing period")

    storage_mode = active_storage_mode()
    project.storage_mode = storage_mode
    version.storage_mode = storage_mode
    version.status = "queued"
    event = PipelineEvent(
        project_id=project_id,
        version_id=version_id,
        step="generation-queued",
        status="queued",
        message="Generation queued for background processing.",
    )
    usage = UsageEvent(
        user_id=user.id,
        project_id=project_id,
        version_id=version_id,
        event_type="generation",
    )
    db.add(project)
    db.add(version)
    db.add(event)
    db.add(usage)
    db.commit()
    db.refresh(version)
    return version


def archive_project(db: Session, project_id: str, owner_user_id: str) -> Project | None:
    project = load_project(db, project_id, owner_user_id)

    if project is None:
        return None

    project.archived_at = datetime.now(timezone.utc)
    db.add(project)
    db.commit()
    db.refresh(project)
    return load_project(db, project_id, owner_user_id)


def delete_project(db: Session, project_id: str, owner_user_id: str) -> Project | None:
    project = load_project(db, project_id, owner_user_id)

    if project is None:
        return None

    now = datetime.now(timezone.utc)
    project.deleted_at = now
    for asset in project.assets:
        asset.deleted_at = now
        db.add(asset)
    db.add(project)
    db.commit()
    return project


def create_review_invite(
    db: Session,
    project_id: str,
    version_id: str,
    label: str,
    owner_user_id: str,
) -> tuple[ReviewInvite, str] | None:
    project = load_project(db, project_id, owner_user_id)
    version = load_project_version(db, project_id, version_id, owner_user_id)

    if project is None or version is None:
        return None

    token = secrets.token_urlsafe(32)
    invite = ReviewInvite(
        project_id=project_id,
        version_id=version_id,
        token_hash=token_digest(token),
        label=label.strip() or "Review link",
        expires_at=datetime.now(timezone.utc) + timedelta(days=14),
    )
    db.add(invite)
    db.commit()
    db.refresh(invite)
    return invite, token


def load_version_manifest(
    db: Session,
    project_id: str,
    version_id: str,
    owner_user_id: str | None = None,
) -> dict | None:
    version = load_project_version(db, project_id, version_id, owner_user_id)

    if version is None:
        return None

    storage = LocalStorageService()

    if not storage.file_exists(project_id, version_id, "provenance-manifest.json"):
        return None

    return json.loads(
        storage.read_file(project_id, version_id, "provenance-manifest.json")
    )


def verify_version_manifest(
    db: Session,
    project_id: str,
    version_id: str,
    owner_user_id: str,
) -> dict | None:
    manifest = load_version_manifest(db, project_id, version_id, owner_user_id)

    if manifest is None:
        return None

    storage = LocalStorageService()
    results = []

    for asset in manifest.get("assets", []):
        filename = asset["filename"]
        expected_sha256 = asset["sha256"]
        actual_sha256 = ""

        if storage.file_exists(project_id, version_id, filename):
            actual_sha256 = storage.sha256_file(project_id, version_id, filename)

        results.append(
            {
                "filename": filename,
                "storage_key": asset["storage_key"],
                "expected_sha256": expected_sha256,
                "actual_sha256": actual_sha256,
                "passed": actual_sha256 == expected_sha256,
            }
        )

    return {
        "project_id": project_id,
        "version_id": version_id,
        "passed": all(result["passed"] for result in results),
        "assets": results,
    }


def approve_project_version(
    db: Session,
    project_id: str,
    version_id: str,
    owner_user_id: str,
) -> Version | None:
    project = load_project(db, project_id, owner_user_id)
    version = load_project_version(db, project_id, version_id, owner_user_id)

    if project is None or version is None:
        return None

    version.status = "approved"
    project.approved_version_id = version.id
    approval = Approval(
        project_id=project.id,
        version_id=version.id,
        status="approved",
        reviewer_name="Slate reviewer",
        notes=f"Approved Version {version.version_number}.",
    )
    db.add(project)
    db.add(version)
    db.add(approval)
    db.commit()
    _update_manifest_approval(db, project, version, "approved")
    db.refresh(version)
    return load_project_version(db, project_id, version_id, owner_user_id)


def publish_project(db: Session, project_id: str, owner_user_id: str) -> Project | None:
    project = load_project(db, project_id, owner_user_id)

    if project is None or not project.approved_version_id:
        return None

    project.published_at = datetime.now(timezone.utc)
    db.add(project)
    db.commit()
    db.refresh(project)
    return load_project(db, project.id, owner_user_id)


def load_public_pack(db: Session, slug: str) -> dict | None:
    project = load_project_by_slug(db, slug)

    if project is None or not project.approved_version_id or project.published_at is None:
        return None

    version = load_project_version(db, project.id, project.approved_version_id)

    if version is None:
        return None

    assets = list(version.assets)
    manifest = _find_asset(assets, "provenance-manifest.json")
    provenance_summary = {}

    if manifest is not None:
        loaded_manifest = load_version_manifest(db, project.id, version.id)
        if loaded_manifest is not None:
            provenance_summary = {
                "provider": loaded_manifest.get("provider", ""),
                "model": loaded_manifest.get("model", ""),
                "approval_status": loaded_manifest.get("approval_status", ""),
                "created_at": loaded_manifest.get("created_at", ""),
                "asset_count": len(loaded_manifest.get("assets", [])),
            }

    return {
        "project_id": project.id,
        "version_id": version.id,
        "slug": project.slug,
        "title": project.title,
        "scene_summary": project.source_scene,
        "storyboard_frames": sorted(
            [asset for asset in assets if asset.kind == "storyboard-frame"],
            key=lambda asset: asset.filename,
        ),
        "animatic": _find_kind(assets, "animatic"),
        "shot_list": _find_kind(assets, "shot-list"),
        "production_pack": _find_kind(assets, "production-pack"),
        "manifest": manifest,
        "provenance_summary": provenance_summary,
    }


def load_review_pack(db: Session, token: str) -> dict | None:
    invite = db.scalar(
        select(ReviewInvite).where(ReviewInvite.token_hash == token_digest(token))
    )

    if invite is None or invite.revoked_at is not None:
        return None

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if invite.expires_at is not None and invite.expires_at < now:
        return None

    project = load_project(db, invite.project_id)
    version = load_project_version(db, invite.project_id, invite.version_id)

    if project is None or version is None:
        return None

    assets = list(version.assets)
    return {
        "project_id": project.id,
        "version_id": version.id,
        "slug": project.slug,
        "title": project.title,
        "scene_summary": project.source_scene,
        "storyboard_frames": sorted(
            [asset for asset in assets if asset.kind == "storyboard-frame"],
            key=lambda asset: asset.filename,
        ),
        "animatic": _find_kind(assets, "animatic"),
        "shot_list": _find_kind(assets, "shot-list"),
        "production_pack": _find_kind(assets, "production-pack"),
        "manifest": _find_asset(assets, "provenance-manifest.json"),
        "provenance_summary": {
            "invite": invite.label,
            "approval_status": version.status,
            "asset_count": len(assets),
        },
    }


def _update_manifest_approval(
    db: Session,
    project: Project,
    version: Version,
    status: str,
) -> None:
    storage = LocalStorageService()

    if not storage.file_exists(project.id, version.id, "provenance-manifest.json"):
        return

    manifest = json.loads(
        storage.read_file(project.id, version.id, "provenance-manifest.json")
    )
    manifest["approval_status"] = status
    manifest["approval"] = {
        "status": status,
        "project_id": project.id,
        "version_id": version.id,
        "approved_at": datetime.now(timezone.utc).isoformat(),
    }
    storage.write_file(
        project.id,
        version.id,
        "provenance-manifest.json",
        json.dumps(manifest, indent=2, sort_keys=True),
    )
    manifest_asset = db.scalar(
        select(Asset).where(
            Asset.project_id == project.id,
            Asset.version_id == version.id,
            Asset.filename == "provenance-manifest.json",
        )
    )

    if manifest_asset is not None:
        b2_key = storage.upload_file(
            project.id,
            version.id,
            "provenance-manifest.json",
            "application/json",
        )
        manifest_asset.sha256 = storage.sha256_file(
            project.id,
            version.id,
            "provenance-manifest.json",
        )
        if b2_key:
            manifest_asset.b2_key = b2_key
        db.add(manifest_asset)
        db.commit()


def _find_kind(assets: list, kind: str):
    return next((asset for asset in assets if asset.kind == kind), None)


def _find_asset(assets: list, filename: str):
    return next((asset for asset in assets if asset.filename == filename), None)
