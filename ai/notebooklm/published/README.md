# ai/notebooklm/published/

**Drop point for per-lecture NotebookLM sources.** Anything placed here (except this
README) is picked up by `build/build_notebooklm.py` on every site deploy: copied into
`_site/notebooklm/`, listed under "Forelesningstranskripsjoner & slides" on the index,
and included in `notebooklm_sources.zip`. No build changes are needed to add a file —
just drop it here and push.

Two kinds of file land here, per lecture:

1. **Cleaned transcript** (`.md`) — from the Panopto Autotekst caption, ~2 days after
   the lecture. See `teach/resources/transcript-pull-job.md`.
2. **Slide PDF** (`.pdf`) — export the lecture's reveal.js deck with:
   ```
   python teach/build/slides_to_pdf.py \
       --deck-dir courses/rettsokonomi/slides/reveal \
       --out courses/rettsokonomi/ai/notebooklm/published \
       <deck>.html
   ```
   One slide per page, text extractable for NotebookLM grounding.

Naming: use a lecture-ordered, descriptive stem so the order is obvious in NotebookLM,
e.g. `2026-08-17_lec01.md` (transcript) and `..._lec01_slides.pdf` (slides).

**Before publishing a deck PDF, make sure the deck is current for this delivery** —
`slides/reveal/deck-authoring.md` flags per-deck items that carried over from last year
(forelesningsplan, survey links, enrolment counts). Don't ship a stale deck to students.

The copyrighted physical textbook is never placed here.
