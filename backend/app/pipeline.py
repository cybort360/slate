import base64
import json
import os
import zipfile
from datetime import datetime, timezone
from io import BytesIO
from typing import Any, Callable, Protocol

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from backend.app.models import Asset, PipelineEvent, Project, Version
from backend.app.storage import LocalStorageService, create_asset_from_file


PIPELINE_STEPS = [
    "Save source scene",
    "Generate scene breakdown",
    "Generate visual style bible",
    "Generate mood board",
    "Generate character reference",
    "Generate storyboard frames",
    "Generate shot list",
    "Generate captions",
    "Generate temp audio",
    "Assemble animatic placeholder",
    "Create production pack ZIP",
    "Create provenance manifest",
    "Verify hashes",
    "Mark version ready for review",
]


class PipelineSetupError(RuntimeError):
    pass


class PipelineRunner(Protocol):
    def run(self, project: Project, version: Version) -> Version:
        ...


class MockPipelineRunner:
    def __init__(
        self,
        db: Session,
        storage: LocalStorageService | None = None,
    ) -> None:
        self.db = db
        self.storage = storage or LocalStorageService()
        self.events: list[dict[str, Any]] = []

    def run(self, project: Project, version: Version) -> Version:
        self._reset_generation(project.id, version.id)
        self._update_version_status(version, "generating")

        try:
            self._run_step(project, version, PIPELINE_STEPS[0], lambda: self._save_source(project, version))
            self._run_step(
                project,
                version,
                PIPELINE_STEPS[1],
                lambda: self._write_asset(
                    project,
                    version,
                    "scene-breakdown",
                    "scene-breakdown.json",
                    self._json_bytes(self._scene_breakdown(project)),
                    "application/json",
                ),
            )
            self._run_step(
                project,
                version,
                PIPELINE_STEPS[2],
                lambda: self._write_asset(
                    project,
                    version,
                    "style-bible",
                    "style-bible.json",
                    self._json_bytes(self._style_bible(project)),
                    "application/json",
                ),
            )
            self._run_step(project, version, PIPELINE_STEPS[3], lambda: self._generate_mood_board(project, version))
            self._run_step(
                project,
                version,
                PIPELINE_STEPS[4],
                lambda: self._write_asset(
                    project,
                    version,
                    "character-reference",
                    "character-mara.png",
                    self._png_bytes("Mara", "silver case, raincoat, terminal light"),
                    "image/png",
                ),
            )
            self._run_step(project, version, PIPELINE_STEPS[5], lambda: self._generate_storyboard(project, version))
            self._run_step(
                project,
                version,
                PIPELINE_STEPS[6],
                lambda: self._write_asset(
                    project,
                    version,
                    "shot-list",
                    "shot-list.json",
                    self._json_bytes(self._shot_list(project)),
                    "application/json",
                ),
            )
            self._run_step(
                project,
                version,
                PIPELINE_STEPS[7],
                lambda: self._write_asset(
                    project,
                    version,
                    "captions",
                    "captions.srt",
                    self._captions(),
                    "application/x-subrip",
                ),
            )
            self._run_step(
                project,
                version,
                PIPELINE_STEPS[8],
                lambda: self._write_asset(project, version, "temp-audio", "temp-audio.mp3", self._audio_bytes(), "audio/mpeg"),
            )
            self._run_step(
                project,
                version,
                PIPELINE_STEPS[9],
                lambda: self._write_asset(project, version, "animatic", "animatic.mp4", self._video_bytes(), "video/mp4"),
            )
            self._run_step(
                project,
                version,
                PIPELINE_STEPS[10],
                lambda: self._write_asset(
                    project,
                    version,
                    "production-pack",
                    "production-pack.zip",
                    self._zip_bytes(project.id, version.id),
                    "application/zip",
                ),
            )
            self._run_step(
                project,
                version,
                PIPELINE_STEPS[11],
                lambda: self._write_asset(
                    project,
                    version,
                    "provenance-manifest",
                    "provenance-manifest.json",
                    self._json_bytes(self._manifest(project, version)),
                    "application/json",
                ),
            )
            self._run_step(project, version, PIPELINE_STEPS[12], lambda: self._verify_asset_hashes(project.id, version.id))
            self._run_step(project, version, PIPELINE_STEPS[13], lambda: self._update_version_status(version, "ready_for_review"))
            self._write_asset(
                project,
                version,
                "pipeline-events",
                "events.ndjson",
                self.storage.read_file(project.id, version.id, "events.ndjson"),
                "application/x-ndjson",
            )
        except Exception as error:
            self._update_version_status(version, "failed")
            self._record_event(project.id, version.id, "Pipeline failed", "failed", str(error))
            raise

        self.db.refresh(version)
        return version

    def _save_source(self, project: Project, version: Version) -> None:
        self._write_asset(project, version, "scene", "scene.txt", project.source_scene, "text/plain")
        self._write_asset(
            project,
            version,
            "brief",
            "brief.json",
            self._json_bytes(self._brief(project, version)),
            "application/json",
        )

    def _generate_mood_board(self, project: Project, version: Version) -> None:
        for index in range(1, 4):
            self._write_asset(
                project,
                version,
                "mood-board",
                f"mood-{index:02d}.png",
                self._png_bytes(f"Mood {index}", project.visual_style),
                "image/png",
            )

    def _generate_storyboard(self, project: Project, version: Version) -> None:
        for index in range(1, 6):
            self._write_asset(
                project,
                version,
                "storyboard-frame",
                f"frame-{index:02d}.png",
                self._png_bytes(f"Frame {index}", "blocking and camera placeholder"),
                "image/png",
            )

    def _reset_generation(self, project_id: str, version_id: str) -> None:
        self.db.execute(delete(Asset).where(Asset.version_id == version_id))
        self.db.execute(delete(PipelineEvent).where(PipelineEvent.version_id == version_id))
        self.db.commit()
        self.storage.write_file(project_id, version_id, "events.ndjson", "")

    def _update_version_status(self, version: Version, status: str) -> None:
        version.status = status
        self.db.add(version)
        self.db.commit()
        self.db.refresh(version)

    def _record_event(
        self,
        project_id: str,
        version_id: str,
        step: str,
        status: str,
        message: str = "",
    ) -> None:
        event = PipelineEvent(
            project_id=project_id,
            version_id=version_id,
            step=step,
            status=status,
            message=message or step,
        )
        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)
        self.events.append(
            {
                "id": event.id,
                "step": event.step,
                "status": event.status,
                "message": event.message,
                "created_at": event.created_at.isoformat(),
            }
        )
        self.storage.append_file(
            project_id,
            version_id,
            "events.ndjson",
            f"{json.dumps(self.events[-1])}\n",
        )

    def _run_step(
        self,
        project: Project,
        version: Version,
        step: str,
        action: Callable[[], Any],
    ) -> None:
        self._record_event(project.id, version.id, step, "running")
        try:
            action()
        except Exception as error:
            self._record_event(project.id, version.id, step, "failed", str(error))
            raise

        self._record_event(project.id, version.id, step, "completed")

    def _write_asset(
        self,
        project: Project,
        version: Version,
        kind: str,
        filename: str,
        content: bytes | str,
        content_type: str,
        provider: str = "mock",
        model: str = "mock-generator",
    ) -> Asset:
        return create_asset_from_file(
            db=self.db,
            project_id=project.id,
            version_id=version.id,
            kind=kind,
            relative_path=filename,
            content=content,
            content_type=content_type,
            provider=provider,
            model=model,
            storage=self.storage,
        )

    def _asset_rows(self, project_id: str, version_id: str) -> list[Asset]:
        statement = (
            select(Asset)
            .where(Asset.project_id == project_id, Asset.version_id == version_id)
            .order_by(Asset.filename.asc())
        )
        return list(self.db.scalars(statement).all())

    def _verify_asset_hashes(self, project_id: str, version_id: str) -> None:
        for asset in self._asset_rows(project_id, version_id):
            digest = self.storage.sha256_file(project_id, version_id, asset.filename)
            if digest != asset.sha256:
                raise ValueError(f"Hash mismatch for {asset.filename}")

    def _manifest(self, project: Project, version: Version) -> dict[str, Any]:
        assets = [
            {
                "filename": asset.filename,
                "kind": asset.kind,
                "storage_key": asset.b2_key or asset.storage_key,
                "b2_key": asset.b2_key,
                "local_path": str(self.storage.asset_path(project.id, version.id, asset.filename)),
                "sha256": asset.sha256,
                "content_type": asset.content_type,
                "parent_assets": [],
                "provider": asset.provider,
                "model": asset.model,
                "prompt": self._prompt_for_asset(project, version, asset),
            }
            for asset in self._asset_rows(project.id, version.id)
            if asset.filename != "provenance-manifest.json"
        ]
        return {
            "project_id": project.id,
            "version_id": version.id,
            "title": project.title,
            "root_source": project.source_scene,
            "version_number": version.version_number,
            "approval_status": "pending",
            "provider": "mock",
            "model": "mock-generator",
            "prompt": version.director_note,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "verification_status": "pending",
            "assets": assets,
        }

    def _prompt_for_asset(
        self,
        project: Project,
        version: Version,
        asset: Asset,
    ) -> str:
        return (
            f"{project.title}: create {asset.kind} asset for version "
            f"{version.version_number}. Director note: {version.director_note}"
        )

    def _zip_bytes(self, project_id: str, version_id: str) -> bytes:
        output = BytesIO()
        assets = self._asset_rows(project_id, version_id)

        with zipfile.ZipFile(output, mode="w", compression=zipfile.ZIP_DEFLATED) as archive:
            for asset in assets:
                path = self.storage.asset_path(project_id, version_id, asset.filename)
                archive.write(path, arcname=asset.filename)

        return output.getvalue()

    def _brief(self, project: Project, version: Version) -> dict[str, Any]:
        return {
            "title": project.title,
            "genre": project.genre,
            "visual_style": project.visual_style,
            "aspect_ratio": project.aspect_ratio,
            "storyboard_frame_count": project.storyboard_frame_count,
            "director_note": version.director_note,
        }

    def _scene_breakdown(self, project: Project) -> dict[str, Any]:
        return {
            "location": "Terminal 9",
            "time": "Night rain",
            "characters": ["Mara"],
            "beats": [
                "Rain hits the terminal roof.",
                "Mara protects the silver case.",
                "The departure board cuts out.",
                "Footsteps turn into a chase cue.",
            ],
            "source_scene": project.source_scene,
        }

    def _style_bible(self, project: Project) -> dict[str, Any]:
        return {
            "palette": ["wet black", "sodium amber", "terminal green", "cold white"],
            "camera": "Controlled handheld with practical reflections.",
            "lighting": project.visual_style or "Rain-soaked practical terminal lighting.",
            "format": project.aspect_ratio,
        }

    def _shot_list(self, project: Project) -> dict[str, Any]:
        return {
            "shots": [
                {"number": 1, "description": "Wide terminal roof under rain."},
                {"number": 2, "description": "Mara grips the silver case."},
                {"number": 3, "description": "Departure board loses power."},
                {"number": 4, "description": "Reflection reveals motion behind Mara."},
                {"number": 5, "description": "Mara turns toward the exit path."},
            ],
            "requested_frame_count": project.storyboard_frame_count,
        }

    def _captions(self) -> str:
        return "1\n00:00:00,000 --> 00:00:03,000\nRain floods Terminal 9.\n\n"

    def _json_bytes(self, payload: dict[str, Any]) -> bytes:
        return json.dumps(payload, indent=2, sort_keys=True).encode()

    def _audio_bytes(self) -> bytes:
        return b"ID3\x04\x00\x00\x00\x00\x00\x21SLATE MOCK TEMP AUDIO\n"

    def _video_bytes(self) -> bytes:
        return b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isomSLATE MOCK ANIMATIC\n"

    def _png_bytes(self, title: str, detail: str) -> bytes:
        try:
            from PIL import Image, ImageDraw, ImageFont
        except ModuleNotFoundError:
            return bytes.fromhex(
                "89504e470d0a1a0a0000000d494844520000000100000001080200000090"
                "7753de0000000c4944415408d763606060000000040001f6173855000000"
                "0049454e44ae426082"
            )

        # Patent drawing sheet language: india ink on white bond, hairline
        # rules, 45deg section hatch, carmine reserved for reference numerals.
        ink = (15, 23, 42)
        ink_2 = (51, 65, 85)
        muted = (85, 103, 124)
        rule_line = (200, 207, 216)
        dim = (229, 231, 235)
        carmine = (176, 31, 46)
        bond = (255, 255, 255)
        paper = (251, 250, 245)

        image = Image.new("RGB", (960, 540), color=paper)
        draw = ImageDraw.Draw(image)
        title_font = _font(20, bold=True)
        label_font = _font(15, bold=True)
        body_font = _font(15)
        mono_font = _font(12)

        # Double ruled sheet border.
        draw.rectangle((14, 14, 946, 526), outline=ink, width=3)
        draw.rectangle((22, 22, 938, 518), outline=ink, width=1)

        # Sheet head: title left, figure datum right.
        draw.text((44, 36), f"SLATE MOCK — {title.upper()}", fill=ink, font=title_font)
        if "Mood" in title:
            fig_numeral = "2"
            caption = "RAIN-SOAKED NOIR PALETTE"
        elif "Frame" in title:
            fig_numeral = "3"
            caption = "STORYBOARD BLOCKING"
        else:
            fig_numeral = "1"
            caption = "CHARACTER REFERENCE"
        fig_text = f"FIG. {fig_numeral}"
        fig_width = draw.textlength(fig_text, font=label_font)
        draw.text((916 - fig_width, 40), "FIG. ", fill=ink, font=label_font)
        draw.text(
            (916 - fig_width + draw.textlength("FIG. ", font=label_font), 40),
            fig_numeral,
            fill=carmine,
            font=label_font,
        )
        draw.line((36, 78, 924, 78), fill=ink, width=1)

        if "Mood" in title:
            # Three palette plates: shadow (hatch), halftone (dim), key (bond).
            plates = [(70, "SHADOW", "hatch"), (360, "HALFTONE", "dim"), (650, "KEY", "bond")]
            for x0, plate_label, fill_kind in plates:
                box = (x0, 150, x0 + 240, 360)
                if fill_kind == "hatch":
                    _hatch_region(image, box, color=ink)
                elif fill_kind == "dim":
                    draw.rectangle(box, fill=dim)
                draw.rectangle(box, outline=ink, width=2)
                label_width = draw.textlength(plate_label, font=mono_font)
                draw.text((x0 + 120 - label_width / 2, 374), plate_label, fill=muted, font=mono_font)
            _leader(draw, "12", (110, 108), (190, 148), label_font, carmine, ink)
        elif "Frame" in title:
            # Storyboard frame with hatched ground and a camera-move arrow.
            frame_box = (70, 120, 620, 390)
            draw.rectangle(frame_box, fill=bond, outline=ink, width=2)
            _hatch_region(image, (70, 310, 620, 390), color=ink)
            draw.line((70, 310, 620, 310), fill=ink, width=1)
            draw.line((140, 300, 500, 180), fill=ink, width=2)
            draw.polygon([(500, 180), (478, 186), (492, 202)], fill=ink)
            _leader(draw, "18", (690, 150), (624, 200), label_font, carmine, ink)
            draw.text((700, 190), "CAMERA\nPUSH-IN", fill=ink_2, font=mono_font)
        else:
            # Character schematic: head ellipse, hatched torso, leader line.
            draw.ellipse((140, 120, 330, 310), fill=bond, outline=ink, width=2)
            _hatch_region(image, (150, 310, 320, 400), color=ink)
            draw.rectangle((150, 310, 320, 400), outline=ink, width=2)
            _leader(draw, "07", (430, 140), (332, 190), label_font, carmine, ink)
            draw.text((430, 180), "MARA —\nTERMINAL LIGHT", fill=ink_2, font=mono_font)

        # Specification line under the figure.
        draw.text((44, 424), caption, fill=ink, font=label_font)
        draw.line((36, 462, 924, 462), fill=rule_line, width=1)
        wrapped_detail = _wrap_text(detail or "Mock production asset", 68)
        draw.text((44, 478), wrapped_detail[:140], fill=ink_2, font=body_font)
        specimen = "MOCK MODE ASSET — NO PROVIDER CALL"
        specimen_width = draw.textlength(specimen, font=mono_font)
        draw.text((916 - specimen_width, 480), specimen, fill=muted, font=mono_font)

        output = BytesIO()
        image.save(output, format="PNG")
        return output.getvalue()


