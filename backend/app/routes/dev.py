import base64
import json
import os

from fastapi import APIRouter, HTTPException, Request, status

router = APIRouter(prefix="/api/dev", tags=["dev"])


@router.post("/genblaze")
async def local_genblaze_adapter(request: Request) -> dict:
    if os.getenv("APP_ENV", "development") == "production":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Development adapter disabled",
        )

    payload = await request.json()
    title = payload.get("title", "Slate project")
    director_note = payload.get("director_note", "")

    return {
        "provider": "genblaze-local-adapter",
        "model": "local-dev-stub",
        "assets": [
            _json_asset(
                "scene-breakdown.json",
                "scene-breakdown",
                {
                    "title": title,
                    "beats": [
                        "Scene received by the local Genblaze adapter.",
                        "Breakdown returned in the Genblaze asset contract.",
                    ],
                    "director_note": director_note,
                },
            ),
            _json_asset(
                "style-bible.json",
                "style-bible",
                {
                    "palette": ["wet black", "terminal green", "cold white"],
                    "lighting": "Practical cinematic preview from local adapter.",
                    "director_note": director_note,
                },
            ),
            _json_asset(
                "shot-list.json",
                "shot-list",
                {
                    "shots": [
                        {"number": 1, "description": "Wide establishing frame."},
                        {"number": 2, "description": "Character closeup."},
                        {"number": 3, "description": "Action beat."},
                    ]
                },
            ),
            *[
                _binary_asset(f"mood-{index:02d}.png", "mood-board", "image/png", _png_bytes())
                for index in range(1, 4)
            ],
            _binary_asset("character-mara.png", "character-reference", "image/png", _png_bytes()),
            *[
                _binary_asset(f"frame-{index:02d}.png", "storyboard-frame", "image/png", _png_bytes())
                for index in range(1, 6)
            ],
            _text_asset(
                "captions.srt",
                "captions",
                "application/x-subrip",
                "1\n00:00:00,000 --> 00:00:03,000\nSlate local Genblaze preview.\n\n",
            ),
            _binary_asset(
                "temp-audio.mp3",
                "temp-audio",
                "audio/mpeg",
                b"ID3\x04\x00\x00\x00\x00\x00\x21SLATE LOCAL GENBLAZE AUDIO\n",
            ),
            _binary_asset(
                "animatic.mp4",
                "animatic",
                "video/mp4",
                b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isomSLATE LOCAL GENBLAZE VIDEO\n",
            ),
        ],
    }


def _json_asset(filename: str, kind: str, payload: dict) -> dict:
    return _text_asset(
        filename,
        kind,
        "application/json",
        json.dumps(payload, indent=2, sort_keys=True),
    )


def _text_asset(filename: str, kind: str, content_type: str, content: str) -> dict:
    return {
        "filename": filename,
        "kind": kind,
        "content_type": content_type,
        "content_base64": base64.b64encode(content.encode()).decode(),
    }


def _binary_asset(filename: str, kind: str, content_type: str, content: bytes) -> dict:
    return {
        "filename": filename,
        "kind": kind,
        "content_type": content_type,
        "content_base64": base64.b64encode(content).decode(),
    }


def _png_bytes() -> bytes:
    return bytes.fromhex(
        "89504e470d0a1a0a0000000d494844520000000100000001080200000090"
        "7753de0000000c4944415408d763606060000000040001f6173855000000"
        "0049454e44ae426082"
    )
