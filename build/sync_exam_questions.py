#!/usr/bin/env python3
"""Single-source the exam question text into the sensorveiledning.

exam.org (the question paper) is the authority for the case intro and the four
question texts. This copies them verbatim into exam_solution.org so the two can
never drift.

In exam_solution.org the question restatements are the first #+begin_quote block
after the `* Brødmarkedet` heading (the case intro) and after each
`** Oppgave N (25 poeng) …` heading (question N). Those quote blocks are
rewritten, in place, from exam.org. Everything else (the model answers) is left
untouched. Idempotent.

Usage:
    python3 build/sync_exam_questions.py [exam.org] [exam_solution.org]
Defaults to exams/2026/.
"""
import re
import sys
import textwrap
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
EXAM = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 \
    else (HERE / ".." / "exams" / "2026" / "exam.org").resolve()
SOL = pathlib.Path(sys.argv[2]).resolve() if len(sys.argv) > 2 \
    else (HERE / ".." / "exams" / "2026" / "exam_solution.org").resolve()

NUM = re.compile(r"^(\d+)\.\s*\(25 poeng\)\.\s*(.*)$")
QUOTE = re.compile(r"#\+begin_quote\n.*?\n#\+end_quote", re.DOTALL)


def extract(exam_text):
    """{'case':…, 'q1':…, …} — verbatim prose from the Brødmarkedet section."""
    lines = exam_text.splitlines()
    i = next(k for k, l in enumerate(lines) if l.strip() == "* Brødmarkedet")
    j = next((k for k in range(i + 1, len(lines)) if lines[k].startswith("* ")),
             len(lines))
    intro, qs, cur = [], {}, None
    for l in lines[i + 1:j]:
        m = NUM.match(l)
        if m:
            cur = m.group(1)
            qs[cur] = [m.group(2)]
        elif l.strip() == "":
            cur = None
        elif cur:
            qs[cur].append(l.strip())
        else:
            intro.append(l.strip())
    out = {"case": " ".join(x for x in intro if x)}
    for k, v in qs.items():
        out["q" + k] = " ".join(x for x in v if x).strip()
    return out


def quote_block(text):
    return "#+begin_quote\n" + textwrap.fill(text, width=74) + "\n#+end_quote"


def replace_region(sol, start_pat, end_pat, key, text):
    """Replace the first quote block between start_pat and end_pat with text."""
    m = re.search(start_pat, sol)
    if not m:
        sys.exit(f"ERROR: heading for '{key}' not found in {SOL.name}")
    s = m.end()
    e = re.search(end_pat, sol[s:])
    e = s + e.start() if e else len(sol)
    region, n = QUOTE.subn(lambda _m: quote_block(text), sol[s:e], count=1)
    if n != 1:
        sys.exit(f"ERROR: expected exactly one quote block for '{key}', found {n}")
    return sol[:s] + region + sol[e:]


def main():
    data = extract(EXAM.read_text(encoding="utf-8"))
    missing = [k for k in ("case", "q1", "q2", "q3", "q4") if not data.get(k)]
    if missing:
        sys.exit(f"ERROR: could not extract {missing} from {EXAM.name}")
    sol = SOL.read_text(encoding="utf-8")
    sol = replace_region(sol, r"\n\* Brødmarkedet\n", r"\n\*\* ", "case", data["case"])
    for n in "1234":
        sol = replace_region(
            sol,
            rf"\n\*\* Oppgave {n} \(25 poeng\)[^\n]*\n",
            r"\n#\+begin_goodanswer",
            "q" + n, data["q" + n])
    SOL.write_text(sol, encoding="utf-8")
    print(f"Synced case + q1–q4 from {EXAM.name} into {SOL.name}")


if __name__ == "__main__":
    main()
