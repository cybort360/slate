---
name: Slate
description: A pre-production vault drawn as a witnessed utility-patent sheet — every asset a numbered figure, every version a dated sheet, every approval a seal.
colors:
  ink: "#0f172a"
  ink-2: "#334155"
  carmine: "#b01f2e"
  carmine-deep: "#8a1624"
  bond: "#ffffff"
  paper: "#fbfaf5"
  rule: "#7a8694"
  muted: "#55677c"
  rule-line: "#c8cfd8"
  dim: "#e5e7eb"
typography:
  display:
    fontFamily: "Cinzel, Georgia, serif"
    fontSize: "clamp(34px, 5vw, 64px)"
    fontWeight: 700
    lineHeight: 1.05
    letterSpacing: "0.08em"
  figure-label:
    fontFamily: "Cinzel, Georgia, serif"
    fontSize: "15px"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "0.14em"
  title:
    fontFamily: "Cinzel, Georgia, serif"
    fontSize: "20px"
    fontWeight: 600
    lineHeight: 1.25
    letterSpacing: "0.08em"
  body:
    fontFamily: "Spectral, Georgia, serif"
    fontSize: "15px"
    fontWeight: 400
    lineHeight: 1.6
    letterSpacing: "normal"
  data:
    fontFamily: "JetBrains Mono, monospace"
    fontSize: "12px"
    fontWeight: 400
    lineHeight: 1.5
    letterSpacing: "normal"
  label:
    fontFamily: "Spectral, Georgia, serif"
    fontSize: "11px"
    fontWeight: 600
    lineHeight: 1.3
    letterSpacing: "0.14em"
rounded:
  none: "0px"
spacing:
  sm: "8px"
  md: "16px"
  lg: "32px"
components:
  button-primary:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.bond}"
    rounded: "{rounded.none}"
    padding: "12px 26px"
  button-primary-hover:
    backgroundColor: "{colors.carmine}"
    textColor: "{colors.bond}"
    rounded: "{rounded.none}"
    padding: "12px 26px"
  button-secondary:
    backgroundColor: "{colors.bond}"
    textColor: "{colors.ink}"
    rounded: "{rounded.none}"
    padding: "12px 26px"
  stamp-stable:
    backgroundColor: "{colors.bond}"
    textColor: "{colors.ink}"
    rounded: "{rounded.none}"
    padding: "4px 10px"
  stamp-examination:
    backgroundColor: "{colors.bond}"
    textColor: "{colors.carmine}"
    rounded: "{rounded.none}"
    padding: "4px 10px"
---

# Design System: Slate

## Overview

**Creative North Star: "The Granted Drawing Sheet"**

Slate's interface is a utility patent drawing sheet: india-ink line on white bond
inside a single ruled border. The product's truth — versioned, hash-verified
production packs with provenance — is this world's native act. Every asset is a
numbered figure (FIG. 1, FIG. 2…), reference numerals tie parts to their manifest
entries by leader lines, hatching stands in for material, verification is a dated
seal, and carmine annotation ink is reserved for what is under examination.

The system is anti-dark-mode, anti-neon, anti-glow. Depth comes from line weight
and hatch density, never shadow or blur. Density is high and deliberate — a sheet
is meant to be read closely — but hierarchy is ruthless: sheet head, figure,
specification.

**Key Characteristics:**
- White bond ground, india-ink hairlines, one carmine annotation ink
- Chamfered (clipped-corner) enclosures, never rounded rectangles
- 45° section hatch as the only fill language besides solid ink
- Spaced engraved caps for titles; FIG. numerals head every major section
- Stamps and seals carry state: DRAFT, EXAMINATION, VERIFIED, APPROVED, PUBLISHED

## Colors

