# Deck playbook (reveal.js teaching decks)

Self-contained process for building the course's slide decks. Decks are hand-authored
reveal.js HTML in `slides/reveal/`. Run everything from the course repo root.

## Setup — the shared toolkit
The poll/theme/widget files and `lib/reveal/` are **not committed**; they are pulled
from the public `teach-kit` repo:
```bash
bash slides/fetch-kit.sh          # populates slides/reveal/{lib,poll.js,theme.css,...}
```
Point `TEACH_KIT_REPO` at your own fork to use a customised toolkit. The CI build runs
this automatically before assembling the site.

## Genre 1 — LECTURE deck

1. **Settle the argument first.** Before any slide, write the lecture's spine in a
   `docs/` working file: the running case, the diagnostic you build from it, and the
   rule that follows. No sources, no slides until the thinking is on paper. This is the
   single biggest rule — a deck is only as good as the argument it carries.
2. **Gather sources.** Relatability images into `slides/reveal/assets/<deck>/` (hi-res),
   plus authoritative primary docs (statute/regulator/report) read as text. Keep every
   asset under `assets/<deck>/` so paths stay deck-local.
3. **Map theory to the book.** List which foundations/chapters each slide draws on, and
   build a term crib (English term ↔ local legal term) for consistent first-mentions.
4. **Build the deck.** Follow the conventions of an existing lecture deck (head includes,
   cover/title card, section structure). Author the HTML by hand — do not run any bulk
   generator that rewrites hand-authored slides.
5. **Iterate & verify** (see Verify below), then deploy via the normal push → CI path.

Lecture decks may use the live toolkit: polls (show A → vote → reveal B), plot widgets,
and the in-deck transcript toggle. Keep reveals for verdicts — never pre-announce them.

## Genre 2 — SOLUTION deck (problem-set / øving walkthrough)

A lighter, **static** genre. Students have already attempted the questions, so a solution
deck openly delivers verdicts (don't-telegraph does not apply).

- **Clone the latest sibling** `*_solution.html` — don't start from the lecture template.
  Match its head includes, deck-local `<style>` (the `table.cb` Benefits|Costs block),
  cover, and script footer verbatim.
- **Static — strip the interactive stack.** Footer is ONLY `lib/reveal/reveal.js` + the
  standard `Reveal.initialize({… width:1280, height:720, margin:0.07, transition:'none' …})`.
  No poll/widget/transcript/Supabase includes, no `.pollmount`/`.widgetmount`, no `room`.
- **Track the frozen solution handout** in substance, not verbatim: the handout is prose,
  the deck is cue-cards. Released handouts are frozen — mirror the argument, don't "improve" it.
- **Structure:** one `<section class="center">` per question (`<h1>Question N: …</h1>` +
  the stem in `<p class="big">`), then terse worked slides. Reuse a small label set across
  questions (Framework · Numerical illustration · Benefits · Costs · Conclusion). ~5–7
  slides/question — more slides, not denser ones.
- **`table.cb`** for any genuine two-sided comparison; put the net result/caveat in a small
  `<p class="src">` under it. **Flag transfers explicitly** (dilution, valuation changes,
  transfer-pricing) as transfers, *not* real costs — exclude them from the cost–benefit analysis.
- Common-mistakes slides are added *after* grading — leave a placeholder, don't block release.

## Shared voice (both genres)
Terse power-slides; English term first + local legal term in parentheses on first use; plain
titles; the course's canonical framework labels (track the solution handout's declared
frameworks); lead with the concrete case before the general rule.

## Verify (before deploy)
- `<section>` open/close balance; `<table class="cb">` cell balance.
- Every `assets/…` path resolves.
- No telegraphed verdicts (lecture) / no internal-notes words left in.
- Render a couple of slides headless to eyeball the cover + a table:
  `chromium --headless=new --screenshot … "file://$PWD/slides/reveal/<deck>.html#/N"`.
- Leave commit/push/deploy to the normal CI path.
