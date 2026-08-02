from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models import Approval, Asset, PipelineEvent, Project, Version


def seed_demo_data(db: Session) -> None:
    existing = db.scalar(select(Project).where(Project.slug == "rain-at-terminal-9"))

    if existing is not None:
        return

    project = Project(
        title="Rain at Terminal 9",
        slug="rain-at-terminal-9",
        logline="A courier races through a flooded Lagos terminal as a blackout turns every reflection into a threat.",
        source_scene=(
            "Rain hammers the glass roof of Terminal 9. Mara grips a silver case, "
            "watches the departure board die, and hears footsteps break into a run behind her."
        ),
        genre="Near-future thriller",
        visual_style="Rain-soaked noir with practical terminal lighting",
        aspect_ratio="2.39:1",
        storyboard_frame_count=8,
        storage_mode="local",
    )
    version = Version(
        project=project,
        version_number=1,
        title="Version 1",
        status="ready",
        storage_mode="local",
        director_note="Make the terminal cold, tense, and practical for a first mock production pack.",
    )
    assets = [
        Asset(
            project=project,
            version=version,
            kind="scene",
            filename="scene.txt",
            storage_key=".local-storage/slate/projects/rain-at-terminal-9/versions/v1/scene.txt",
            content_type="text/plain",
            sha256="seed-scene",
        ),
        Asset(
            project=project,
            version=version,
            kind="shot-list",
            filename="shot-list.json",
            storage_key=".local-storage/slate/projects/rain-at-terminal-9/versions/v1/shot-list.json",
            content_type="application/json",
            sha256="seed-shot-list",
        ),
    ]
    events = [
        PipelineEvent(
            project=project,
            version=version,
            step="seed-demo",
            status="complete",
            message="Rain at Terminal 9 demo seeded for local development.",
        ),
        PipelineEvent(
            project=project,
            version=version,
            step="mock-pack",
            status="ready",
            message="Mock production pack metadata is ready for review.",
        ),
    ]
    approval = Approval(
        project=project,
        version=version,
        status="pending",
        reviewer_name="Demo reviewer",
        notes="Seed approval record for the MVP review flow.",
    )

    db.add(project)
    db.add(version)
    db.add_all(assets)
    db.add_all(events)
    db.add(approval)
    db.commit()
