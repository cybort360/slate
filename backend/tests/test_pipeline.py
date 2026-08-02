import hashlib
import json
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.app import database
from backend.app.main import app
from backend.app.models import Asset, PipelineEvent
from backend.app.storage import LocalStorageService
from backend.tests.helpers import auth_post


EXPECTED_FILES = {
    "scene.txt",
    "brief.json",
    "scene-breakdown.json",
    "style-bible.json",
    "shot-list.json",
    "mood-01.png",
    "mood-02.png",
    "mood-03.png",
    "character-mara.png",
    "frame-01.png",
    "frame-02.png",
    "frame-03.png",
    "frame-04.png",
    "frame-05.png",
    "captions.srt",
    "temp-audio.mp3",
    "animatic.mp4",
    "production-pack.zip",
    "provenance-manifest.json",
    "events.ndjson",
}


class FakeB2Client:
    def __init__(self) -> None:
        self.uploads = []
        self.objects = {}

    def upload_file(self, Filename, Bucket, Key, ExtraArgs=None) -> None:
        self.uploads.append(
            {
                "filename": Filename,
                "bucket": Bucket,
                "key": Key,
                "extra_args": ExtraArgs,
            }
        )
        with open(Filename, "rb") as file:
            self.objects[Key] = file.read()

    def download_fileobj(self, Bucket, Key, Fileobj) -> None:
        Fileobj.write(self.objects[Key])


@pytest.fixture
def client(tmp_path, monkeypatch) -> Generator[TestClient, None, None]:
    for name in [
        "B2_KEY_ID",
        "B2_APPLICATION_KEY",
        "B2_BUCKET_NAME",
        "B2_ENDPOINT_URL",
        "B2_REGION",
    ]:
        monkeypatch.delenv(name, raising=False)

    monkeypatch.setenv("LOCAL_STORAGE_ROOT", str(tmp_path / "slate"))
    database.configure_database(f"sqlite:///{tmp_path / 'slate-test.db'}")
    database.init_database(seed=False)

    with TestClient(app) as test_client:
        test_client.post(
            "/api/auth/signup",
            json={
                "email": "pipeline@example.com",
                "password": "test-password",
                "display_name": "Pipeline Tester",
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
            "director_note": "Keep the chase tense.",
        },
    )
    data = response.json()
    return data["id"], data["versions"][0]["id"]


def test_mock_generation_creates_assets_and_marks_version_ready(
    client: TestClient,
) -> None:
    project_id, version_id = create_project(client)

    response = auth_post(client, f"/api/projects/{project_id}/versions/{version_id}/generate")

    assert response.status_code == 200
    assert response.json()["status"] == "queued"
    assert client.get(f"/api/projects/{project_id}/versions/{version_id}").json()["status"] == "ready_for_review"

    storage = LocalStorageService()
    with database.SessionLocal() as db:
        assets = list(
            db.scalars(
                select(Asset).where(
                    Asset.project_id == project_id,
                    Asset.version_id == version_id,
                )
            ).all()
        )
        events = list(
            db.scalars(
                select(PipelineEvent).where(
                    PipelineEvent.project_id == project_id,
                    PipelineEvent.version_id == version_id,
                )
            ).all()
        )

    filenames = {asset.filename for asset in assets}

    assert filenames == EXPECTED_FILES
    assert len(assets) == len(EXPECTED_FILES)
    assert len(events) >= 14

    for asset in assets:
        assert storage.file_exists(project_id, version_id, asset.filename)
        path = storage.asset_path(project_id, version_id, asset.filename)
        assert asset.sha256 == hashlib.sha256(path.read_bytes()).hexdigest()


def test_mock_generation_manifest_and_events_files(client: TestClient) -> None:
    project_id, version_id = create_project(client)
    auth_post(client, f"/api/projects/{project_id}/versions/{version_id}/generate")
    storage = LocalStorageService()

    manifest = json.loads(
        storage.read_file(project_id, version_id, "provenance-manifest.json")
    )
    event_lines = storage.read_file(project_id, version_id, "events.ndjson").splitlines()

    assert manifest["provider"] == "mock"
    assert manifest["model"] == "mock-generator"
    assert manifest["project_id"] == project_id
    assert manifest["version_id"] == version_id
    assert manifest["title"] == "Rain at Terminal 9"
    assert manifest["root_source"] == "Mara runs through the flooded terminal."
    assert manifest["approval_status"] == "pending"
    assert manifest["prompt"] == "Keep the chase tense."
    assert len(manifest["assets"]) >= 18
    assert len(event_lines) >= 14


