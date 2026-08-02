from pathlib import Path


def main() -> None:
    for path in Path("backend").rglob("*.py"):
        if ".venv" in path.parts:
            continue

        compile(path.read_text(), str(path), "exec")


if __name__ == "__main__":
    main()