def _hatch_region(image, box, color=(15, 23, 42), pitch=8) -> None:
    """Fill a rect with 45deg section hatch lines, clipped to the rect."""
    from PIL import Image, ImageDraw

    mask = Image.new("L", image.size, 0)
    mask_draw = ImageDraw.Draw(mask)
    mask_draw.rectangle(box, fill=255)

    lines = Image.new("L", image.size, 0)
    line_draw = ImageDraw.Draw(lines)
    width, height = image.size
    for x in range(-height, width + height, pitch):
        line_draw.line((x, 0, x + height, height), fill=255, width=1)

    clipped = Image.composite(lines, Image.new("L", image.size, 0), mask)
    image.paste(Image.new("RGB", image.size, color), (0, 0), clipped)


def _leader(draw, numeral, numeral_xy, target_xy, font, carmine, ink) -> None:
    """Reference numeral with a leader line ending in a small open circle."""
    tx, ty = target_xy
    nx, ny = numeral_xy
    draw.text((nx, ny), numeral, fill=carmine, font=font)
    text_width = draw.textlength(numeral, font=font)
    start_x = nx + text_width + 8 if tx > nx else nx - 8
    mid_y = ny + 7
    elbow_x = start_x + 26 if tx > nx else start_x - 26
    draw.line((start_x, mid_y, elbow_x, mid_y), fill=ink, width=1)
    draw.line((elbow_x, mid_y, tx, ty), fill=ink, width=1)
    draw.ellipse((tx - 4, ty - 4, tx + 4, ty + 4), outline=ink, width=1)