### Primary
- **India Ink** (`--ink` #0F172A): all line work, body text, solid fills on active controls. The voice of the record.
- **Ink Secondary** (`--ink-2` #334155): subordinate body text, figure captions.
- **Carmine Annotation** (`--carmine` #B01F2E; hover/active `--carmine-deep` #8A1624): reserved for what is under examination — active/selected states, failure stamps, the part under discussion, focus rings. Never decoration.

### Neutral
- **White Bond** (`--bond` #FFFFFF): the sheet itself; page and panel ground.
- **Paper Tint** (`--paper` #FBFAF5): barely-warm inset ground for wells and code blocks.
- **Drafting Rule Gray** (`--rule` #7A8694): hairline rules and subdued label ink.
- **Muted Slate** (`--muted` #55677C): placeholder text and tertiary labels — darker than rule gray so placeholders stay legible.
- **Rule Line** (`--rule-line` #C8CFD8): interior hairlines between rows and cells.
- **Dim Grid** (`--dim` #E5E7EB): the palest ruled lines, disabled states, inset wells.

### Fills
- **Section Hatch** (`--hatch-ink`): 45° repeating ink lines, 1px at 6px pitch, 82% alpha — material fill for active/verified surfaces.
- **Faint Hatch** (`--hatch-faint`): same pitch at 26% alpha — hover states, subtle emphasis.

### Named Rules
**The Two Inks Rule.** Only two saturated marks exist: ink and carmine. Status
green/purple/blue from the old UI are gone — pass/fail and progress read through
stamp language and hatch, with carmine reserved for examination and failure.

## Typography

**Display Font:** Cinzel (with Georgia, serif fallback) — spaced engraved caps for sheet heads, figure labels, titles.
**Body Font:** Spectral (with Georgia, serif fallback) — the roman text of the specification; italics for annotation voice.
**Label/Mono Font:** JetBrains Mono — hashes, storage keys, dates, table numerals, reference data.

**Character:** an engraved roman record, not a handwritten notebook. Nothing
hand-lettered; the sheet is drafted, not doodled.

### Hierarchy
- **Display** (Cinzel 400–700, clamp(34px, 5vw, 64px), spaced caps +0.08em): invention titles, hero statements.
- **Figure Label** (Cinzel 700, "FIG. N" + title, carmine numeral allowed): heads every major section.
- **Title** (Cinzel 600, 18–24px, spaced caps): panel and card titles.
- **Body** (Spectral 400, 15–16px, 1.6): specification text, max ~68ch.
- **Data** (JetBrains Mono 400, 12–13px): hashes, keys, IDs, dates, sheet numbers.
- **Label** (Spectral 600, 11px, +0.14em, uppercase): field labels, dt elements, spec rows.

### Named Rules
**The Spaced Caps Rule.** Any text set in Cinzel is uppercase with letter-spacing ≥ 0.08em. Mixed-case Cinzel is off-world.

## Layout

Each route renders as one drawing sheet: a single ruled ink border frames the page,
with a sheet head (SHEET number · TITLE · DATE) at top. Inside, hairline rules
divide regions; sections are figures. Content sits on a strict grid; nothing
floats. On small screens, figures stack in reading order and leader-line
illustrations simplify.

## Elevation & Depth

No shadows, no blur, no glass. Depth is line weight: 1.5px outer ruled border,
1px inner hairlines, 0.5px draft rules. Emphasis is hatch density or solid ink.

**The Flat Sheet Rule.** A drop shadow anywhere is a defect. Layers are conveyed by enclosure and rule weight only.

## Shapes

Chamfered corners (8–10px clips on two or four corners) for buttons, cards,
stamps, and chips — the octagonal enclosure of the patent label. Zero border-radius
anywhere. Seals are the only circles. Hatching is 45° repeating ink lines at ~6px
pitch; stipple for the palest fills.

The chamfer is tokenized as `--chamfer` (10px) and `--chamfer-sm` (6px) clip-path
polygons; borders on chamfered parts are drawn with a clipped background layer
since `clip-path` cuts ordinary borders.

## Components

Every component below is shipped in `frontend/app/globals.css` and used on live
routes. Class names are the contract.

- **Sheet frame** (`.sheetFrame`): the whole route wrapped in a double ruled
  border — 1.5px ink border plus a 1px outline offset 3px — the sheet's outer
  ruled edge.
- **Sheet head** (`.appNav`, `.brandMark`, `.navSheetMeta`): top band carrying
  the brand mark, section links, and a mono datum line (`SHEET U·01 — <ISO date>`)
  at right. Links compress but never disappear on small screens.
- **Figure label** (`.panelLabel`, `.sectionHeader`): `FIG. N` in Cinzel spaced
  caps heads every panel and major section; the numeral may take carmine.
- **Chamfered buttons** (`.primaryButton`, `.secondaryButton`, `.linkButton`):
  primary is solid ink with bond text, hover drops to carmine; secondary is an
  ink hairline enclosure with faint-hatch hover. Both use `--chamfer-sm`.
- **Stamps** (`.statusChip`, `.projectBadge`): state as patent-office stamps —
  outline ink for stable states (DRAFT), carmine outline for examination/failure
  (GENERATING, FAILED), hatch-filled for granted states (VERIFIED, APPROVED,
  PUBLISHED). Spaced mono caps, never pill-rounded.
- **Verification seal** (`.verifyPanel[data-passed]`): the only circle in the
  system — a double-ringed VERIFIED / FAILED seal stamped at the corner of the
  verification summary, rotated a few degrees like wet ink. The summary reserves
  right padding so text never runs under the seal.
- **Spec-sheet terminal** (`.terminalPanel`, `.terminalBar`): the manifest and
  CLI readout drawn as a ruled specification block — mono text on bond, hatch
  header bar, no dark "terminal" inversion.
- **Pack tabs** (`.packTabs`): version sections as tabbed figure plates; the
  active tab is solid ink, inactive are hairline enclosures.
- **Asset table** (`.assetTable`, `.hashPill`, `.storagePill`): the manifest as a
  ruled ledger — mono hashes and storage keys in hairline pills, ink-2 for hash
  text so long digests don't shout.
- **Segmented control** (`.segmentedControl`): mutually exclusive options as
  adjacent chamfered segments; the selected segment fills solid ink.
- **Form sheet** (`.formSection`, `.field`, `.authPanel`): fields as labeled
  ruled cells — Spectral spaced-cap labels, hairline enclosures, carmine focus
  ring, `--muted` placeholders.
- **Exploded figures** (landing `ExplodedPackFigure`, `ConsoleFigure`,
  `StorageFigure`): inline SVG schematics in the drawing language — hairline
  strokes, dashed leader lines ending in open circles, reference numerals, each
  with its own hatch `<defs>` (`#hatch-console`, `#hatch-storage`).
- **Empty / failed states** (`.emptyState`, `.failedState`): empty is a faint
  ruled plate with a FIG. label; failed is the same plate stamped in carmine.

## Do's and Don'ts

### Do:
- **Do** head every major section with a FIG. numeral and spaced-cap title.
- **Do** render state as stamps (outline for stable, carmine for examination/failure, filled seal for verified/approved).
- **Do** tie callouts to their subject with leader lines ending in a small open circle.
- **Do** date and number sheets (SHEET U·01, VERSION 2, ISO dates) — the record is the aesthetic.

### Don't:
- **Don't** use rounded corners, gradients, glows, glass, or shadows — the sheet is flat ink on bond.
- **Don't** use carmine decoratively; it means "under examination" or "failed".
- **Don't** center body text; the specification is left-aligned and ruled.
- **Don't** invent imagery outside the line-engraving language: hatching, stipple, leader lines, schematic figures.
