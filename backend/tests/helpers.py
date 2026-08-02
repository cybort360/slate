from fastapi.testclient import TestClient


def csrf_headers(client: TestClient) -> dict[str, str]:
    token = client.cookies.get("slate_csrf")
    assert token
    return {"X-CSRF-Token": token}


def auth_post(client: TestClient, path: str, **kwargs):
    headers = dict(kwargs.pop("headers", {}) or {})
    headers.update(csrf_headers(client))
    return client.post(path, headers=headers, **kwargs)
