# Rettsøkonomi reveal.js deck authoring

The standard for authoring and maintaining the reveal.js decks **at high quality**.
Conventions confirmed with Henrik 2026-08-23 after review of the first-wave decks.
**Tweak the finished reveal HTML directly** (the decks are hand-authored HTML; there
is no org/tex source to regenerate from).

## Principle
Faithful content + two quality bars every deck must clear: **large images** and **a
live poll at every real ask-the-room moment**.

## Shared toolkit & assets
The shared toolkit — `lib/`, `poll.js`, `theme.css`, `config.js`, `vote.html`,
`transcript.js` — is fetched from the public teach-kit repo via `slides/fetch-kit.sh`
and is git-ignored (not committed here). `polls.js` is Rettsøkonomi's own. Images are
vendored into `assets/` (convert `.pdf` figures → PNG with `pdftoppm -png -r 200`).

## Boilerplate
- Clone the head + closing `<script>` (Reveal.initialize + `.pollmount` loop +
  `Transcript.deck()`) from an existing deck (e.g. `hvitvasking.html`). Title slide:
  `<section class="title center">` with `.course` / `<h1>` / `.accentbar` / `.sub`.

## Content mapping
- Math → `.eq` spans (no math plugin). Currency/notation per house style (€, `\cdot`
  for numbers, juxtapose symbols).
- Legal quotes → `<blockquote>` + `<p class="src">Kilde</p>`.
- Tables → `<table>`. Section dividers → `<section class="center"><h2>…</h2></section>`.
- Reveal fragments **sparingly** — only to hide an answer (see house rule on slide
  reveals); otherwise split into separate slides.

## Images — UPSIZED
- Default: `style="max-height:520px;max-width:90%"`, centered. Figures should be the
  focus of their slide. Go smaller only when several images share one slide.
- **`max-*` does NOT upscale.** An image whose native size is smaller than the slide
  will render small (big margins) with only `max-width`/`max-height`. For a figure that
  should fill the slide, use **`style="width:90%;max-width:1150px"`** (mild upscale of
  low-res figures is acceptable).
- **One wide image per slide.** Do NOT stack two wide images in a column — they shrink
  each other and leave whitespace. Give each its own slide, filled per the rule above.

## Polls — POLL EVERY ASK-THE-ROOM MOMENT
Convert **every genuine question to the class** into a live poll, keeping its
Svar/Diskusjon slide as the flip. Choose type by content:
- Explicit options → `quiz` (+ `correct` → gives the "Vis fasit" reveal).
- Numeric answer → `numeric` (+ `correct`, `answerLabel`, sensible `min/max/step`;
  keep the answer off the mid-scale tick so the axis doesn't telegraph it).
- Open prompt with two clear sides → `choicetext` (pick side + type an argument;
  neutral colors `bar`/`accent3` unless one side is normatively "right").
- Open brainstorm, no sides → `text`.
- Leave **rhetorical/framing** questions as plain slides (no poll).

Poll defs live in `polls.js`, prefixed by deck/topic (`kontrakt_`, `ov4_`, …), no
`correct` on discussion polls. Mount with `<div class="pollmount" data-poll="…">`.
Keep poll question text lean/neutral (house rule): bare scenario, no telegraphing.

## Wiring (course.json)
- Lecture deck → session `slides: "decks/<name>.html"` (+ `slides_extra`).
- Øving → discussion deck `slides` (hints only, NO solution, no joint-solving closer) +
  solution deck `solution_slides` (full walkthrough, **truly gated** — file withheld
  until `solution_released`).
- Custom running order → session `deck_order`.

## QA per deck
`python3 build/build_site.py --assemble _site` → deck returns 200; `node -e` parse of
`polls.js`; images render; every `data-poll` mount resolves; Svar flips retained.

## Open content flags
A couple of items that carried over from last year's content and are worth a glance
when next editing the relevant deck:
- **`intro.html`** — the "Eksamensøvinger" slide wording ("fire–fem oppgavesett")
  vs. the current `assignments/` set; confirm the count/wording.
- **`strafferett.html` scaffold polls** (`pk_optimal_straff*` — Becker / optimal
  punishment / judgment-proof) don't correspond to any current source deck; they are a
  standalone toolkit demo — keep or repurpose for a future optimal-punishment slide.
