# Rettsøkonomi book — authoring spec ("how we write the chapters")

The single reference both drafting passes pull from, so nothing is re-derived per
chapter. Two fidelity rules govern everything.

## Rule 1 — Faithful to Henrik's teaching (slides + transcripts)

The book reshapes the *form* of the lectures into the mandatory chapter skeleton, but
the *content* stays faithful to how Henrik teaches:
- **Follow his argument order**, reuse **his examples and numbers verbatim**, and keep
  his intuition/framing (the transcripts carry his phrasing and analogies).
- **Sources per chapter:** the slide deck section(s) + the matching lecture transcript
  passage. Chapter → transcript map below.
- **Fidelity check (after drafting):** every worked example, number, and claim must
  trace to a slide or transcript. Anything not in the source is flagged
  **"beyond source — confirm with Henrik"**, never silently invented. This is where
  commented-out slide material and genuine gaps get surfaced, not guessed.

### Chapter → 2025 lecture transcript map (`ai/notebooklm/transcripts/`)
*(confirm per chapter when building its brief — the 2025 session order may differ slightly)*

| Chapter | Main transcript(s) | Main slide deck(s) |
|---|---|---|
| straffbart / avskrekking / marked (drug) | lec02 (08-26) | 02-criminal/1straff, 2nka |
| avskrekking (lower G) / handheving | lec03 (09-02) hvitvasking | 03-aml/1ml |
| handheving (inspection game) / marked (incidence) | lec04 (09-09) AML | 03-aml/2aml |
| **advokatmarkedet** (lawyer market, contingency, selling the case, law-firm IO) | **lec05 (09-16)** | 05-litigation/3lawyer |
| **spillteori (spilltrær+baklengs), hvorfor/effektive kontrakter, asymmetrisk info, nash, Coase** | **lec06 (09-23)** | 04-contract/1contract |
| forretninger-uten-kontrakter (India-intro, escrow, minstekostnad) | lec07 (09-30) | 04-contract/2india, 3relations |
| omdomme (relasjonskontrakter, geom.sum=500, 90%) | lec08 (10-07) | 04-contract/3relations, 4omdomme |
| omdomme (4 vilkår, FICO/AirBnB/Sveaas) + forretninger-uten-kontrakter (korrupsjon) | lec09 (10-14) | 04-contract/4omdomme, 5romania |
| forlik | lec10 (10-21) | 05-litigation/1process |
| **sivilprosess-insentiver (Røkke/minoritetsvern)** | **INGEN TRANSCRIPT** (gap lec10→lec11; 2rokke levert ~10-28/11-04, ingen SRT hentet) — **slides primære** | 05-litigation/2rokke |

**Fully verified by the brief-builders (2026-08-16)** by reading — the whole map above is
confirmed, EXCEPT the Røkke/minoritetsvern delivery, which has no available transcript
(ch. 18 grounded in `2rokke.org` slides; numbers confirmed there). Spillteori is *extracted*
from lec06 (spilltrær) + lec04 (blandede strategier); Omdømme = lec08 + lec09.

## Rule 2 — Faithful to the English course book style

The Draft pass follows the codified the English course conventions and matches a finished chapter:
- **Structure & boxes:** `courses/economic-analysis-of-law/workflow/chapter_structure.org`,
  `interaction_principles.org` (+ shared `teach/book/spec/`).
- **Worked examples / solutions:** `example_solution_template.org`,
  `what_good_answer_includes_template.org`, `exam_question_file_template.org`.
- **Question writing:** `feedback_question_writing.md`; scope guard `course_boundaries.org`.
- **In-language exemplars (copy these):** the already-authored ELE chapters
  `foundations/04_velferd_nka.org`, `foundations/06_rettslige_insentiver.org`,
  `chapters/11_straffbart.org`, `chapters/12_avskrekking.org`.
- **Binding toolkit** (which frameworks are allowed, no silent imports):
  `ai/notebooklm/foundations_toolkit.md`. **Notation:** `book/foundations/notation.org`.

House style: Norwegian; intuition-first; no formal math beyond the course's G, P, T;
cases are exemplars, not the syllabus; **reference foundations, never re-derive them**.

