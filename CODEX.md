# Codex Project Structure

This file explains how Codex should work inside the Slate repository.

Keep the project demo-safe first. Build the real workflow before adding live providers.

## Root Files

```txt
Your project
├── CODEX.md
├── CODEX.local.md
├── AGENTS.md
├── architecture.md
├── README.md
├── .env.example
├── frontend/
├── backend/
├── storage/
├── rules/
│   ├── code-style.md
│   ├── api-conventions.md
│   ├── testing-standard.md
│   └── pr.md
├── commands/
│   ├── review.md
│   ├── deploy.md
│   └── scaffold.md
├── skills/
│   ├── code-review/
│   │   └── SKILL.md
│   ├── testing-patterns/
│   │   └── SKILL.md
│   └── pr-description/
│       └── SKILL.md
├── agents/
│   ├── security-reviewer.md
│   ├── test-writer.md
│   └── research.md
├── hooks/
│   ├── validate-code.sh
│   ├── post-edit-format.sh
│   └── block-sensitive-writes.sh
├── memory/
│   ├── project-context.md
│   ├── decisions.md
│   └── progress.md
├── workflows/
│   ├── feature-build.md
│   ├── bug-fix.md
│   └── code-review.md
└── .gitignore
```

## File Roles

### `CODEX.md`

Project instructions for Codex.

Use it for:

- Project overview
- Current task rules
- Coding standards
- Architecture notes
- Safety boundaries
- Demo priorities

Keep it short. Every line should help Codex make better edits.

### `CODEX.local.md`

Personal local overrides.

Use it for:

- Local paths
- Personal scripts
- Machine-specific setup
- Temporary experiments

Do not commit this file.

### `AGENTS.md`

Shared agent instructions.

Use it for:

- Communication style
- Review expectations
- Repo-specific behavior
- Team rules for AI agents

Codex reads `AGENTS.md` as the main repo instruction file.

### `architecture.md`

Judge-facing system design.

Use it for:

- Product flow
- Runtime architecture
- Pipeline steps
- B2 storage layout
- Genblaze plan
- Provenance model
- Demo path

This file should help reviewers understand why Slate is a workflow product, not a generic generation toy.

### `.env.example`

Environment reference.

It should include:

- Frontend URL
- API URL
- SQLite URL
- B2 settings
- Generation mode
- Optional provider keys

The app must run when only mock mode and SQLite exist.

### `frontend/`

Next.js app.

Owns:

- Project creation
- Pipeline progress UI
- Production pack review
- Version comparison
- Public pack pages
- Architecture page

Visual system: `frontend/DESIGN.md` is the source of truth (patent drawing
sheet — ink on bond, hatch, chamfers, carmine for examination only). Any new
screen or component must follow it; `frontend/.impeccable/design.json` carries
the machine-readable sidecar.

### `backend/`

FastAPI service.

Owns:

- Project API
- Version API
- Pipeline runner
- SSE events
- SQLite persistence
- Asset indexing
- Manifest creation
- Hash verification
- B2 upload

### `storage/`

Storage adapters and local mock files.

Owns:

- Local storage writes
- B2 uploads
- Object key generation
- Public URL handling
- ZIP creation

Generated files should live under `.local-storage/` during local development.

### `rules/*.md`

Modular rules loaded when needed.

Suggested files:

- `code-style.md`
- `api-conventions.md`
- `testing-standard.md`
- `pr.md`

Use these files to keep `CODEX.md` short.

### `commands/*.md`

Reusable task prompts.

Suggested commands:

- `review.md`
- `deploy.md`
- `scaffold.md`

Each command should define inputs, steps, checks, and expected output.

### `skills/<name>/SKILL.md`

Task-specific Codex skills.

Use one folder per skill.

Suggested skills:

- Code review
- Testing patterns
- PR description
- B2 integration review
- Pipeline debugging

Each skill should define when to use it and what output it should produce.

### `agents/*.md`

Specialized subagent prompts.

Suggested agents:

- `security-reviewer.md`
- `test-writer.md`
- `research.md`

Use these for isolated work where separate context helps.

### `hooks/*.sh`

Scripted enforcement.

Suggested hooks:

- `validate-code.sh`
- `post-edit-format.sh`
- `block-sensitive-writes.sh`

Hooks should enforce rules through scripts, not model judgment.

### `memory/*.md`

Persistent project knowledge.

Suggested files:

- `project-context.md`
- `decisions.md`
- `progress.md`

Use memory for durable decisions, project context, and handoff notes.

### `workflows/*.md`

Repeatable multi-step task plans.

Suggested workflows:

- `feature-build.md`
- `bug-fix.md`
- `code-review.md`

Each workflow should list steps, checks, and completion criteria.

## Slate Build Rules

1. Build mock mode first.
2. Keep Backblaze B2 optional for local development.
3. Keep provider keys optional.
4. Preserve the same event and manifest shape across mock and real generation.
5. Store every generated asset in the database.
6. Hash every generated file with SHA-256.
7. Show storage mode in the UI.
8. Show B2 object paths when B2 is active.
9. Treat Version 2 comparison as a core feature.
10. Avoid blocking the demo on live video generation.
11. Keep real-provider generation (`GENERATION_MODE=gmi`, GMI Cloud storyboard
    frames via the genblaze SDK) opt-in; mock stays the default demo path and a
    failed frame falls back to the mock placeholder with a provenance note.

## Priority Order

1. Project creation.
2. Mock pipeline runner.
3. Local file generation.
4. Pipeline events.
5. Asset dashboard.
6. Provenance manifest.
7. Hash verification.
8. Version creation.
9. Version comparison.
10. Approval and public pack page.
11. Backblaze B2 upload.
12. Genblaze orchestration.
13. Real providers.

## Demo Guardrails

Slate should always start with:

```env
GENERATION_MODE=mock
DATABASE_URL=sqlite:///./slate.db
```

Do not make startup depend on:

- OpenAI keys
- Google keys
- ElevenLabs keys
- Runway keys
- Luma keys
- Genblaze keys
- Backblaze keys

Mock mode must produce the same asset list, storage records, events, and manifest shape as real mode.

## Review Checklist

Before calling the project demo-ready, verify:

1. Project creation works.
2. Pipeline events stream to the UI.
3. Five storyboard frames exist.
4. Mood board files exist.
5. Shot list exists.
6. Animatic MP4 exists.
7. ZIP exists.
8. Manifest exists.
9. Hash verification passes.
10. Version 2 generation works.
11. Comparison screen works.
12. Approval works.
13. Public pack page works.
14. B2 upload works when credentials exist.
15. Local fallback works when credentials do not exist.

## Codex Operating Notes

- Read `architecture.md` before changing pipeline or storage code.
- Keep edits scoped to the current task.
- Prefer existing project patterns.
- Add tests when changing persistence, storage, manifests, or verification.
- Run the relevant checks before final handoff.
- Do not remove user changes.
- Do not commit secrets.
- Do not place provider keys in docs, tests, or fixtures.
