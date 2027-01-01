# CLAUDE.md — Rettsøkonomi

Norwegian law-and-economics course. Book content is **org-mode** (`book/`), not markdown.

## Instructor-only material is kept out of this repo
Exams, drafts, the question bank, raw deck-authoring source, and any student data live in a
separate private repository, not here. Enforced by `build/private_paths.txt` +
`build/check_public_safe.py` (CI + optional pre-commit, and a **pre-push hook** that blocks the
push itself — activate per clone with `git config core.hooksPath build/git-hooks`) — run it before
committing anything sensitive; a file calling itself "repo-only" is not protection, list it in
`private_paths.txt`. The same guard also refuses any tracked image not catalogued in a provenance
manifest (`slides/reveal/assets/{third-party,ai,own}-images.json`) and any SVG embedding a real raster.

## Role
Claude is a **consistency checker and refactoring assistant, not an autonomous author.**
Don't introduce new theory, expand scope, add doctrinal detail, or restyle prose on your own
— the instructor keeps editorial judgment. Surface findings; let Henrik decide.

## Read these first (the binding specs)
- **`docs/authoring_spec.md`** — how chapters are written: the two fidelity rules, house-style
  rules, and the **"Resolved drafting decisions"** (these override everything, incl. per-chapter
  briefs).
- **`docs/chapter_writing_instructions.md`** — mandatory chapter skeleton, box types, the
  chapter registry.
- **`ai/notebooklm/foundations_toolkit.md`** — the binding analytic toolkit: only these
  frameworks may be load-bearing. **Moral hazard & eksternaliteter are OUT.** No formal math
  beyond G/P/T + expected-value reasoning. (NB: unlike the English course, **Coase-teoremet / normative
  Coase ARE in scope** here.)
- **`book/foundations/notation.org`** — canonical notation (G, P, T, W; the decision rule).

House style: Norwegian; intuition-first; cases are exemplars, not the syllabus; reference
foundations, never re-derive them. Loanword terms: "case" (but keep *sak* = lawsuit),
"slides", "Gemini Notebook". Measured phrasing (prefer "kan", hedge categorical claims).

## Build
```bash
./build/export_to_html.sh --gate      # rebuild book/book-html.html (honors date-gated solutions)
```
Gotcha: `build/deploy_site.sh` does **not** rebuild the book HTML — run `export_to_html.sh --gate`
first or stale book ships. Publishing = commit + push to `main` → CI (pages.yml) rebuilds the
student site; a local gh-pages push gets overwritten by the next CI run.

## Slide images — public strip (don't be surprised by placeholders)
Public decks ship **captioned placeholders** (`<figure class="img-omitted">` + an injected
`<style id="img-omitted-style">`) in place of copyrighted third-party images (news screenshots,
press photos, logos, filings, infographics, book covers). The real pixels live in
**`ELE3786-private/slides-assets/`**, NOT here. Strip-list = non-free entries of
`slides/reveal/assets/third-party-images.json`; freely-licensed/AI (`ai-images.json`)/own graphics
stay as real pixels. Tool: `build/img_strip.py`. **To build teaching decks with real images:**
`python build/img_strip.py . restore` (lossless; copies pixels back from the private repo). Never
commit a restored tree (pixels are gitignored via `slides/reveal/assets/.gitignore`). Full
workflow: `docs/image_strip_workflow.md`.

## QC — `ai/qc/`
Authoritative doc: `ai/qc/README.md`. Two layers; run before the build gate and after any
substantive chapter edit:
1. **`python ai/qc/lint.py --chapters N`** (or `--all`, `--json`) — deterministic: box balance,
   mandatory skeleton, `[[#slug]]` resolution across `book/`, orientation-box link-text==heading
   (house rule 3), meta-notes/placeholders. Exit != 0 on ERROR.
2. **Content aspects** — `ai/qc/rubrics/{toolkit,scope,language,fidelity}.md` run as Claude
   agents (one per rubric), findings aggregated by severity. The **`/qc` skill** orchestrates
   both and resolves the course from the working directory — run it from `courses/rettsokonomi`
   so it loads the ELE rubrics + scope (moral hazard OUT, Coase IN), not MST's.

## Conventions
- **Commit directly on `main`** (no feature branches); git trailer per the session convention.
- **Multiple sessions edit in parallel** — edit only the chapter file you're working on; don't
  touch shared files (`book/book.org`, `book/book-html.org`, `book/style.css`, `notation.org`,
  `docs/authoring_spec.md`, or a foundation another chapter depends on) without flagging Henrik.
- Reports/scratch are not committed; summarise findings instead.