def test_mock_generation_uploads_assets_to_b2_when_configured(
    client: TestClient,
    monkeypatch,
) -> None:
    fake_client = FakeB2Client()
    monkeypatch.setenv("B2_KEY_ID", "key-id")
    monkeypatch.setenv("B2_APPLICATION_KEY", "application-key")
    monkeypatch.setenv("B2_BUCKET_NAME", "slate-bucket")
    monkeypatch.setenv("B2_ENDPOINT_URL", "https://s3.us-west-004.backblazeb2.com")
    monkeypatch.setenv("B2_REGION", "us-west-004")
    monkeypatch.setenv("B2_PREFIX", "slate")
    monkeypatch.setattr(
        "backend.app.storage.create_b2_client",
        lambda settings: fake_client,
    )
    project_id, version_id = create_project(client)

    response = auth_post(client, f"/api/projects/{project_id}/versions/{version_id}/generate")
    detail_response = client.get(f"/api/projects/{project_id}/versions/{version_id}")
    manifest_response = client.get(
        f"/api/projects/{project_id}/versions/{version_id}/manifest"
    )

    assert response.status_code == 200
    assert response.json()["storage_mode"] == "b2"
    assets = detail_response.json()["assets"]
    assert all(asset["b2_key"].startswith("slate/projects/") for asset in assets)
    assert len(fake_client.uploads) >= len(EXPECTED_FILES)
    assert manifest_response.json()["assets"][0]["storage_key"].startswith(
        "slate/projects/"
    )


def test_manifest_verification_passes_for_valid_assets(client: TestClient) -> None:
    project_id, version_id = create_project(client)
    auth_post(client, f"/api/projects/{project_id}/versions/{version_id}/generate")

    manifest_response = client.get(
        f"/api/projects/{project_id}/versions/{version_id}/manifest"
    )
    verify_response = auth_post(
        client,
        f"/api/projects/{project_id}/versions/{version_id}/verify"
    )

    assert manifest_response.status_code == 200
    assert verify_response.status_code == 200
    result = verify_response.json()
    assert result["passed"] is True
    assert all(asset["passed"] for asset in result["assets"])


def test_manifest_verification_fails_for_broken_hash(client: TestClient) -> None:
    project_id, version_id = create_project(client)
    auth_post(client, f"/api/projects/{project_id}/versions/{version_id}/generate")
    storage = LocalStorageService()
    storage.write_file(project_id, version_id, "scene.txt", "tampered")

    response = auth_post(client, f"/api/projects/{project_id}/versions/{version_id}/verify")

    assert response.status_code == 200
    result = response.json()
    scene_result = next(
        asset for asset in result["assets"] if asset["filename"] == "scene.txt"
    )
    assert result["passed"] is False
    assert scene_result["passed"] is False
    assert scene_result["actual_sha256"] == hashlib.sha256(b"tampered").hexdigest()


def test_approve_updates_project_approval_and_manifest(client: TestClient) -> None:
    project_id, version_id = create_project(client)
    auth_post(client, f"/api/projects/{project_id}/versions/{version_id}/generate")

    approve_response = auth_post(
        client,
        f"/api/projects/{project_id}/versions/{version_id}/approve"
    )
    project_response = client.get(f"/api/projects/{project_id}")
    manifest_response = client.get(
        f"/api/projects/{project_id}/versions/{version_id}/manifest"
    )

    assert approve_response.status_code == 200
    assert approve_response.json()["status"] == "approved"
    assert project_response.json()["approved_version_id"] == version_id
    assert manifest_response.json()["approval_status"] == "approved"


def test_publish_exposes_public_pack(client: TestClient) -> None:
    project_id, version_id = create_project(client)
    auth_post(client, f"/api/projects/{project_id}/versions/{version_id}/generate")
    auth_post(client, f"/api/projects/{project_id}/versions/{version_id}/approve")

    publish_response = auth_post(client, f"/api/projects/{project_id}/publish")
    slug = publish_response.json()["slug"]
    public_response = client.get(f"/api/public/packs/{slug}")

    assert publish_response.status_code == 200
    assert publish_response.json()["published_at"] is not None
    assert public_response.status_code == 200
    data = public_response.json()
    assert data["title"] == "Rain at Terminal 9"
    assert data["version_id"] == version_id
    assert len(data["storyboard_frames"]) == 5
    assert data["animatic"]["filename"] == "animatic.mp4"
    assert data["shot_list"]["filename"] == "shot-list.json"
    assert data["production_pack"]["filename"] == "production-pack.zip"
    assert data["provenance_summary"]["approval_status"] == "approved"
