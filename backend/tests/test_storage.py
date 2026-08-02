import hashlib
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.app import database
from backend.app.main import app
from backend.app.models import Asset
from backend.app.storage import B2Settings, LocalStorageService, create_asset_from_file
from backend.tests.helpers import auth_post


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
        self.objects[Key] = Path(Filename).read_bytes()

    def download_fileobj(self, Bucket, Key, Fileobj) -> None:
        Fileobj.write(self.objects[Key])


@pytest.fixture
def client(tmp_path, monkeypatch) -> Generator[TestClient, None, None]:
    monkeypatch.setenv("LOCAL_STORAGE_ROOT", str(tmp_path / "slate"))
    database.configure_database(f"sqlite:///{tmp_path / 'slate-test.db'}")
    database.init_database(seed=False)

    with TestClient(app) as test_client:
        test_client.post(
            "/api/auth/signup",
            json={
                "email": "storage@example.com",
                "password": "test-password",
                "display_name": "Storage Tester",
            },
        )
        yield test_client


def create_project(client: TestClient) -> tuple[str, str]:
    response = auth_post(
        client,
        "/api/projects",
        json={
            "title": "Storage Test",
            "source_scene": "A folder appears in local storage.",
        },
    )
    data = response.json()
    return data["id"], data["versions"][0]["id"]


def test_write_file(client: TestClient, tmp_path) -> None:
    project_id, version_id = create_project(client)
    storage = LocalStorageService(tmp_path / "slate")

    path = storage.write_file(project_id, version_id, "scene.txt", "rain")

    assert path == tmp_path / "slate" / "projects" / project_id / "versions" / version_id / "scene.txt"
    assert storage.file_exists(project_id, version_id, "scene.txt")
    assert storage.read_file(project_id, version_id, "scene.txt") == b"rain"


def test_sha256_hash(client: TestClient, tmp_path) -> None:
    project_id, version_id = create_project(client)
    storage = LocalStorageService(tmp_path / "slate")
    storage.write_file(project_id, version_id, "brief.json", b'{"ok":true}')

    expected = hashlib.sha256(b'{"ok":true}').hexdigest()

    assert storage.sha256_file(project_id, version_id, "brief.json") == expected


def test_asset_row_creation(client: TestClient, tmp_path) -> None:
    project_id, version_id = create_project(client)
    storage = LocalStorageService(tmp_path / "slate")

    with database.SessionLocal() as db:
        asset = create_asset_from_file(
            db=db,
            project_id=project_id,
            version_id=version_id,
            kind="scene",
            relative_path="scene.txt",
            content="terminal rain",
            content_type="text/plain",
            storage=storage,
        )
        stored_asset = db.scalar(select(Asset).where(Asset.id == asset.id))

    assert stored_asset is not None
    assert stored_asset.filename == "scene.txt"
    assert stored_asset.storage_key == f"projects/{project_id}/versions/{version_id}/scene.txt"
    assert stored_asset.content_type == "text/plain"
    assert stored_asset.sha256 == hashlib.sha256(b"terminal rain").hexdigest()
    assert storage.public_asset_url(project_id, version_id, "scene.txt") == (
        f"/local-assets/projects/{project_id}/versions/{version_id}/scene.txt"
    )


def test_b2_upload_sets_asset_key(client: TestClient, tmp_path) -> None:
    project_id, version_id = create_project(client)
    fake_client = FakeB2Client()
    settings = B2Settings(
        key_id="key-id",
        application_key="application-key",
        bucket_name="slate-bucket",
        endpoint_url="https://s3.us-west-004.backblazeb2.com",
        region="us-west-004",
        prefix="slate",
    )
    storage = LocalStorageService(
        tmp_path / "slate",
        b2_settings=settings,
        b2_client=fake_client,
    )

    with database.SessionLocal() as db:
        asset = create_asset_from_file(
            db=db,
            project_id=project_id,
            version_id=version_id,
            kind="scene",
            relative_path="scene.txt",
            content="terminal rain",
            content_type="text/plain",
            storage=storage,
        )
        stored_asset = db.scalar(select(Asset).where(Asset.id == asset.id))

    expected_key = f"slate/projects/{project_id}/versions/{version_id}/scene.txt"
    assert stored_asset is not None
    assert stored_asset.b2_key == expected_key
    assert fake_client.uploads[0]["bucket"] == "slate-bucket"
    assert fake_client.uploads[0]["key"] == expected_key
    assert fake_client.uploads[0]["extra_args"] == {"ContentType": "text/plain"}


def test_b2_download_supports_hash_when_local_file_is_missing(
    client: TestClient,
    tmp_path,
) -> None:
    project_id, version_id = create_project(client)
    fake_client = FakeB2Client()
    settings = B2Settings(
        key_id="key-id",
        application_key="application-key",
        bucket_name="slate-bucket",
        endpoint_url="https://s3.us-west-004.backblazeb2.com",
        region="us-west-004",
        prefix="slate",
    )
    storage = LocalStorageService(
        tmp_path / "slate",
        b2_settings=settings,
        b2_client=fake_client,
    )
    storage.write_file(project_id, version_id, "scene.txt", "remote bytes")
    storage.upload_file(project_id, version_id, "scene.txt", "text/plain")
    storage.asset_path(project_id, version_id, "scene.txt").unlink()

    expected = hashlib.sha256(b"remote bytes").hexdigest()

    assert storage.sha256_file(project_id, version_id, "scene.txt") == expected
