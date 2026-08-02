import hashlib
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from sqlalchemy.orm import Session

from backend.app.models import Asset


def get_local_storage_root() -> Path:
    return Path(os.getenv("LOCAL_STORAGE_ROOT", ".local-storage/slate"))


@dataclass(frozen=True)
class B2Settings:
    key_id: str
    application_key: str
    bucket_name: str
    endpoint_url: str
    region: str
    prefix: str = "slate"


class S3CompatibleClient(Protocol):
    def upload_file(
        self,
        Filename: str,
        Bucket: str,
        Key: str,
        ExtraArgs: dict | None = None,
    ) -> None:
        ...

    def download_fileobj(self, Bucket: str, Key: str, Fileobj) -> None:
        ...


def get_b2_settings() -> B2Settings | None:
    key_id = os.getenv("B2_KEY_ID", "")
    application_key = os.getenv("B2_APPLICATION_KEY", "")
    bucket_name = os.getenv("B2_BUCKET_NAME", "")
    endpoint_url = os.getenv("B2_ENDPOINT_URL", "")
    region = os.getenv("B2_REGION", "")
    prefix = os.getenv("B2_PREFIX", "slate")

    if not all([key_id, application_key, bucket_name, endpoint_url, region]):
        return None

    return B2Settings(
        key_id=key_id,
        application_key=application_key,
        bucket_name=bucket_name,
        endpoint_url=endpoint_url,
        region=region,
        prefix=prefix.strip("/"),
    )


def create_b2_client(settings: B2Settings) -> S3CompatibleClient:
    import boto3

    return boto3.client(
        "s3",
        aws_access_key_id=settings.key_id,
        aws_secret_access_key=settings.application_key,
        endpoint_url=settings.endpoint_url,
        region_name=settings.region,
    )


class LocalStorageService:
    def __init__(
        self,
        root: Path | str | None = None,
        b2_settings: B2Settings | None = None,
        b2_client: S3CompatibleClient | None = None,
    ) -> None:
        self.root = Path(root) if root is not None else get_local_storage_root()
        self.b2_settings = b2_settings if b2_settings is not None else get_b2_settings()
        self._b2_client = b2_client

    @property
    def is_b2_active(self) -> bool:
        return self.b2_settings is not None

    def version_dir(self, project_id: str, version_id: str) -> Path:
        return self.root / "projects" / project_id / "versions" / version_id

    def asset_path(self, project_id: str, version_id: str, relative_path: str) -> Path:
        safe_path = self._safe_relative_path(relative_path)
        return self.version_dir(project_id, version_id) / safe_path

    def write_file(
        self,
        project_id: str,
        version_id: str,
        relative_path: str,
        content: bytes | str,
    ) -> Path:
        path = self.asset_path(project_id, version_id, relative_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        if isinstance(content, str):
            path.write_text(content)
        else:
            path.write_bytes(content)

        return path

    def read_file(self, project_id: str, version_id: str, relative_path: str) -> bytes:
        path = self.asset_path(project_id, version_id, relative_path)

        if path.is_file():
            return path.read_bytes()

        if self.is_b2_active:
            self.download_file(project_id, version_id, relative_path)
            return path.read_bytes()

        return path.read_bytes()

    def append_file(
        self,
        project_id: str,
        version_id: str,
        relative_path: str,
        content: bytes | str,
    ) -> Path:
        path = self.asset_path(project_id, version_id, relative_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        if isinstance(content, str):
            with path.open("a") as file:
                file.write(content)
        else:
            with path.open("ab") as file:
                file.write(content)

        return path

    def file_exists(self, project_id: str, version_id: str, relative_path: str) -> bool:
        return self.asset_path(project_id, version_id, relative_path).is_file()

    def sha256_file(self, project_id: str, version_id: str, relative_path: str) -> str:
        path = self.asset_path(project_id, version_id, relative_path)

        if not path.is_file() and self.is_b2_active:
            self.download_file(project_id, version_id, relative_path)

        digest = hashlib.sha256()

        with path.open("rb") as file:
            for chunk in iter(lambda: file.read(1024 * 1024), b""):
                digest.update(chunk)

        return digest.hexdigest()

    def storage_key(self, project_id: str, version_id: str, relative_path: str) -> str:
        safe_path = self._safe_relative_path(relative_path)
        return f"projects/{project_id}/versions/{version_id}/{safe_path.as_posix()}"

    def b2_key(self, project_id: str, version_id: str, relative_path: str) -> str:
        if self.b2_settings is None:
            return ""

        return f"{self.b2_settings.prefix}/{self.storage_key(project_id, version_id, relative_path)}"

    def upload_file(
        self,
        project_id: str,
        version_id: str,
        relative_path: str,
        content_type: str,
    ) -> str:
        if self.b2_settings is None:
            return ""

        path = self.asset_path(project_id, version_id, relative_path)
        key = self.b2_key(project_id, version_id, relative_path)
        self.b2_client.upload_file(
            Filename=str(path),
            Bucket=self.b2_settings.bucket_name,
            Key=key,
            ExtraArgs={"ContentType": content_type},
        )
        return key

    def download_file(self, project_id: str, version_id: str, relative_path: str) -> Path:
        if self.b2_settings is None:
            raise FileNotFoundError(relative_path)

        path = self.asset_path(project_id, version_id, relative_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        with path.open("wb") as file:
            self.b2_client.download_fileobj(
                Bucket=self.b2_settings.bucket_name,
                Key=self.b2_key(project_id, version_id, relative_path),
                Fileobj=file,
            )

        return path

    @property
    def b2_client(self) -> S3CompatibleClient:
        if self.b2_settings is None:
            raise RuntimeError("B2 credentials are not configured")

        if self._b2_client is None:
            self._b2_client = create_b2_client(self.b2_settings)

        return self._b2_client

    def public_asset_url(self, project_id: str, version_id: str, relative_path: str) -> str:
        return f"/local-assets/{self.storage_key(project_id, version_id, relative_path)}"

    def _safe_relative_path(self, relative_path: str) -> Path:
        path = Path(relative_path)

        if path.is_absolute() or ".." in path.parts:
            raise ValueError("Asset path must stay inside the version directory")

        return path


def create_asset_from_file(
    db: Session,
    project_id: str,
    version_id: str,
    kind: str,
    relative_path: str,
    content: bytes | str,
    content_type: str,
    provider: str = "mock",
    model: str = "mock-generator",
    storage: LocalStorageService | None = None,
) -> Asset:
    storage_service = storage or LocalStorageService()
    storage_service.write_file(project_id, version_id, relative_path, content)
    b2_key = storage_service.upload_file(
        project_id,
        version_id,
        relative_path,
        content_type,
    )
    asset = Asset(
        project_id=project_id,
        version_id=version_id,
        kind=kind,
        filename=Path(relative_path).name,
        storage_key=storage_service.storage_key(project_id, version_id, relative_path),
        b2_key=b2_key,
        content_type=content_type,
        provider=provider,
        model=model,
        sha256=storage_service.sha256_file(project_id, version_id, relative_path),
    )

    db.add(asset)
    db.commit()
    db.refresh(asset)
    return asset
