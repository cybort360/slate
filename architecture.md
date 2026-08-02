# Slate Architecture

Slate is an AI pre-production vault for cinematic teams. It turns a script scene into a versioned production pack with storyboards, an animatic, shot lists, temp audio, captions, provenance, and a durable Backblaze B2 archive.

The system is designed around one principle: the demo must run end to end in mock mode before any live AI provider joins the pipeline.

## Product Flow

```txt
Script scene
  -> Project record
  -> Version record
  -> Pipeline events
  -> Generated assets
  -> Local or B2 storage
  -> Provenance manifest
  -> Hash verification
  -> Version comparison
  -> Approved production pack
```

## Runtime Architecture

```txt
Next.js UI
  -> FastAPI backend
  -> SQLite database
  -> Mock or Genblaze pipeline runner
  -> Local storage or Backblaze B2
  -> Manifest and hash verifier
```

## Frontend

The frontend is a Next.js app. It provides the production workflow judges see during the demo.

Core screens:

- `/`
- `/projects/new`
- `/projects/[id]`
- `/projects/[id]/versions/[versionId]`
- `/projects/[id]/compare`
- `/public/packs/[slug]`
- `/architecture`

The UI should feel like a production workspace. It should emphasize version status, frame grids, B2 object paths, manifest verification, and side-by-side review.

## Backend

The backend is a Python FastAPI service. It owns project state, version state, pipeline execution, storage writes, and provenance.

Core responsibilities:

- Create projects and versions.
- Run the generation pipeline.
- Emit Server-Sent Events for live progress.
- Generate or upload assets.
- Store asset metadata in SQLite.
- Write provenance manifests.
- Verify SHA-256 hashes.
- Approve and publish production packs.

## Database

SQLite is the MVP database. It keeps the demo simple and portable.

Tables:

- `projects`
- `versions`
- `assets`
- `pipeline_events`
- `approvals`

The database stores metadata. Files live in local storage during development or Backblaze B2 when credentials exist.

## Pipeline

The mock pipeline mirrors the planned Genblaze pipeline.

```txt
Save source scene
  -> Generate scene breakdown
  -> Generate visual style bible
  -> Generate mood board
  -> Generate character reference
  -> Generate storyboard frames
  -> Generate shot list
  -> Generate captions
  -> Generate temp audio
  -> Assemble animatic with FFmpeg
  -> Create production pack ZIP
  -> Upload assets to storage
  -> Create provenance manifest
  -> Verify hashes
  -> Mark version ready for review
```

Every step writes a `pipeline_events` row and appends to `events.ndjson`.

## Mock Mode

Mock mode is the default. It must work with only:

```env
GENERATION_MODE=mock
DATABASE_URL=sqlite:///./slate.db
```

Mock mode creates realistic placeholder outputs:

- `scene.txt`
- `brief.json`
- `scene-breakdown.json`
- `style-bible.json`
- `shot-list.json`
- `mood-01.png`
- `mood-02.png`
- `mood-03.png`
- `character-mara.png`
- `frame-01.png`
- `frame-02.png`
- `frame-03.png`
- `frame-04.png`
- `frame-05.png`
- `captions.srt`
- `temp-audio.mp3`
- `animatic.mp4`
- `production-pack.zip`
- `provenance-manifest.json`
- `events.ndjson`

Mock assets follow the same database, storage, event, and manifest shape as real provider outputs.

## Storage

Slate supports two storage modes.

Local mock storage:

```txt
.local-storage/slate/projects/{project_id}/versions/{version_id}/
```

Backblaze B2 storage:

```txt
slate/
  projects/{project_id}/input/
  projects/{project_id}/versions/{version_id}/breakdown/
  projects/{project_id}/versions/{version_id}/moodboard/
  projects/{project_id}/versions/{version_id}/characters/
  projects/{project_id}/versions/{version_id}/storyboard/
  projects/{project_id}/versions/{version_id}/shotlist/
  projects/{project_id}/versions/{version_id}/animatic/
  projects/{project_id}/versions/{version_id}/audio/
  projects/{project_id}/versions/{version_id}/final/
  projects/{project_id}/versions/{version_id}/logs/
  projects/{project_id}/versions/{version_id}/manifests/
```

The UI must show the active storage mode:

- `Storage mode: Backblaze B2`
- `Storage mode: Local mock storage`

## Provenance

Slate tracks what it creates. It does not claim to prove training data lineage.

The manifest records:

- Input scene
- Prompt or instruction
- Provider
- Model
- Parameters
- Output file
- Storage key
- SHA-256 hash
- Parent assets
- Version ID
- Timestamp
- Verification status

Hash verification compares current asset hashes against the manifest. A verified manifest gives reviewers confidence the production pack still matches the archived files.

## Versioning

Each project holds one or more versions. Version 1 starts from the original director note. Later versions start from revision notes.

Example revision:

```txt
Make it colder, more noir, less colorful, and increase tension before Mara runs.
```

The comparison page shows:

- Mood board differences
- Storyboard frame differences
- Shot list changes
- Animatic previews
- Manifest differences
- B2 folder differences

## Genblaze Plan

Genblaze should orchestrate the same pipeline contract after mock mode works.

The UI, database, manifest, and event format should stay stable when moving from mock generation to provider-backed generation.

Integration order:

1. Text generation for breakdowns, style bibles, and shot lists.
2. Image generation for mood boards and storyboard frames.
3. Audio generation for temp ambience.
4. FFmpeg animatic assembly.
5. Real video generation only after the core demo works.

## Deployment Shape

Required services:

- Next.js frontend
- FastAPI backend
- SQLite database file
- Backblaze B2 bucket
- Optional provider API keys

Required environment:

```env
APP_ENV=development
APP_BASE_URL=http://localhost:3000
API_BASE_URL=http://localhost:8000
DATABASE_URL=sqlite:///./slate.db
B2_KEY_ID=
B2_APPLICATION_KEY=
B2_BUCKET_NAME=slatevault-cybort360-media
B2_ENDPOINT_URL=
B2_REGION=
B2_PREFIX=slate
GENERATION_MODE=mock
GENBLAZE_API_KEY=
OPENAI_API_KEY=
GOOGLE_API_KEY=
ELEVENLABS_API_KEY=
RUNWAY_API_KEY=
LUMA_API_KEY=
```

## Demo Path

Use the seeded project:

```txt
Rain at Terminal 9
```

Demo steps:

1. Create the project from the rainy bus station scene.
2. Run the pipeline.
3. Show live progress events.
4. Open the production pack.
5. Play the animatic.
6. Create Version 2 from the colder noir revision note.
7. Compare Version 1 and Version 2.
8. Open provenance.
9. Show B2 paths, hashes, parent lineage, and verification.

## Submission Criteria

Slate is submission-ready when:

1. A judge creates a project from a script scene.
2. The app runs a visible multi-step pipeline.
3. The app creates five storyboard frames.
4. The app creates a mood board.
5. The app creates a shot list.
6. The app creates an animatic MP4.
7. The app uploads assets to Backblaze B2.
8. The app displays B2 object paths.
9. The app creates a provenance manifest.
10. The app verifies hashes from the manifest.
11. The app creates Version 2 from a director note.
12. The app shows side-by-side version comparison.
13. The app publishes an approved production pack page.
14. The README explains B2 and Genblaze usage.
15. The deployed app works during judging.
