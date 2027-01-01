# Writing one Rettsøkonomi book chapter — instructions for a per-chapter session

Point a fresh session at this file **plus the chapter to write** ("draft
`book/chapters/16_forretninger_uten_kontrakter.org`"). It has no prior context, so this
is self-contained. Work in `/workspace/courses/rettsokonomi`.

## Chapter registry — CLAIM before you start (avoid collisions)

**Claim order:** draft **foundations before the application chapters that build on them**
(an application chapter references finished foundation prose). Suggested sequence:
finish the Grunnlag chapters first — Marked → Asymmetrisk info → Omdømme → Nash
(Spillteori, NKA and Rettslige insentiver are already done) — then the application parts;
within a part, the "why/what" chapter before those that lean on it.

**How to claim:** set your chapter's Status to `in progress` and add your Owner in the
table below, and **commit that change, before editing the chapter file.** Never edit a
chapter another session owns. When done, set Status to `done`.

| Chapter (file) | Status | Owner |
|---|---|---|
| foundations/01 Velferd/NKA | done (authored) | — |
| foundations/02 Tilbud, etterspørsel og elastisitet | done | Opus session "Marked" |
| foundations/03 Rettslige insentiver | done (authored) | — |
| foundations/04 Spillteori | done (pilot) | — |
| foundations/05 Asymmetrisk informasjon | done | Opus session "Asymmetrisk info" |
| foundations/06 Omdømme og gjentatte interaksjoner | done | Opus session "Omdømme" |
| foundations/07 Nash-forhandlinger | done | Opus session "Nash" |
| chapters/00a Om kurset og eksamen | claimed | another session (front matter) |
| chapters/00b Om boka | claimed | another session (front matter) |
| chapters/00c KI til eksamensforberedelse | done | another session (NotebookLM soon) |
| chapters/11 Når bør noe være straffbart? | done | Opus session "Straffbart" |
| chapters/12 Optimal avskrekking | done | Opus session "Straffbart" |
| chapters/13 Strategisk håndheving | done | Opus session "Nash" |
| chapters/14 Hvorfor kontrakter | done | Opus session "Hvorfor kontrakter" |
| chapters/15 Effektive kontrakter | done | Opus session "Effektive kontrakter" |
| chapters/16 Forretninger uten kontrakter | done | Opus session "Omdømme" |
| chapters/17 Forlik og søksmål | done | Opus session "Forlik og søksmål" |
| chapters/18 Sivilprosess og insentiver | done | Opus session "Sivilprosess" |
| chapters/19 Advokatmarkedet | done | Opus session "Sivilprosess" |
| chapters/20 Oppsummering | done | Opus session "Sivilprosess" |

## Your task
Turn ONE chapter's Pass-A brief into finished, skeleton-compliant **Norwegian** prose —
faithful to how Henrik teaches it and to the English course book style — then build, QC, and
commit it for Henrik's review. Draft **only your chapter's file** (+ its figure assets).

## 0. Read these first (in order)
1. **Your chapter file** — the top `#` **BRIEF** block is your spec: scope, sources
   (transcript + slides with timestamps and exact numbers), examples, cross-links, exam
   angle, and open questions. This is what to write.
2. **`docs/authoring_spec.md`** — the pipeline, the two fidelity rules, the **house-style
   rules**, the **"Resolved drafting decisions"** (these OVERRIDE the brief), the figure
   house-style, and the pilot lessons.
3. **`ai/notebooklm/foundations_toolkit.md`** — the binding toolkit: only these frameworks
   are allowed; **moral hazard and eksternaliteter must not be load-bearing**.
4. **`book/foundations/notation.org`** — canonical notation (G, P, T, W; the decision rule).
5. **Exemplars to imitate** — `book/foundations/07_spillteori.org` (foundation with an
   inline-SVG game tree + normalform tables), `book/chapters/11_straffbart.org` and
   `12_avskrekking.org` (application chapters), `book/foundations/04_velferd_nka.org` and
   `03_rettslige_insentiver.org` (voice/structure).
6. **Your sources** — the transcript(s) and slide deck(s) named in the brief:
   `ai/notebooklm/transcripts/2025-*_lecNN.md` and `lectures/…`. **Read the
   transcript to confirm** — the chapter→lecture map has been wrong before.

## 1. Fidelity rules (non-negotiable)
- **Follow Henrik's argument order; reuse his numbers and examples verbatim** from the
  brief/transcript. Content stays faithful; only the *form* is reshaped into the skeleton.
- **Never invent.** Anything not in a slide or transcript → leave a `# beyond source —
  bekreft` comment and move on; do not make up numbers, cases, or claims.
- **Foundations use DIFFERENT examples than the application chapters** (house rule 4) —
  never reuse an application case (e.g. Marked ≠ drug market/AML; Nash ≠ the forlik).
- If a brief open question isn't settled in the spec's "Resolved decisions", leave a `#`
  note and flag it for Henrik — don't guess.

## 2. Style (the English course)
- Norwegian; intuition-first; **no formal math beyond G, P, T** (small illustrative numbers
  are good). Cases are exemplars, not the syllabus.
- Structure (see exemplars): **Oversikt** box (foundation: *Introduserer* / *Brukes i*;
  application: *Grunnlag som brukes* / *Læringsmål*) → optional *Typer spørsmål* questionblock
  → content sections (`***`) → **Gjennomgåtte eksempler** → **Hovedpoeng** → **Eksamensoppgaver**.
- Boxes: `examplebox`, `workedexample`, `assumptionbox`, `intuitionbox`, takeaway section.
  **Exam-relevant content is never in an awareness ("Til orientering") box** — use body text.
- **"Brukes i" / "Grunnlag som brukes": link text = the target chapter's heading verbatim**,
  no appended annotation (`[[#handheving][Strategisk håndheving]]`).
- No author/meta notes in rendered text ("(kort)", "(TODO)") — those go in `#` comments.
- **Reference foundations; don't re-derive them.**

## 3. Figures (house style — match `04_spillteori.org`)
- **Game trees = inline SVG** in a `#+begin_export html … #+end_export` block: white-background
  branch labels (never on the strokes), node names centred above/below the node, payoff pairs
  at the leaves with the convention in the caption, solution path highlighted (green), full
  width (`viewBox` ~760×340, `width:100%`), ~16–17px font, ~2.4/3.4px strokes; check no label
  is clipped. The lecture SVGs in `lectures/04-contract/` and `lectures/…` are references.
- **Normalform = org table** with read-instructions (rows/cols = strategies; cell = (utfall
  rad, utfall kolonne)) and the Nash-likevekt marked.

## 4. Exam questions
- Pull from `exams/` and the eksamensøvinger — **past/practice exam questions belong in the
  book; assignment (arbeidskrav) questions do not.** Use the `examquestion` format from
  ch. 11 (`#+TITLE`, `#+PROPERTY: chapter/source/points/release`, `goodanswer`,
  `examplesolution`). Keep provisional release dates as-is unless told otherwise.
- **Live eksamensøving cases → gated examquestion, NOT a body worked example** (Henrik,
  2026-08-16). A case that Henrik works live in lecture *and* sets as an eksamensøving
  (e.g. `assignments/3megler` = Øving 3, `assignments/4shipping` = Øving 4) must appear in
  the book as an `examquestion` whose `goodanswer`/`examplesolution` is **date-gated**
  (`--gate` omits it until `release`; set `release` to just after the covering lecture/øving).
  Do **not** put its fully-worked numeric answer in the chapter body — body prose can't be
  gated, so a worked example there hands students the øving answer. Taught cases that are
  **not** øvinger (e.g. the seilbåt transport clause) may stay as body worked examples.
- **Place an øving-derived question in the chapter it fits best**, not necessarily the one
  you are drafting (e.g. meglerhonorar connects tightest to lawyer incentives → it lives in
  Advokatmarkedet, not Effektive kontrakter). Flag the move rather than editing another
  chapter's file.

## 5. Build, QC, commit
- Draft the prose in your `.org`, replacing the `[Plassholder …]`/`[TOKEN]` placeholders and
  keeping the Oversikt box. **Trim/delete the `#` BRIEF block** as its content becomes prose.
- Build: `cd build && bash export_to_html.sh` → open `book/book-html.html`.
- **QC before committing:** box `#+begin_`/`#+end_` tags balanced; every `[[#slug]]` resolves
  to a real `:CUSTOM_ID:`; notation consistent (G,P,T); no `[Plassholder]`/`[TOKEN]` left in
  your sections; build clean. Run the source-fidelity check: every number/example/claim
  traces to a slide or transcript.
- **Commit directly on `main`** (this repo uses no feature branches), message trailer:
  `Co-Authored-By: …` per the session's git convention. Push.

## 6. Coordination (multiple sessions in parallel)
- **Edit only your chapter's file** and its own figure assets. Do **not** touch other
  chapters, or shared files — `book/book.org`, `book/book-html.org`, `book/style.css`,
  `book/foundations/notation.org`, `docs/authoring_spec.md`, or a foundation another chapter
  depends on — without flagging it to Henrik first (concurrent edits clobber each other on a
  shared filesystem).
- If your chapter needs a change to a shared file (e.g. a new `bookBoxLabels` entry, or a
  foundation's "Brukes i" link), note it for Henrik rather than editing it live.
