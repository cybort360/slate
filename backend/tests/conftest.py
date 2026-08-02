from collections.abc import Generator

import pytest

from backend.app.security import reset_rate_limits


@pytest.fixture(autouse=True)
def isolate_external_state(monkeypatch) -> Generator[None, None, None]:
    for name in [
        "B2_KEY_ID",
        "B2_APPLICATION_KEY",
        "B2_BUCKET_NAME",
        "B2_ENDPOINT_URL",
        "B2_REGION",
        "GENERATION_MODE",
        "GENBLAZE_API_KEY",
        "GENBLAZE_API_URL",
        "GMI_API_KEY",
        "GMI_IMAGE_MODEL",
    ]:
        monkeypatch.delenv(name, raising=False)

    reset_rate_limits()
    yield
    reset_rate_limits()
