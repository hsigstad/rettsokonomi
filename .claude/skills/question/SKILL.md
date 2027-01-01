---
name: question
description: Draft or refine an exam-style question (exam, problem set, or end-of-chapter) in either course, then lint and QC it against the course's question-writing rules. Claude-native — Claude authors and checks in-context. Use when Henrik says "draft a tort exam question", "refine this problem-set question", or is building a question bank. Resolves the course from the working directory. Pairs with the `solution` skill (which writes the model answer).
---

# Teaching · question drafting + QC (both courses)

Claude-native: **Claude authors and QCs in-context.** Claude
**refines under instructor approval, not an autonomous author** — no new doctrine,
no scope creep. Question-side counterpart to the `solution` skill.

## 0. Resolve the course
Run from the course repo; detect it from the working directory:
- `courses/economic-analysis-of-law` → the **English (graduate)** course
- `courses/rettsokonomi` → the **Norwegian (bachelor)** course

Load that course's sources from the table; the workflow (draft → lint → QC) is identical.

| Source | English (graduate) | Norwegian (bachelor) |
|---|---|---|
| Question-writing rules (binding) | `workflow/feedback_question_writing.md` | `docs/feedback_question_writing.md` |
| Question structure | `workflow/exam_question_file_template.org` (`#+TITLE` inside the `examquestion` block) | the `exams/` `.org` papers as exemplars |
| Allowed knowledge | `book/foundations/` | `book/foundations/` + `ai/notebooklm/foundations_toolkit.md` |
| Mechanical lint | `python build/lint_book.py <file>` | `python ai/qc/lint.py <file>` |
| QC rubric | `ai/qc/rubrics/question_style.md` | `ai/qc/rubrics/{scope,fidelity,language}.md` |
| Source questions | `source_questions/<cat>/`, `problem_sets/`, `book/questions/`, `exams/` | `exams/`, `assignments/`, `docs/exam_question_ideas.md` |
| Output language | English | Norwegian (bokmål) |

## 1. Draft / refine (Claude, in-context)
Load the course's {rules, structure template, foundations}. Write the question so it is
**answerable using only `book/foundations/`**, **never names or hints at the framework**
(MST ends with "Discuss using economic theory"; ELE equivalently neutral), and defines its
options concretely. Honor the binding rules: no framework hints; neutral framing; concrete
options + precise non-compliance labels; only taught content; local legal terms; order by
analytical dependence; plain language. The expected framework is named only later, in the
solution guidelines (the `solution` skill).

## 2. Lint (deterministic — always run)
Run the course's linter (`build/lint_book.py` for MST, `ai/qc/lint.py` for ELE) on the file.

## 3. QC (Claude over the rubric)
Apply the course's question rubric(s) to the draft — ideally via a subagent that reads the
rubric + the file and returns findings by severity. Relay findings; **flag, don't auto-rewrite.**

## Notes
- Former-exam questions carry "(Eksamen YYYY)" + a released solution; fresh exam questions don't
  reuse a released question.
- After the question is settled, use the `solution` skill for its good-answer box + example
  solution. Record load-bearing feedback in the course's feedback log (`ai/feedback/edit_log.jsonl`).
