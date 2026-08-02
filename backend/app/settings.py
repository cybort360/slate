import os
from pathlib import Path


def load_dotenv_if_present() -> None:
    env_path = _find_env_file()

    if env_path is None:
        return

    for raw_line in env_path.read_text().splitlines():
        line = raw_line.strip()

        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def _find_env_file() -> Path | None:
    current = Path.cwd()

    for path in [current, *current.parents]:
        candidate = path / ".env"
        if candidate.is_file():
            return candidate

    return None
