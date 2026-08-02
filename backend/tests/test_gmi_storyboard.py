import hashlib
from collections.abc import Generator
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.app import database
from backend.app.main import app
from backend.app.models import Asset, PipelineEvent
from backend.app.pipeline import (
    GmiStoryboardRunner,
    PipelineSetupError,
    select_pipeline_runner,
)
from backend.app.storage import LocalStorageService
from backend.tests.helpers import auth_post


@pytest.fixture
def client(tmp_path, monkeypatch) -> Generator[TestClient, None, None]:
    monkeypatch.setenv("LOCAL_STORAGE_ROOT", str(tmp_path / "slate"))
    database.configure_database(f"sqlite:///{tmp_path / 'slate-test.db'}")
    database.init_database(seed=False)

    with TestClient(app) as test_client:
        test_client.post(
            "/api/auth/signup",
            json={
                "email": "gmi@example.com",
                "password": "test-password",
                "display_name": "GMI Tester",
            },
        )
        yield test_client


def create_project(client: TestClient) -> tuple[str, str]:
    response = auth_post(
        client,
        "/api/projects",
        json={
            "title": "Rain at Terminal 9",
            "source_scene": "Mara runs through the flooded terminal.",
            "genre": "Thriller",
            "visual_style": "Rain-soaked noir",
            "aspect_ratio": "2.39:1",
            "storyboard_frame_count": 5,
        },
    )
    data = response.json()
    return data["id"], data["versions"][0]["id"]


def tiny_png_bytes() -> bytes:
    from PIL import Image

    output = BytesIO()
    Image.new("RGB", (8, 8), color=(15, 23, 42)).save(output, format="PNG")
    return output.getvalue()


def version_assets(project_id: str, version_id: str) -> list[Asset]:
    with database.SessionLocal() as db:
        return list(
            db.scalars(
                select(Asset).where(
                    Asset.project_id == project_id,
                    Asset.version_id == version_id,
                )
            ).all()
        )


def test_gmi_mode_selects_gmi_runner(monkeypatch) -> None:
    monkeypatch.setenv("GENERATION_MODE", "gmi")
    with database.SessionLocal() as db:
        runner = select_pipeline_runner(db)
    assert isinstance(runner, GmiStoryboardRunner)


def test_gmi_generation_writes_provider_frames(client: TestClient, monkeypatch) -> None:
    monkeypatch.setenv("GENERATION_MODE", "gmi")
    monkeypatch.setenv("GMI_API_KEY", "fake-key")
    monkeypatch.setattr(
        GmiStoryboardRunner,
        "_generate_frame_image",
        lambda self, prompt, model: tiny_png_bytes(),
    )
    project_id, version_id = create_project(client)

    response = auth_post(client, f"/api/projects/{project_id}/versions/{version_id}/generate")

    assert response.status_code == 200
    assert client.get(f"/api/projects/{project_id}/versions/{version_id}").json()["status"] == "ready_for_review"

    assets = version_assets(project_id, version_id)
    frames = [asset for asset in assets if asset.kind == "storyboard-frame"]
    others = [asset for asset in assets if asset.kind != "storyboard-frame"]

    assert len(frames) == 5
    for frame in frames:
        assert frame.provider == "gmicloud"
        assert frame.model == "seedream-5.0-lite"
        assert frame.content_type == "image/png"
    for asset in others:
        assert asset.provider == "mock"

    storage = LocalStorageService()
    for frame in frames:
        path = storage.asset_path(project_id, version_id, frame.filename)
        assert frame.sha256 == hashlib.sha256(path.read_bytes()).hexdigest()


def test_gmi_frame_failure_falls_back_to_mock(client: TestClient, monkeypatch) -> None:
    monkeypatch.setenv("GENERATION_MODE", "gmi")
    monkeypatch.setenv("GMI_API_KEY", "fake-key")

    def boom(self, prompt, model) -> bytes:
        raise RuntimeError("provider offline")

    monkeypatch.setattr(GmiStoryboardRunner, "_generate_frame_image", boom)
    project_id, version_id = create_project(client)

    response = auth_post(client, f"/api/projects/{project_id}/versions/{version_id}/generate")

    assert response.status_code == 200
    assert client.get(f"/api/projects/{project_id}/versions/{version_id}").json()["status"] == "ready_for_review"

    frames = [asset for asset in version_assets(project_id, version_id) if asset.kind == "storyboard-frame"]
    assert len(frames) == 5
    for frame in frames:
        assert frame.provider == "mock"
        assert frame.model == "mock-generator"

    with database.SessionLocal() as db:
        fallback_events = list(
            db.scalars(
                select(PipelineEvent).where(
                    PipelineEvent.version_id == version_id,
                    PipelineEvent.step.like("%provider fallback%"),
                )
            ).all()
        )
    assert len(fallback_events) == 5
    assert "provider offline" in fallback_events[0].message


def test_gmi_mode_requires_api_key(client: TestClient, monkeypatch) -> None:
    monkeypatch.setenv("GENERATION_MODE", "gmi")
    project_id, version_id = create_project(client)

    response = auth_post(client, f"/api/projects/{project_id}/versions/{version_id}/generate")

    assert response.status_code == 400
    assert "GMI_API_KEY" in response.json()["detail"]


def test_gmi_storyboard_step_raises_without_key(monkeypatch) -> None:
    monkeypatch.setenv("GENERATION_MODE", "gmi")
    with database.SessionLocal() as db:
        runner = GmiStoryboardRunner(db)
    with pytest.raises(PipelineSetupError, match="GMI_API_KEY"):
        runner._generate_storyboard(
            project=type("P", (), {"id": "p", "visual_style": "", "genre": "", "source_scene": ""})(),
            version=type("V", (), {"id": "v"})(),
        )
