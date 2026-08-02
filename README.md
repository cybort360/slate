# Slate

Slate is a mock-first pre-production workspace for cinematic teams. It turns a
scene into versioned production packs with storyboard frames, mood boards, shot
lists, temp audio, an animatic placeholder, provenance, hash verification, and a
published review page.

The app runs without provider keys. Mock mode creates deterministic local assets
so the full demo path works before live AI providers join the pipeline.

## Design System

The interface is drawn as a witnessed utility-patent drawing sheet: india ink on
white bond, hairline rules, 45° section hatch, chamfered enclosures, and a single
carmine annotation ink reserved for examination and failure. The full system —
tokens, type scale, named rules, and shipped components — lives in
`frontend/DESIGN.md` (with a machine-readable sidecar in
`frontend/.impeccable/design.json`). Mock-generated image assets are rendered in
the same line-engraving language by `MockPipelineRunner._png_bytes`, so generated
packs stay on-world. Follow `frontend/DESIGN.md` for any new screen or component.

## Project Structure

```txt
frontend/
backend/
.local-storage/
architecture.md
README.md
.env.example
```

## Requirements

- Node.js and npm
- Python 3.14 or newer

## Setup

Install frontend packages:

```sh
npm install
```

Create the backend virtual environment and install backend packages:

```sh
npm run install:backend
```

Copy the example environment file if you want local overrides:

```sh
cp .env.example .env
```

## Local Development

Run both services:

```sh
npm run dev
```

Run each service in its own terminal:

```sh
npm run dev:frontend
npm run dev:backend
```

Ports:

- Frontend: `http://localhost:3000`
- Backend: `http://localhost:8000`

Health check:

```sh
curl http://localhost:8000/health
```

Expected response:

```json
{
  "status": "ok",
  "service": "slate-api",
  "generation_mode": "mock"
}
```

## Security Defaults

Slate uses cookie authentication with server-side sessions.

Set these values before deployment:

```env
APP_ENV=production
APP_SECRET=
FRONTEND_ORIGIN=https://your-frontend-origin.example
```

Current protections:

- Passwords are stored as PBKDF2-SHA256 hashes.
- Session tokens are stored as SHA-256 hashes.
- Session cookies are `HttpOnly` and `SameSite=Lax`.
- Production cookies use the `Secure` flag when `APP_ENV=production`.
- Authenticated write routes require an `X-CSRF-Token` header tied to the
  session cookie.
- Signup, signin, project creation, version creation, generation,
  verification, approval, and publishing have basic in-memory rate limits.
- Local asset URLs only serve private assets to the owning user. Public users
  only receive assets from approved published packs.
- Review links use token-gated asset access for unpublished review packs.
- Backend and frontend responses set basic security headers.

For multi-process production, replace the in-memory limiter with Redis or a
managed edge rate-limit service.

## Database

SQLite remains the default local database:

```env
DATABASE_URL=sqlite:///./slate.db
AUTO_CREATE_TABLES=true
```

For production, use a free Neon Postgres database. Copy the Neon pooled
connection string into `DATABASE_URL`, then use the SQLAlchemy psycopg driver
prefix:

```env
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST/DB?sslmode=require
AUTO_CREATE_TABLES=false
```

Run migrations before starting the backend:

```sh
npm run db:migrate
```

Useful migration commands:

```sh
npm run db:migrate
npm run db:revision -- "migration name"
npm run db:stamp
```

Local SQLite still runs lightweight table creation and additive MVP migrations
on startup. Hosted Postgres expects Alembic migrations, so schema changes stay
controlled.

## Mock Mode

Mock mode is the default:

```env
GENERATION_MODE=mock
DATABASE_URL=sqlite:///./slate.db
LOCAL_STORAGE_ROOT=.local-storage/slate
```

Generated files land under:

```txt
.local-storage/slate/projects/{project_id}/versions/{version_id}/
```

Mock generation writes the same database rows, pipeline events, asset metadata,
hashes, and manifest shape planned for provider-backed generation. Mock image
assets are drawn in the patent-sheet line-engraving language by
`MockPipelineRunner._png_bytes`.

## GMI Storyboard Mode

