from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from backend.app.database import configure_database, init_database
from backend.app.main import app
from backend.tests.helpers import auth_post


@pytest.fixture
def client(tmp_path, monkeypatch) -> Generator[TestClient, None, None]:
    monkeypatch.setenv("LOCAL_STORAGE_ROOT", str(tmp_path / "slate"))
    configure_database(f"sqlite:///{tmp_path / 'slate-test.db'}")
    init_database(seed=False)

    with TestClient(app) as test_client:
        yield test_client


def signup(client: TestClient, email: str) -> None:
    response = client.post(
        "/api/auth/signup",
        json={
            "email": email,
            "password": "test-password",
            "display_name": "Security Tester",
        },
    )
    assert response.status_code == 201


def create_project(client: TestClient) -> dict:
    response = auth_post(
        client,
        "/api/projects",
        json={
            "title": "Private Scene",
            "source_scene": "Only the owner should read this.",
        },
    )
    assert response.status_code == 201
    return response.json()


def test_project_routes_require_sign_in(client: TestClient) -> None:
    response = client.get("/api/projects")

    assert response.status_code == 401
    assert response.json()["detail"] == "Sign in required"


def test_project_creation_requires_csrf(client: TestClient) -> None:
    signup(client, "csrf-owner@example.com")

    response = client.post(
        "/api/projects",
        json={
            "title": "Missing Token",
            "source_scene": "This request has no CSRF header.",
        },
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "CSRF token missing"


def test_signup_rejects_short_password(client: TestClient) -> None:
    response = client.post(
        "/api/auth/signup",
        json={
            "email": "short@example.com",
            "password": "short",
            "display_name": "Short Password",
        },
    )

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "password"]


def test_signin_rate_limit(client: TestClient) -> None:
    last_response = None

    for index in range(31):
        last_response = client.post(
            "/api/auth/signin",
            json={
                "email": f"missing-{index}@example.com",
                "password": "test-password",
            },
        )

    assert last_response is not None
    assert last_response.status_code == 429
    assert last_response.json()["detail"] == "Too many requests. Try again soon."


def test_project_is_hidden_from_other_users(client: TestClient) -> None:
    signup(client, "owner@example.com")
    project = create_project(client)
    auth_post(client, "/api/auth/signout")
    signup(client, "other@example.com")

    response = client.get(f"/api/projects/{project['id']}")

    assert response.status_code == 404


def test_unpublished_local_asset_is_hidden_from_other_users(client: TestClient) -> None:
    signup(client, "asset-owner@example.com")
    project = create_project(client)
    version_id = project["versions"][0]["id"]
    auth_post(client, f"/api/projects/{project['id']}/versions/{version_id}/generate")
    detail = client.get(f"/api/projects/{project['id']}/versions/{version_id}").json()
    scene_asset = next(asset for asset in detail["assets"] if asset["filename"] == "scene.txt")
    auth_post(client, "/api/auth/signout")
    signup(client, "asset-other@example.com")

    response = client.get(f"/local-assets/{scene_asset['storage_key']}")

    assert response.status_code == 404


def test_published_local_asset_is_public(client: TestClient) -> None:
    signup(client, "publisher@example.com")
    project = create_project(client)
    version_id = project["versions"][0]["id"]
    auth_post(client, f"/api/projects/{project['id']}/versions/{version_id}/generate")
    auth_post(client, f"/api/projects/{project['id']}/versions/{version_id}/approve")
    auth_post(client, f"/api/projects/{project['id']}/publish")
    detail = client.get(f"/api/projects/{project['id']}/versions/{version_id}").json()
    scene_asset = next(asset for asset in detail["assets"] if asset["filename"] == "scene.txt")
    auth_post(client, "/api/auth/signout")

    response = client.get(f"/local-assets/{scene_asset['storage_key']}")

    assert response.status_code == 200
