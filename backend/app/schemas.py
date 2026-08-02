from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class UserCreate(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8, max_length=200)
    display_name: str = Field(default="", max_length=120)


class UserLogin(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=200)


class UserRead(BaseModel):
    id: str
    email: str
    display_name: str
    plan: str = "demo"


class UserUpdate(BaseModel):
    display_name: str = Field(default="", max_length=120)


class ProjectCreate(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    logline: str = ""
    source_scene: str = ""
    genre: str = ""
    visual_style: str = ""
    aspect_ratio: str = "16:9"
    storyboard_frame_count: int = Field(default=6, ge=1, le=24)
    director_note: str = ""


class VersionCreate(BaseModel):
    director_note: str = ""


class ReviewInviteCreate(BaseModel):
    label: str = Field(default="Review link", max_length=120)
    version_id: str = ""


class VersionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    version_number: int
    title: str
    status: str
    storage_mode: str
    director_note: str
    created_at: datetime
    updated_at: datetime


class AssetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    kind: str
    filename: str
    storage_key: str
    b2_key: str
    content_type: str
    provider: str
    model: str
    sha256: str
    deleted_at: datetime | None = None
    created_at: datetime


class VersionDetailRead(VersionRead):
    assets: list[AssetRead] = []


class ManifestRead(BaseModel):
    project_id: str
    version_id: str
    title: str
    root_source: str
    assets: list[dict]
    approval_status: str
    provider: str
    model: str
    prompt: str
    created_at: str


class ManifestVerificationAssetRead(BaseModel):
    filename: str
    storage_key: str
    expected_sha256: str
    actual_sha256: str
    passed: bool


class ManifestVerificationRead(BaseModel):
    project_id: str
    version_id: str
    passed: bool
    assets: list[ManifestVerificationAssetRead]


class PipelineEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    version_id: str
    step: str
    status: str
    message: str
    created_at: datetime


class ApprovalRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    status: str
    reviewer_name: str
    notes: str
    created_at: datetime


class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    slug: str
    logline: str
    source_scene: str
    genre: str
    visual_style: str
    aspect_ratio: str
    storyboard_frame_count: int
    storage_mode: str
    approved_version_id: str
    published_at: datetime | None
    archived_at: datetime | None = None
    deleted_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    versions: list[VersionRead] = []
    assets: list[AssetRead] = []
    pipeline_events: list[PipelineEventRead] = []
    approvals: list[ApprovalRead] = []


class PublicPackRead(BaseModel):
    project_id: str
    version_id: str
    slug: str
    title: str
    scene_summary: str
    storyboard_frames: list[AssetRead]
    animatic: AssetRead | None
    shot_list: AssetRead | None
    production_pack: AssetRead | None
    manifest: AssetRead | None
    provenance_summary: dict


class ReviewInviteRead(BaseModel):
    id: str
    project_id: str
    version_id: str
    label: str
    review_url: str
    created_at: datetime


class UsageRead(BaseModel):
    plan: str
    generation_limit: int
    generation_count: int
    generation_remaining: int
