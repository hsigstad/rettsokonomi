---
name: solution
description: Draft or refine a course model good-answer + example solution for any question (exam, problem set, or end-of-chapter) in either course, then lint and QC it. Claude-native — Claude generates and checks in-context. Use when Henrik says "draft a solution for this tort/rettsøkonomi question", "generate the good-answer box + example solution", or is building exam/mock / problem-set solutions. Resolves the course from the working directory. Replaces the old `exam` skill.
---

# Teaching · solution drafting + QC (both courses)

Claude-native: **Claude generates and QCs in-context.** Claude is a
**consistency checker and refiner under instructor approval, not an autonomous author** — no
new doctrine, no scope creep.

## 0. Resolve the course
Run from the course repo; detect it from the working directory:
- `courses/economic-analysis-of-law` → the **English (graduate)** course
- `courses/rettsokonomi` → the **Norwegian (bachelor)** course

Load that course's sources from the table; the workflow (generate → lint → QC) is identical.

| Source | English (graduate) | Norwegian (bachelor) |
|---|---|---|
| Generation spec | `ai/prompts/solution_generator.md` | `ai/notebooklm/solution_generator_guide.md` |
| Structure template | `workflow/example_solution_template.org` | `docs/example_solution_template.org` |
| Framework labels (verbatim) | `book/foundations/canonical_framework_labels.org` | the §5 label set in `ai/notebooklm/solution_generator_guide.md` (mirrored in `ai/notebooklm/foundations_toolkit.md`) |
| Allowed concepts | `book/foundations/` | `book/foundations/` + `ai/notebooklm/foundations_toolkit.md` |
| Binding preferences | `workflow/feedback_question_writing.md` | `docs/feedback_question_writing.md` |
| Mechanical lint | `python build/lint_book.py <file>` | `python ai/qc/lint.py <file>` |
| QC rubric | `ai/qc/rubrics/solution_style.md` | `ai/qc/rubrics/solution_style.md` |
| Output language | English | Norwegian (bokmål) |
| Scope note | (MST toolkit; see course_boundaries) | **moral hazard & eksternaliteter OUT; Coase IN; notation G/P/T only** |

Source questions — MST: `source_questions/<category>/`, `problem_sets/`, `book/questions/`,
`exams/`; ELE: `exams/`, `assignments/`, `book/`. **Never modify the source question files.**

## 1. Generate (Claude, in-context)
Load the course's {spec, structure template, framework labels, foundations, preferences} from
the table, then write the two blocks yourself in the course's language, using the block +
heading syntax the course's `example_solution_template.org` defines (both courses: a goodanswer
box + an example solution with **bold-leadtext headings**, valid for single-sourcing into the book).

Honor (both courses): answerable using only the foundations; **never name the framework in the
question text** (questions end "Discuss using economic theory" / "Diskuter ved hjelp av økonomisk
teori"); course term on first mention; restate the question text **verbatim** from the source;
**only REAL costs/benefits enter a cost–benefit tally — price changes and other transfers
(fines, tax, compensation, surplus splits) are out, noted only via the incentive they create**;
end on a **conditional** (not categorical) conclusion. The cost–benefit section is **triggered,
not mandatory** — welfare/NKA questions use it; mechanism-design questions turn on a decision rule.

## 2. Lint (deterministic — always run)
Run the course's lint command (table). Fix every hit (or justify a `lint-ok:` suppression).

## 3. QC (Claude agent over the rubric)
Apply the course's `ai/qc/rubrics/solution_style.md` to the drafted solution + its question —
ideally by spawning a subagent that reads the rubric + files and returns findings by severity.
Relay findings to Henrik; **flag, don't auto-rewrite.** Then place the file in its target
(book question, PS, or exam) and run the chapter build if needed.

## Notes
- Released problem-set solutions are frozen as authored — don't regenerate them.
- English course only: record load-bearing feedback in `ai/feedback/edit_log.jsonl` (see its README).
- Final exam assembly (`exams/*.org`) is hand-authored, compiled to PDF via LaTeX (`build/`).
- **Keep the student-facing NotebookLM guide (`ai/notebooklm/solution_generator_guide.md`) and
  this instructor spec in sync** — an improvement to one usually belongs in the other.
