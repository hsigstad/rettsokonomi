---
name: slides
description: Build or review a teaching reveal.js deck for this course — either a LECTURE deck or a problem-set/øving SOLUTION deck (a terse static walkthrough). Use when the instructor says "build the slides for ch X", "make the <topic> deck", "build the PS/øving solution deck", or "review this deck". Self-contained; the full process is in the sibling deck-playbook.md. Resolves the course from the working directory.
---

# Teaching · reveal.js decks

Build or review a reveal.js teaching deck. Decks live in `slides/reveal/*.html`.
The shared toolkit (poll/theme/widgets + `lib/reveal/`) is fetched from the public
`teach-kit` repo by `bash slides/fetch-kit.sh` — run it first if `slides/reveal/lib/`
is absent. Full process + conventions: the sibling **`deck-playbook.md`**.

## Which genre? (two different decks)
- **LECTURE deck** → the full pipeline in the playbook (settle the argument first,
  gather sources, then build; polls + reveals are live).
- **SOLUTION deck** (`ps<N>_solution.html` / `oving<N>_solution.html`) → a *static*
  walkthrough (no polls/toolkit). Clone the latest sibling solution deck; see the
  playbook §"Solution decks".

## Deck voice & pedagogy — the non-negotiables
- **Power-slides:** terse, high-signal — a slide is notes for the room, not a script
  (less than half of what you say aloud).
- **Never telegraph the conclusion** — verdicts land as *reveals*, at the moment
  they're earned, never pre-announced. Contrast polls: show A → vote → then reveal B.
- **English term first, local legal term in parentheses, once** on first mention
  (e.g. pre-emption right (*fortrinnsrett*)).
- **Argument architecture:** lead with the concrete running case → build the
  diagnostic → the general rule comes *after* the example, not before.
- **General principles:** calibrate to the median student (beware the curse of
  knowledge); large fonts; one consistent, colour-blind-safe colour scheme;
  ~2 min/slide (cut rather than rush); mark precise vs hedged claims.

## Review mode
Check a deck against the voice rules above + the playbook: telegraphed verdicts,
over-full slides, rule-before-example, un-flagged hedged claims, font/colour, pacing.
For a **solution** deck, also confirm it loaded no interactive toolkit, tracks the
frozen solution handout, flags transfers as non-costs, and uses the course's
canonical framework labels. Return a short prioritised list.