GMI mode is the first real-provider slice: the pipeline is identical to mock
mode except the five storyboard frames are generated live via GMI Cloud image
models through the [genblaze SDK](https://github.com/backblaze-labs/genblaze).

```env
GENERATION_MODE=gmi
GMI_API_KEY=
GMI_IMAGE_MODEL=seedream-5.0-lite
```

Behavior:

- `frame-01..05.png` are real generated images (asset rows record
  `provider=gmicloud` and the model used); every other asset stays mock
- A frame that fails falls back to the mock placeholder and records a
  `provider fallback` pipeline event, so a provider outage cannot kill a
  version — the asset row always shows which provider produced it
- Missing `GMI_API_KEY`: the generate endpoint returns a clear setup error
- Frames take ~30–60s each, so a full generation runs for several minutes


## Backblaze B2 Usage

Slate uses local storage when B2 credentials are missing. Add all B2 values to
switch generated assets to Backblaze B2 while keeping local files for hash
verification.

```env
B2_KEY_ID=
B2_APPLICATION_KEY=
B2_BUCKET_NAME=
B2_ENDPOINT_URL=
B2_REGION=
B2_PREFIX=slate
```

Behavior:

- Missing B2 credentials: `Storage mode: Local mock storage`
- Present B2 credentials: `Storage mode: Backblaze B2`
- Each asset row stores `storage_key`, `b2_key`, content type, provider, model,
  and SHA-256 hash
- Manifests reference B2 keys when B2 mode is active
- Verification reads local files first, then downloads from B2 if needed

## Genblaze Plan

Use mock mode for the hackathon demo. Genblaze mode posts the Slate brief to a
configured Genblaze production-pack endpoint:

```env
GENERATION_MODE=genblaze
GENBLAZE_API_KEY=
GENBLAZE_API_URL=
```

If `GENERATION_MODE=genblaze` and setup values are missing, the generation
endpoint returns a clear setup error. App startup still succeeds.

Local development includes a Genblaze-compatible adapter:

```env
GENBLAZE_API_URL=http://localhost:8000/api/dev/genblaze
```

This is a local contract stub for testing the Genblaze runner. Replace it with
the real Genblaze URL when the provider gives you one.

The Genblaze response must be JSON with an `assets` array. Each asset needs:

```txt
filename
kind
content_type
content_base64
```

Keep the current pipeline contract stable:

- Same step names
- Same asset filenames
- Same `assets` table fields
- Same manifest fields
- Same SSE event shape

## Product Workflows

Generation is queued in the API and then processed in a background task. Pipeline
events are persisted in SQLite and appended to `events.ndjson`, so refreshes keep
showing prior progress.

Account settings live at:

```txt
http://localhost:3000/account
```

Usage limits are controlled with:

```env
FREE_GENERATION_LIMIT=20
```

Project pages include:

- Retry generation for failed versions
- Review-link creation for unpublished review packs
- Archive project
- Delete project
- Account-level generation usage

## Demo Flow

Use `http://localhost:3000/projects/new`.

1. Select `Seed demo project` to create Rain at Terminal 9.
2. Open the created project.
3. Select `Generate version` for Version 1.
4. Open the Version 1 production pack.
5. Select `Verify Manifest` in the Provenance tab.
6. Return to the project page.
7. Add a Version 2 director note, for example:

```txt
Make it colder, more noir, less colorful, and increase tension before Mara runs.
```

8. Select `Create revision`.
9. Open `/projects/{id}/compare` and compare Version 1 with Version 2.
10. Approve the selected version.
11. Publish the project.
12. Open `/public/packs/{slug}` and review the public pack.

## Architecture Page

The in-app architecture page lives at:

```txt
http://localhost:3000/architecture
```

It mirrors `architecture.md` and covers product flow, runtime architecture,
screens, database tables, mock outputs, storage, provenance, and the Genblaze
handoff plan.

## Checks

Frontend build:

```sh
npm run build
```

Backend tests:

```sh
npm run test:backend
```

Frontend UI smoke test (requires the dev servers to be running via `npm run dev`;
drives headless Chrome through every route class with a fresh signup and a
generated version, asserting status codes, content markers, image rendering,
and zero console/page errors; cleans up its fixture project at the end):

```sh
npm run test:frontend
```

Both suites:

```sh
npm test
```

Full local check:

```sh
npm run check
```

Backend migrations:

```sh
npm run db:migrate
```

## Deployment Notes

Use Vercel for the Next.js frontend and Neon for the free Postgres database.
Deploy the FastAPI backend to a Python host such as Render, Fly.io, Railway, or
another container host.

The backend has a Dockerfile:

```sh
docker build -f backend/Dockerfile -t slate-api .
docker run --env-file .env -p 8000:8000 slate-api
```

Production environment values:

```env
APP_ENV=production
APP_SECRET=<long random value>
FRONTEND_ORIGIN=https://your-vercel-app.vercel.app
NEXT_PUBLIC_API_URL=https://your-api-host.example
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST/DB?sslmode=require
AUTO_CREATE_TABLES=false
GENERATION_MODE=mock
```

Before pointing traffic at the backend, run:

```sh
npm run db:migrate
```

## Limitations

- No live AI provider calls ship yet.
- Genblaze mode returns setup errors until provider calls are implemented.
- Animatic, audio, and images are placeholders in mock mode.
- SQLite is the local fallback. Neon Postgres is the intended free hosted
  database path.
- B2 tests use mocked S3-compatible clients and do not require real credentials.
- The frontend links local asset URLs, even when B2 keys exist, so local review
  and hash verification keep working during demos.