### House-style rules (apply to every chapter)
1. **Orientation box** (`chapter/foundationorientationbox`) is labelled **"Oversikt"** (not
   "Kapitteloversikt"/"Grunnlagsoversikt"). Label lives in `book/book-html.org`
   (`window.bookBoxLabels`).
2. **No author/meta notes in rendered text** — e.g. "(kort)", "(TODO)", "(bekreft)". Notes
   to ourselves go in `# ` org comments, never in prose or list items. (Term glosses like
   "(utvidet form)", "(incidens)" are fine — they're content, not meta.)
3. **"Brukes i" / "Grunnlag som brukes"** list entries name the target chapter's heading
   **verbatim**, with no appended annotation. Link text must equal the target `**` title
   exactly (e.g. `[[#handheving][Strategisk håndheving]]`, not `… (AML-inspeksjonsspill)]]`).
   *(Checkable in QC: link text == target heading.)*
4. **Foundations use DIFFERENT examples from the application chapters — never reuse an
   application chapter's case** (Henrik, 2026-08-16). A foundation teaches the *tool* with
   its own generic-but-real illustration (as Spillteori uses etableringshindring/straffespark,
   not seilbåt/AML). So: Marked ≠ narkotika/AML‑incidence; Nash ≠ the 111 400 forlik/bruktbil;
   Omdømme ≠ Telenor/India — pick fresh illustrations. The brief-builders' proposed foundation
   examples that reuse app cases must be swapped at draft time.

## Resolved drafting decisions (Henrik, 2026-08-16) — these override any brief's open question

- **Foundations use different examples** — see house-style rule 4.
- **Omdømme model:** follow the lecture — infinite horizon, 90% continuation, geometric
  sum = 500. Regenerate/relabel the `agency_game`/`repeated_game` figures to this (drop the
  100% / 2-round version).
- **Slide-only, never-delivered material: EXCLUDE** (the book = what was taught live).
  So ch. 12 does NOT add the commented-out Becker high-fine/low-p, the expected-punishment
  equivalence tables, fines-vs-prison formalism, marginal deterrence, MSC/MSB formalism, or
  1MDB; ch. 11 does NOT add the kroppskamera-NKA. Keep the delivered treatment (already
  largely authored). Ignore the "GAP → add" proposals in those two briefs.
- **Forlik (ch. 17):** Marte/Peder are the running case **but confined to worked/example
  boxes only** — the main prose, captions, diagrams and robustness/intuition boxes stay
  abstract (saksøker/saksøkt), per Henrik 2026-10-12. **Draw the spilltre** (søke/ikke →
  vinne/tape) + a forliksrom illustration in the Spillteori figure style; the forliksrom
  diagram in the body is the **abstract schematic** (no names, no numbers), the concrete
  numbers live in the example box. On the 14 000 negotiation costs, **follow the slide/book
  treatment but add a short note flagging the subtlety** (whether an already-spent
  negotiation cost should count is debatable) — in our own words, do NOT reproduce the
  physical textbook. The section on what shapes the settlement is framed as **"Hva
  påvirker utfallet av forliksforhandlinger"** (not "utvider/krymper forliksrommet") and
  **enumerates the factors students should be able to discuss**, grounded in the slides and
  the øving-9 patenttroll + Finansklagenemnda-2025 solutions: win probability, tvistesum,
  each party's legal costs + who-pays rule, and **preferences — risk aversion, time
  preference (patience), reputation, psychological factors** (risk aversion is now a listed
  factor, no longer a one-line robustness note, per Henrik 2026-10-12). The chapter also carries
  the lecture's full "why do lawsuits happen" arc: the mutual-optimism story is **critiqued**
  (parties have incentives to share verifiable info), and the real drivers are asymmetric
  info that can't be credibly shared (esp. *preferences*), lawyer incentives, reputation,
  and settlement-not-allowed.
- **Røkke (ch. 18):** pull the Panopto SRT for the 2025-10-28/11-04 delivery when drafting
  ch. 18, so it's grounded in Henrik's words (currently slide-only).
- **Ch. 15 (Effektive kontrakter):** DROP "effektivt mislighold" (efficient breach — not
  taught). The chapter = *effektive klausuler* ("enige om alt unntatt pris") + *risiko-
  allokering* (minstekostnadsprinsippet). "Erstatning 120" belongs to Hvorfor kontrakter.
- **Ch. 13 (Strategisk håndheving):** confine to the two game-theory mechanisms
  (inspeksjonsspill + fangens dilemma/lempning). "Hvem betaler for AML" (incidence) →
  Marked; bank-level deterrence (§49/§50, checklist-gaming) → Optimal avskrekking.
- **Front matter:** keep three separate meta chapters — *Om kurset og eksamen* (00a),
  *Om boka* (00b), *KI til eksamensforberedelse* (00c). **These are being drafted by
  another session — do NOT edit `00a/00b/00c`.** KI is written; NotebookLM launches soon.

## Lessons from the Spillteori pilot (apply to every chapter)

- **Confirm the chapter→transcript mapping by reading** — the provisional map was wrong
  twice (lec05 = lawyer market, not contracts; lec06 = contracts). Never trust the map;
  open the transcript and verify before citing it.
- **Foundations use different, generic-but-real examples** than the application chapters'
  named cases (e.g. etableringshindring / straffespark in Spillteori, *not* seilbåt/AML).
  Named cases are referenced, not re-taught.
- **Flag new-to-book examples** ("ikke fra slides — bekreft") and anything "beyond source"
  in a `#` comment, for Henrik's confirmation.
- **Exam-relevant content is body text, never a "Til orientering" (awareness) box.**
- **Cross-links use current slugs + verbatim titles** (the crime split retired
  `#okonomisk-kriminalitet`; link text = target heading exactly).
- **QC after drafting:** balanced box tags, all cross-links resolve, build is clean.

### Figures (house style)

Draw the trees and matrices where they belong, in the slide style:
- **Game trees = inline SVG** (`#+begin_export html … #+end_export`): white-background
  branch labels (never sitting on the strokes), node names centred above/below the node,
  payoff pairs at the leaves with the convention stated in the caption, the
  backward-induction solution path highlighted (green), full width
  (`viewBox` ~760×340, `width:100%`), ~16–17px font, ~2.4/3.4px strokes. Check no label is
  clipped at the edges.
- **Normalform = org table** with read-instructions (rows/cols = strategies, cell =
  (utfall rad, utfall kolonne)) and the Nash-likevekt marked.
- Model exemplar: `foundations/07_spillteori.org`.
- *(Open: whether to regenerate figures from the slides' TikZ for pixel-exact match, or
  keep this inline-SVG house style. Inline SVG is self-contained; default to it for now.)*

## Brief template (Pass A) — the 8 fields

Each chapter's brief is a `#`-comment block at the top of its skeleton file:
1. **Scope & læringsmål** (one line). 2. **Builds on / must NOT re-teach** (which
foundations to reference). 3. **Source pointers** — confirmed transcript (lecNN + ~[mm:ss])
and slide deck/section, with the **exact worked-example numbers**. 4. **Examples** — main
worked example + 1–2 shorter; named. 5. **Cross-links** (verbatim-title slugs). 6. **Toolkit
compliance** — load-bearing frameworks; flag off-toolkit risk. 7. **Exam alignment / failure
modes** (from past exams / what Henrik flags). 8. **Open questions for Henrik.**

## The pipeline

1. **Brief** (research + outline) — expand the chapter's top-of-file `#` note into a full
   brief (scope; builds-on / don't-reteach; source pointers with transcript passages +
   exact numbers; main + secondary examples; cross-links; toolkit compliance; exam
   alignment / failure modes; open questions). → **Henrik reviews (gate).**
2. **Draft** — skeleton-compliant Norwegian prose per Rule 2, content per Rule 1.
3. **QC + fidelity check** — structure/box/notation/toolkit/cross-link compliance
   (the `/qc` skill: `ai/qc/lint.py` + the `ai/qc/rubrics/` agents) + the Rule-1
   source-trace check.

Order: finish foundations first (Marked → Spillteori → Asymmetrisk info → Omdømme →
Nash), then the application parts. NKA + crime chapters are the authored models.
