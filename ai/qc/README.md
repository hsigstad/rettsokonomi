# Rettsøkonomi chapter QC

Quality control for the Rettsøkonomi book — **Claude-native**: the LLM-judgment aspects
run as **Claude agents inside a Claude Code session** (orchestrated by the `/qc` skill).

Two layers:

## 1. Deterministic linter — `lint.py` (no LLM)
Pure Python. Checks the mechanically-verifiable rules from `docs/authoring_spec.md` and
`docs/chapter_writing_instructions.md`:

- box tags balanced (`#+begin_X` / `#+end_X`)
- mandatory skeleton present (Oversikt box; closing sections *Gjennomgåtte eksempler*,
  *Hovedpoeng*, *Eksamensoppgaver* for application chapters)
- every `[[#slug][text]]` resolves to a real `:CUSTOM_ID:` anywhere in `book/`
- orientation-box list links: link text == target heading verbatim (house rule 3)
- no author/meta notes or leftover placeholders in rendered prose (`[Plassholder]`,
  `[TOKEN]`, `(TODO)`, `(kort)`, `(bekreft)`, "beyond source")

```bash
python ai/qc/lint.py --chapters 17
python ai/qc/lint.py --chapters 17,18 --json
python ai/qc/lint.py --all
# exit code != 0 if any ERROR-severity finding (tune with --fail-on warning)
```
Run this **before** the build gate, and after any structural edit.

## 2. Content aspects — Claude agents over `rubrics/*.md`
Each rubric is a self-contained prompt. In a Claude Code session, spawn one agent per aspect
(via the Agent tool), handing it the rubric + the chapter file (+ sources for `fidelity`).
Aggregate the returned findings into a report by severity.

| Aspect | Rubric | Binding reference |
|---|---|---|
| toolkit  | `rubrics/toolkit.md`  | `ai/notebooklm/foundations_toolkit.md`, `book/foundations/notation.org` |
| scope    | `rubrics/scope.md`    | course aim = transferable skill; cases are exemplars |
| language | `rubrics/language.md` | house style: measured phrasing, loanword terms, hyperlinked cross-refs |
| fidelity | `rubrics/fidelity.md` | the chapter's transcript + slides (OPTIONAL — needs sources) |

The `/qc` skill orchestrates both layers (lint, then fan out agents, then summarise).
You can also just ask a session to "QC chapter N" — it runs `lint.py` and the rubric agents.

## Design notes
- Claude is a **consistency checker, not an author** (same constraint as the English course). Aspects
  surface findings for Henrik; they never rewrite prose or import theory.
- ELE differs from the English course: there is **no shared Foundations-Toolkit `.org` spec** — the
  binding toolkit is `ai/notebooklm/foundations_toolkit.md`; **Coase-teoremet / normative
  Coase ARE in scope** for ELE (unlike the English course, which bans those terms); content is Norwegian.
- Reports are not committed — summarise findings in the session and let Henrik decide fixes.