def _font(size: int, bold: bool = False):
    try:
        from PIL import ImageFont
    except ModuleNotFoundError:
        return None

    candidates = [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/Library/Fonts/Arial Bold.ttf" if bold else "/Library/Fonts/Arial.ttf",
    ]

    for path in candidates:
        try:
            return ImageFont.truetype(path, size=size)
        except OSError:
            continue

    return ImageFont.load_default()


def _wrap_text(value: str, width: int) -> str:
    words = value.split()
    lines: list[str] = []
    current = ""

    for word in words:
        candidate = f"{current} {word}".strip()
        if len(candidate) > width and current:
            lines.append(current)
            current = word
        else:
            current = candidate

    if current:
        lines.append(current)

    return "\n".join(lines[:2])


class GenblazePipelineRunner:
    required_asset_files = {
        "scene-breakdown.json",
        "style-bible.json",
        "shot-list.json",
        "mood-01.png",
        "mood-02.png",
        "mood-03.png",
        "character-mara.png",
        "frame-01.png",
        "frame-02.png",
        "frame-03.png",
        "frame-04.png",
        "frame-05.png",
        "captions.srt",
        "temp-audio.mp3",
        "animatic.mp4",
    }

    def __init__(
        self,
        db: Session,
        storage: LocalStorageService | None = None,
    ) -> None:
        self.mock = MockPipelineRunner(db, storage)
        self.db = self.mock.db
        self.storage = self.mock.storage

    def run(self, project: Project, version: Version) -> Version:
        api_key = os.getenv("GENBLAZE_API_KEY", "")
        api_url = os.getenv("GENBLAZE_API_URL", "")

        if not api_key:
            raise PipelineSetupError(
                "GENERATION_MODE=genblaze requires GENBLAZE_API_KEY. "
                "Set GENBLAZE_API_KEY or switch GENERATION_MODE=mock."
            )

        if not api_url:
            raise PipelineSetupError(
                "GENERATION_MODE=genblaze requires GENBLAZE_API_URL. "
                "Set GENBLAZE_API_URL to the Genblaze production-pack endpoint."
            )

        self.mock._reset_generation(project.id, version.id)
        self.mock._update_version_status(version, "generating")

        try:
            self.mock._run_step(project, version, PIPELINE_STEPS[0], lambda: self.mock._save_source(project, version))
            payload = self._request_genblaze(project, version, api_url, api_key)
            self._write_genblaze_assets(project, version, payload)
            self.mock._run_step(
                project,
                version,
                PIPELINE_STEPS[10],
                lambda: self.mock._write_asset(
                    project,
                    version,
                    "production-pack",
                    "production-pack.zip",
                    self.mock._zip_bytes(project.id, version.id),
                    "application/zip",
                ),
            )
            self.mock._run_step(
                project,
                version,
                PIPELINE_STEPS[11],
                lambda: self.mock._write_asset(
                    project,
                    version,
                    "provenance-manifest",
                    "provenance-manifest.json",
                    self.mock._json_bytes(self._manifest(project, version, payload)),
                    "application/json",
                ),
            )
            self.mock._run_step(project, version, PIPELINE_STEPS[12], lambda: self.mock._verify_asset_hashes(project.id, version.id))
            self.mock._run_step(project, version, PIPELINE_STEPS[13], lambda: self.mock._update_version_status(version, "ready_for_review"))
            self.mock._write_asset(
                project,
                version,
                "pipeline-events",
                "events.ndjson",
                self.storage.read_file(project.id, version.id, "events.ndjson"),
                "application/x-ndjson",
            )
        except Exception as error:
            self.mock._update_version_status(version, "failed")
            self.mock._record_event(project.id, version.id, "Pipeline failed", "failed", str(error))
            raise

        self.db.refresh(version)
        return version

    def _request_genblaze(
        self,
        project: Project,
        version: Version,
        api_url: str,
        api_key: str,
    ) -> dict[str, Any]:
        import httpx

        request_payload = {
            "project_id": project.id,
            "version_id": version.id,
            "title": project.title,
            "source_scene": project.source_scene,
            "genre": project.genre,
            "visual_style": project.visual_style,
            "aspect_ratio": project.aspect_ratio,
            "storyboard_frame_count": project.storyboard_frame_count,
            "director_note": version.director_note,
            "required_assets": sorted(self.required_asset_files),
        }

        response = httpx.post(
            api_url,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json=request_payload,
            timeout=120,
        )
        response.raise_for_status()
        data = response.json()

        if not isinstance(data, dict) or not isinstance(data.get("assets"), list):
            raise PipelineSetupError(
                "Genblaze response must be JSON with an assets array."
            )

        return data

    def _write_genblaze_assets(
        self,
        project: Project,
        version: Version,
        payload: dict[str, Any],
    ) -> None:
        assets = payload.get("assets", [])
        filenames = {asset.get("filename", "") for asset in assets if isinstance(asset, dict)}
        missing = self.required_asset_files - filenames

        if missing:
            raise PipelineSetupError(
                f"Genblaze response missing required assets: {', '.join(sorted(missing))}"
            )

        for step in PIPELINE_STEPS[1:10]:
            self.mock._record_event(project.id, version.id, step, "running")
            for asset in assets:
                if self._step_for_asset(asset.get("filename", "")) != step:
                    continue
                self.mock._write_asset(
                    project,
                    version,
                    asset.get("kind", self._kind_for_filename(asset["filename"])),
                    asset["filename"],
                    self._asset_content(asset),
                    asset.get("content_type", "application/octet-stream"),
                )
                stored_asset = self.db.scalar(
                    select(Asset).where(
                        Asset.project_id == project.id,
                        Asset.version_id == version.id,
                        Asset.filename == asset["filename"],
                    )
                )
                if stored_asset is not None:
                    stored_asset.provider = payload.get("provider", "genblaze")
                    stored_asset.model = payload.get("model", "genblaze")
                    self.db.add(stored_asset)
                    self.db.commit()
            self.mock._record_event(project.id, version.id, step, "completed")

    def _asset_content(self, asset: dict[str, Any]) -> bytes | str:
        if "content_base64" in asset:
            return base64.b64decode(asset["content_base64"])

        if "content" in asset:
            return asset["content"]

        raise PipelineSetupError(
            f"Genblaze asset {asset.get('filename', '')} needs content or content_base64."
        )

    def _manifest(self, project: Project, version: Version, payload: dict[str, Any]) -> dict[str, Any]:
        manifest = self.mock._manifest(project, version)
        manifest["provider"] = payload.get("provider", "genblaze")
        manifest["model"] = payload.get("model", "genblaze")
        return manifest

    def _step_for_asset(self, filename: str) -> str:
        if filename == "scene-breakdown.json":
            return PIPELINE_STEPS[1]
        if filename == "style-bible.json":
            return PIPELINE_STEPS[2]
        if filename.startswith("mood-"):
            return PIPELINE_STEPS[3]
        if filename == "character-mara.png":
            return PIPELINE_STEPS[4]
        if filename.startswith("frame-"):
            return PIPELINE_STEPS[5]
        if filename == "shot-list.json":
            return PIPELINE_STEPS[6]
        if filename == "captions.srt":
            return PIPELINE_STEPS[7]
        if filename == "temp-audio.mp3":
            return PIPELINE_STEPS[8]
        if filename == "animatic.mp4":
            return PIPELINE_STEPS[9]
        return PIPELINE_STEPS[1]

    def _kind_for_filename(self, filename: str) -> str:
        if filename.startswith("mood-"):
            return "mood-board"
        if filename.startswith("frame-"):
            return "storyboard-frame"
        return filename.rsplit(".", 1)[0]


