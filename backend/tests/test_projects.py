from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from backend.app.database import configure_database, init_database
from backend.app.main import app
from backend.tests.helpers import auth_post


@pytest.fixture
def client(tmp_path) -> Generator[TestClient, None, None]:
    configure_database(f"sqlite:///{tmp_path / 'slate-test.db'}")
    init_database(seed=True)

    with TestClient(app) as test_client:
        test_client.post(
            "/api/auth/signup",
            json={
                "email": "projects@example.com",
                "password": "test-password",
                "display_name": "Project Tester",
            },
        )
        yield test_client


def test_create_project(client: TestClient) -> None:
    response = auth_post(
        client,
        "/api/projects",
        json={
            "title": "Market Chase",
            "logline": "A field producer loses a witness in a crowded market.",
            "source_scene": "The camera pushes through tarps as the rain starts.",
            "genre": "Thriller",
            "visual_style": "Handheld night exterior",
            "aspect_ratio": "2.39:1",
            "storyboard_frame_count": 8,
            "director_note": "Keep the scene handheld and urgent.",
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Market Chase"
    assert data["slug"] == "market-chase"
    assert data["genre"] == "Thriller"
    assert data["visual_style"] == "Handheld night exterior"
    assert data["aspect_ratio"] == "2.39:1"
    assert data["storyboard_frame_count"] == 8
    assert data["versions"][0]["version_number"] == 1
    assert data["versions"][0]["status"] == "draft"
    assert data["versions"][0]["storage_mode"] == "local"
    assert data["versions"][0]["director_note"] == "Keep the scene handheld and urgent."

    detail_response = client.get(f"/api/projects/{data['id']}")
    assert detail_response.status_code == 200
    assert detail_response.json()["id"] == data["id"]


def test_list_projects_includes_created_project(client: TestClient) -> None:
    auth_post(
        client,
        "/api/projects",
        json={
            "title": "Dock Revision",
            "logline": "A fixer waits beside the wrong container.",
        },
    )

    response = client.get("/api/projects")

    assert response.status_code == 200
    titles = {project["title"] for project in response.json()}
    assert "Dock Revision" in titles


def test_create_and_get_project_version(client: TestClient) -> None:
    project_response = auth_post(
        client,
        "/api/projects",
        json={
            "title": "Terminal Revision",
            "director_note": "Start with colder practical light.",
        },
    )
    project_id = project_response.json()["id"]

    version_response = auth_post(
        client,
        f"/api/projects/{project_id}/versions",
        json={
            "director_note": "Push the second pass toward tighter closeups.",
        },
    )

    assert version_response.status_code == 201
    version = version_response.json()
    assert version["version_number"] == 2
    assert version["status"] == "draft"
    assert version["storage_mode"] == "local"
    assert version["director_note"] == "Push the second pass toward tighter closeups."

    detail_response = client.get(
        f"/api/projects/{project_id}/versions/{version['id']}"
    )
    assert detail_response.status_code == 200
    assert detail_response.json()["id"] == version["id"]


def test_usage_review_invite_archive_and_delete(client: TestClient) -> None:
    project_response = auth_post(
        client,
        "/api/projects",
        json={
            "title": "Review Flow",
            "source_scene": "A reviewer checks an unpublished pack.",
        },
    )
    project = project_response.json()
    version_id = project["versions"][0]["id"]

    auth_post(client, f"/api/projects/{project['id']}/versions/{version_id}/generate")
    usage_response = client.get("/api/projects/usage/me")
    invite_response = auth_post(
        client,
        f"/api/projects/{project['id']}/invites",
        json={"version_id": version_id, "label": "Producer review"},
    )

    assert usage_response.status_code == 200
    assert usage_response.json()["generation_count"] == 1
    assert invite_response.status_code == 200
    assert invite_response.json()["review_url"].startswith("/review/")

    token = invite_response.json()["review_url"].rsplit("/", 1)[-1]
    public_review_response = client.get(f"/api/public/review/{token}")

    assert public_review_response.status_code == 200
    assert public_review_response.json()["title"] == "Review Flow"

    archive_response = auth_post(client, f"/api/projects/{project['id']}/archive")
    delete_response = client.delete(
        f"/api/projects/{project['id']}",
        headers={"X-CSRF-Token": client.cookies.get("slate_csrf")},
    )
    list_response = client.get("/api/projects")

    assert archive_response.status_code == 200
    assert archive_response.json()["archived_at"] is not None
    assert delete_response.status_code == 200
    assert project["id"] not in {item["id"] for item in list_response.json()}
