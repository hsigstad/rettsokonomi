# Lecture transcript scripts

Helpers that turn a Panopto lecture recording into a slide-aligned, annotated
transcript PDF (the lecture's NotebookLM source) and the student-site reading
pages.

> **Source of truth is the `transcript` skill, not this folder.** The current
> pipeline is **Claude-native**: the driving Claude session hand-authors the
> clean, slide-aligned transcript in `../published/<lecture>.md` from the SRT +
> OCR table-of-contents, and the **site build** (`build/build_site.py`,
> `build/build_notebooklm.py`) does the slide alignment and renders the
> annotated PDF. See
> `teach/.claude/skills/transcript/SKILL.md` for the end-to-end steps.

## Current flow (short version)

1. Pull the SRT + Smart-OCR TOC from Panopto into `../raw_transcripts/`
   (`<COURSE>_<YYYY-MM-DD>_lec<NN>_no.srt` + `_ocr_toc.json`).
2. Hand-author `../published/<lecture>.md` — one `## Lysbilde N — <exact slide
   title>` block per slide (the build joins blocks to slides by exact title
   match; see the skill for the alignment/number rules).
3. Build the site and the NotebookLM PDFs. `build_notebooklm.py` calls
   `annotate_slides.py` to render each per-deck annotated PDF.

## Scripts

| Script | Purpose |
|--------|---------|
| `annotate_slides.py` | Renders a per-deck **annotated PDF** (slide image + narration) via `build_from_texts()`. Imported by `build/build_notebooklm.py`. Self-contained (pymupdf only). |

This is now the only script here. The legacy auto-pipeline
(`process_all.py` + `lecture_config.json`, `clean_transcript.py`,
`align_transcript.py`, `split_transcript.py`, `extract_slides.py`,
`parse_transcript.py`, `align_ocr.py`) was removed — it was superseded by the
Claude-native hand-authoring flow above. (Retrievable
from git history if ever needed.)

## Output format (annotated transcript)

```markdown
# Lecture Transcript: <deck>

## About This Document

This is a transcript of lectures from this course...

**Slide deck:** <deck>.pdf
**Lecture date(s):** ...

---

## Lysbilde 1 — <slide title>

<what was said under this slide>

## Lysbilde 2 — <slide title>

...
```
