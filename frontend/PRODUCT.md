# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Primary audience for design decisions: real film pre-production teams — directors,
producers, and their crews — who would judge Slate as a working tool, not a demo toy.
Secondary: hackathon judges walking the seeded demo flow (Rain at Terminal 9).

## Product Purpose

Slate turns a script scene into a versioned production pack: storyboard frames, mood
board, character reference, shot list, captions, temp audio, an animatic, a
provenance manifest with SHA-256 verification, version comparison, and a published
review page. Success means a team can generate, compare, approve, and publish a pack
end to end, and trust the archive matches what was approved.

## Positioning

A pre-production vault, not a generator toy: every asset carries provenance
(provider, model, parameters, parent lineage, hash), every pack is versioned and
verifiable against its manifest, and director notes drive revisions that can be
compared side by side before approval. Neighboring AI video tools cannot truthfully
claim the same audit trail.

## Operating Context

Runs mock-first: the full pipeline works without provider keys, writing
deterministic local assets under `.local-storage/`; Backblaze B2 is the durable
archive when credentials exist. Demo flow: seed project → generate version → verify
manifest → revision note → compare → approve → publish. FastAPI backend, Next.js
frontend, SQLite locally, SSE for live pipeline progress.

## Capabilities and Constraints

- Routes: `/`, `/projects`, `/projects/new`, `/projects/[id]`,
  `/projects/[id]/versions/[versionId]`, `/projects/[id]/compare`,
  `/public/packs/[slug]`, `/review/[token]`, `/architecture`, `/account`,
  `/signin`, `/signup`.
- Auth: cookie sessions, CSRF headers, rate-limited writes — all backend-driven.
- Constraint: functionality and flows must keep working exactly; the redesign is a
  visual replacement, not a behavior change.
- User granted free rein on visuals, copy polish, and layout beyond that.

## Brand Commitments

Keep the name "Slate" and the wordmark concept; the mark may be restyled.

## Evidence on Hand

Seeded demo project "Rain at Terminal 9" (rain-soaked noir scene), mock-generated
packs (storyboard frames, mood boards, animatic MP4), `architecture.md`, and the
in-app `/architecture` page. No testimonials, customers, or benchmarks exist — do
not fabricate any.

## Product Principles

- Trust is the feature: provenance, hashes, and verification must be visible, not
  buried.
- Versions are first-class: revision and comparison are the core creative loop.
- The workspace should read like a professional pre-production tool a crew would
  recognize, not a generic AI dashboard.
- Mock mode is a feature, not a caveat: the pipeline runs end to end anywhere.
