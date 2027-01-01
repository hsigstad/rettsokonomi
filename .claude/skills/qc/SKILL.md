---
name: qc
description: Quality-control a teaching textbook chapter in either course — a deterministic linter plus Claude-agent content aspects (structure, foundations/toolkit compliance, scope, house-style language, learning objectives, exam alignment). Claude-native. Use when Henrik says "QC chapter 17", "check the chapters before release", or after a substantive chapter edit. Resolves the course from the working directory.
---

# Teaching · chapter quality control (both courses)

Claude-native: **Claude QCs in-context.** Claude is a
**consistency checker, not an author** — surface findings by severity; do not
rewrite prose or import theory.

## 0. Resolve the course
Run from the course repo; detect it from the working directory:
- `courses/economic-analysis-of-law` → the **English (graduate)** course
- `courses/rettsokonomi` → the **Norwegian (bachelor)** course

Load that course's sources from the table; the two-layer workflow is identical.

| | English (graduate) | Norwegian (bachelor) |
|---|---|---|
| Chapters | `book/chapters/NN_*.org` (2-digit glob) | `book/chapters/NN_*.org` + `book/foundations/NN_*.org` |
| Deterministic lint | `python build/lint_book.py <file>` | `python ai/qc/lint.py --chapters NN` (`--all`, `--json`) |
| Content rubrics | `ai/qc/rubrics/chapter/*.md` (foundations_usage, learning_objectives, exam_alignment, scope_focus, terminology, language, activation, redundancy) | `ai/qc/rubrics/{toolkit,scope,language,fidelity}.md` (fidelity OPTIONAL — needs the chapter's transcript + slides) |
| Mandatory structure | `workflow/chapter_structure.org` | Oversikt box; *Gjennomgåtte eksempler* / *Hovedpoeng* / *Eksamensoppgaver* for application chapters |
| Binding toolkit | `book/foundations/foundations_toolkit.org` + `canonical_framework_labels.org` + `assumptions.org` | `ai/notebooklm/foundations_toolkit.md` |
| Scope facts | MST toolkit; "Coasean benchmark" (not "Coase theorem") | **moral hazard & eksternaliteter OUT; Coase-teoremet / normative Coase IN**; no math beyond G/P/T + expected value |
| House spec | `workflow/chapter_structure.org`, `workflow/course_boundaries.org`, `workflow/release_checklist.org` | `docs/authoring_spec.md`, `docs/chapter_writing_instructions.md` |
| Language | English | Norwegian (bokmål) |

## 1. Deterministic linter — always run first
Run the course's linter on each target. These are fast, exact gates (box-tag balance,
mandatory skeleton, link resolution `[[#slug]]` → real `:CUSTOM_ID:`, banned terms,
notation, no meta-notes/placeholders in prose). Non-zero exit on any ERROR; relay
errors/warnings as-is — info-level link-text mismatches are usually intentional inline
references (verify, don't auto-"fix").

## 2. Content aspects — one Claude agent per rubric
Spawn the rubrics in parallel with the Agent tool; each agent reads its rubric + the
chapter + the course's binding toolkit, and returns findings (severity, line, quote,
issue, why). Keep the scope facts straight per the table — the courses differ (e.g.
Coase is out-of-frame terminology for MST but in-scope for ELE). Then aggregate into one
report by severity.

## 3. Report
Relay findings grouped by severity (blocker/major/minor/suggestion), each anchored to a
file + heading + the rubric it came from. Do **not** write a report file into the repo;
QC output is a chat summary. Never rewrite the chapter yourself.

## When to use
- Before releasing/publishing a chapter — part of the release-checklist gate. If any
  checklist item is unchecked, don't release.
- After a substantive chapter edit, to confirm toolkit compliance (no silent imports).
