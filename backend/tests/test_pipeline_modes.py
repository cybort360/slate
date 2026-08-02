from collections.abc import Generator
import base64

import pytest
from fastapi.testclient import TestClient

from backend.app import database
from backend.app.main import app
from backend.app.pipeline import GenblazePipelineRunner, MockPipelineRunner, select_pipeline_runner
from backend.tests.helpers import auth_post


GENBLAZE_FILES = {
    "scene-breakdown.json": ("scene-breakdown", "application/json"),
    "style-bible.json": ("style-bible", "application/json"),
    "shot-list.json": ("shot-list", "application/json"),
    "mood-01.png": ("mood-board", "image/png"),
    "mood-02.png": ("mood-board", "image/png"),
    "mood-03.png": ("mood-board", "image/png"),
    "character-mara.png": ("character-reference", "image/png"),
    "frame-01.png": ("storyboard-frame", "image/png"),
    "frame-02.png": ("storyboard-frame", "image/png"),
    "frame-03.png": ("storyboard-frame", "image/png"),
    "frame-04.png": ("storyboard-frame", "image/png"),
    "frame-05.png": ("storyboard-frame", "image/png"),
    "captions.srt": ("captions", "application/x-subrip"),
    "temp-audio.mp3": ("temp-audio", "audio/mpeg"),
    "animatic.mp4": ("animatic", "video/mp4"),
}


class FakeGenblazeResponse:
    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return {
            "provider": "genblaze",
            "model": "genblaze-demo",
            "assets": [
                {
                    "filename": filename,
                    "kind": kind,
                    "content_type": content_type,
                    "content_base64": base64.b64encode(
                        f"genblaze {filename}".encode()
                    ).decode(),
                }
                for filename, (kind, content_type) in GENBLAZE_FILES.items()
            ],
        }


@pytest.fixture
def client(tmp_path, monkeypatch) -> Generator[TestClient, None, None]:
    monkeypatch.setenv("LOCAL_STORAGE_ROOT", str(tmp_path / "slate"))
    monkeypatch.delenv("GENERATION_MODE", raising=False)
    monkeypatch.delenv("GENBLAZE_API_KEY", raising=False)
    database.configure_database(f"sqlite:///{tmp_path / 'slate-test.db'}")
    database.init_database(seed=False)

    with TestClient(app) as test_client:
        test_client.post(
            "/api/auth/signup",
            json={
                "email": "modes@example.com",
                "password": "test-password",
                "display_name": "Mode Tester",
            },
        )
        yield test_client


def create_project(client: TestClient) -> tuple[str, str]:
    response = auth_post(
        client,
        "/api/projects",
        json={
            "title": "Mode Test",
            "source_scene": "Mara waits under the terminal clock.",
        },
    )
    data = response.json()
    return data["id"], data["versions"][0]["id"]


def test_mock_mode_selects_mock_runner(monkeypatch) -> None:
    monkeypatch.setenv("GENERATION_MODE", "mock")

    with database.SessionLocal() as db:
        runner = select_pipeline_runner(db)

    assert isinstance(runner, MockPipelineRunner)


def test_genblaze_mode_selects_genblaze_runner(monkeypatch) -> None:
    monkeypatch.setenv("GENERATION_MODE", "genblaze")

    with database.SessionLocal() as db:
        runner = select_pipeline_runner(db)

    assert isinstance(runner, GenblazePipelineRunner)


def test_genblaze_mode_without_key_returns_setup_error(
    client: TestClient,
    monkeypatch,
) -> None:
    monkeypatch.setenv("GENERATION_MODE", "genblaze")
    monkeypatch.delenv("GENBLAZE_API_KEY", raising=False)
    project_id, version_id = create_project(client)

    response = auth_post(client, f"/api/projects/{project_id}/versions/{version_id}/generate")

    assert response.status_code == 400
    assert "GENBLAZE_API_KEY" in response.json()["detail"]


def test_genblaze_mode_writes_provider_assets(
    client: TestClient,
    monkeypatch,
) -> None:
    monkeypatch.setenv("GENERATION_MODE", "genblaze")
    monkeypatch.setenv("GENBLAZE_API_KEY", "test-key")
    monkeypatch.setenv("GENBLAZE_API_URL", "https://genblaze.example/generate")
    monkeypatch.setattr("httpx.post", lambda *args, **kwargs: FakeGenblazeResponse())
    project_id, version_id = create_project(client)

    response = auth_post(client, f"/api/projects/{project_id}/versions/{version_id}/generate")
    detail_response = client.get(f"/api/projects/{project_id}/versions/{version_id}")

    assert response.status_code == 200
    assert detail_response.json()["status"] == "ready_for_review"
    assets = detail_response.json()["assets"]
    genblaze_asset = next(asset for asset in assets if asset["filename"] == "frame-01.png")
    assert genblaze_asset["provider"] == "genblaze"
    assert genblaze_asset["model"] == "genblaze-demo"


def test_local_genblaze_adapter_returns_contract_assets(client: TestClient) -> None:
    response = client.post(
        "/api/dev/genblaze",
        json={
            "title": "Adapter Test",
            "director_note": "Return all expected files.",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    filenames = {asset["filename"] for asset in payload["assets"]}
    assert payload["provider"] == "genblaze-local-adapter"
    assert set(GENBLAZE_FILES).issubset(filenames)