GMI_DEFAULT_IMAGE_MODEL = "seedream-5.0-lite"


class GmiStoryboardRunner(MockPipelineRunner):
    """Mock pipeline with real storyboard frames from GMI Cloud image models.

    Every asset except frame-01..05 comes from the mock runner. Frames are
    generated through the genblaze SDK; a frame that fails falls back to the
    mock placeholder so a provider blip cannot kill the whole version. The
    asset row always records which provider actually produced it.
    """

    def _generate_storyboard(self, project: Project, version: Version) -> None:
        if not os.getenv("GMI_API_KEY", ""):
            raise PipelineSetupError(
                "GENERATION_MODE=gmi requires GMI_API_KEY. "
                "Set GMI_API_KEY or switch GENERATION_MODE=mock."
            )

        model = os.getenv("GMI_IMAGE_MODEL", GMI_DEFAULT_IMAGE_MODEL)
        shots = self._shot_list(project)["shots"]
        for index in range(1, 6):
            prompt = self._frame_prompt(project, shots[index - 1]["description"])
            provider, asset_model = "gmicloud", model
            try:
                content = self._generate_frame_image(prompt, model)
            except Exception as error:
                content = self._png_bytes(f"Frame {index}", "blocking and camera placeholder")
                provider, asset_model = "mock", "mock-generator"
                self._record_event(
                    project.id,
                    version.id,
                    f"Frame {index} provider fallback",
                    "failed",
                    str(error)[:400],
                )
            self._write_asset(
                project,
                version,
                "storyboard-frame",
                f"frame-{index:02d}.png",
                content,
                "image/png",
                provider=provider,
                model=asset_model,
            )

    def _frame_prompt(self, project: Project, shot: str) -> str:
        parts = [
            "Cinematic storyboard frame",
            project.visual_style or "rain-soaked noir",
            f"genre: {project.genre}" if project.genre else "",
            f"shot: {shot}",
            f"scene: {project.source_scene[:400]}" if project.source_scene else "",
            "film production concept art, consistent character, wide composition",
        ]
        return ", ".join(part for part in parts if part)

    def _generate_frame_image(self, prompt: str, model: str) -> bytes:
        from genblaze_core import Modality, Pipeline
        from genblaze_gmicloud import GMICloudImageProvider

        result = (
            Pipeline("slate-storyboard")
            .step(
                GMICloudImageProvider(),
                model=model,
                prompt=prompt,
                modality=Modality.IMAGE,
                aspect_ratio="21:9",
            )
            .run(timeout=300, raise_on_failure=True)
        )
        url = result.run.steps[0].assets[0].url
        return self._fetch_png_bytes(url)

    @staticmethod
    def _fetch_png_bytes(url: str) -> bytes:
        import httpx

        response = httpx.get(url, timeout=120, follow_redirects=True)
        response.raise_for_status()

        from PIL import Image

        image = Image.open(BytesIO(response.content))
        if image.mode not in ("RGB", "L"):
            image = image.convert("RGB")
        output = BytesIO()
        image.save(output, format="PNG")
        return output.getvalue()


def select_pipeline_runner(
    db: Session,
    storage: LocalStorageService | None = None,
) -> PipelineRunner:
    mode = os.getenv("GENERATION_MODE", "mock").lower()

    if mode == "mock":
        return MockPipelineRunner(db, storage)

    if mode == "gmi":
        return GmiStoryboardRunner(db, storage)

    if mode == "genblaze":
        return GenblazePipelineRunner(db, storage)

    raise PipelineSetupError(
        f"Unsupported GENERATION_MODE={mode}. Use mock, gmi, or genblaze."
    )
