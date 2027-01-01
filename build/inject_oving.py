#!/usr/bin/env python3
"""inject_oving.py — single-source the book's exam questions from the øvinger.

The canonical question + example answer live ONCE, in
  assignments/questions/<name>.org          (the question)
  assignments/questions/<name>_solution.org (a "* Momenter til et godt svar"
                                              section + a "* Eksempelsvar" section,
                                              sub-points as *bold lead-ins*)

The book's ch. N exam-question block does not copy them; it carries only the
metadata and pulls the content:

  #+ATTR_HTML: :data-question-id straffbart-eq1
  #+begin_examquestion
  #+TITLE: Hvorfor er tyveri straffbart?
  #+PROPERTY: ... release 2026-09-01
  #+PROPERTY: oving tyveri            <- links to assignments/questions/tyveri*
  #+INCLUDE: "../../assignments/questions/.gen/tyveri.question.org"
  #+begin_goodanswer
  #+INCLUDE: "../../assignments/questions/.gen/tyveri.goodanswer.org"
  #+end_goodanswer
  #+begin_examplesolution
  #+INCLUDE: "../../assignments/questions/.gen/tyveri.examplesolution.org"
  #+end_examplesolution
  #+end_examquestion

This script scans the chapters for `#+PROPERTY: oving <name>` and, for each,
writes three heading-free fragments under assignments/questions/.gen/ that the
INCLUDE lines above pull in. The .gen/ dir is generated (git-ignored); edit the
canonical files, never the book copy. Run before the emacs export
(export_to_html.sh calls it, both locally and in CI / GitHub Pages).
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
QDIR = ROOT / "assignments" / "questions"
GEN = QDIR / ".gen"
CHAPTERS = ROOT / "book" / "chapters"

FRONTMATTER_RE = re.compile(r"^#\+[A-Za-z_]+:")   # #+TITLE:, #+OPTIONS:, #+LATEX_HEADER: …
COMMENT_RE = re.compile(r"^#(\s|$)")               # org comment lines


def question_body(text):
    """The question file's body: drop front-matter keywords and comment lines,
    but keep structural blocks like #+BEGIN_QUOTE / tables / lists intact."""
    out = [ln for ln in text.splitlines()
           if not FRONTMATTER_RE.match(ln) and not COMMENT_RE.match(ln)]
    return "\n".join(out).strip() + "\n"


def extract_block(text, name):
    """Content between `#+begin_<name>` and `#+end_<name>` (heading-free), or None."""
    m = re.search(rf"^#\+begin_{name}\s*\n(.*?)\n#\+end_{name}\s*$",
                  text, re.DOTALL | re.MULTILINE | re.IGNORECASE)
    return (m.group(1).strip() + "\n") if m else None


def find_ovinger():
    """All <name> referenced by '#+PROPERTY: oving <name>' across chapters."""
    names = set()
    for ch in sorted(CHAPTERS.glob("*.org")):
        for m in re.finditer(r"^#\+PROPERTY:\s*oving\s+(\S+)\s*$",
                             ch.read_text(encoding="utf-8"), re.MULTILINE):
            names.add(m.group(1))
    return sorted(names)


def main():
    names = find_ovinger()
    if not names:
        return 0
    GEN.mkdir(exist_ok=True)
    (GEN / ".gitignore").write_text("*\n", encoding="utf-8")  # never commit generated
    problems = []
    for name in names:
        qf = QDIR / f"{name}.org"
        sf = QDIR / f"{name}_solution.org"
        if not qf.exists() or not sf.exists():
            problems.append(f"{name}: missing {qf.name if not qf.exists() else sf.name}")
            continue
        question = question_body(qf.read_text(encoding="utf-8"))
        sol = sf.read_text(encoding="utf-8")
        good = extract_block(sol, "goodanswer")
        example = extract_block(sol, "examplesolution")
        if good is None or example is None:
            problems.append(
                f"{name}: solution needs a #+begin_goodanswer and a "
                f"#+begin_examplesolution block")
            continue
        (GEN / f"{name}.question.org").write_text(question, encoding="utf-8")
        (GEN / f"{name}.goodanswer.org").write_text(good, encoding="utf-8")
        (GEN / f"{name}.examplesolution.org").write_text(example, encoding="utf-8")
    if problems:
        sys.stderr.write("inject_oving: problems:\n  " + "\n  ".join(problems) + "\n")
        return 1
    print(f"inject_oving: generated fragments for {len(names)} øving(er): {', '.join(names)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
