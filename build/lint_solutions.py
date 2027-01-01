#!/usr/bin/env python3
"""
lint_solutions.py — QC/lint for the Rettsøkonomi øving solutions.

ELE does NOT use MST's generative source→book LLM pipeline: the solution files
in assignments/questions/<name>_solution.org are hand-authored directly in their
final form, and build/inject_oving.py copies the two blocks verbatim into the
book. This linter is the "check, don't regenerate" counterpart — it flags drift
before it reaches the book build.

It checks, per solution file:

  STRUCTURE / BOOK-COMPATIBILITY (deterministic — these catch real breakage)
    - both #+begin_goodanswer and #+begin_examplesolution blocks are present
      (the house convention, shared with MST and the other øvinger);
    - inject_oving.py's own regex extracts both blocks cleanly;
    - no `*`/`**` org headings inside the blocks (breaks the book's block);
    - no nested #+begin_… blocks inside the blocks (quote/boxes — no precedent,
      book-unsafe); the "Til orientering" (awarenessbox) + any notes live OUTSIDE
      the two extracted blocks, so teacher-only content never reaches the book;
    - the paired question file <name>.org exists.

  NOTATION CONSISTENCY (deterministic heuristic vs book/foundations/notation.org)
    - flags MST-style core-model symbols (B, p, S) leaking into inline math —
      ELE uses G, P, T, W this year (see notation.org "Notasjonsvalg 2026 vs 2027").

  TOOLKIT GROUNDING (optional, --llm)
    - an OpenAI pass that judges whether the answer is grounded in the course
      toolkit (book/foundations/) and stays within scope. Off by default so the
      linter runs with no API key; scaffolded, not required.

Usage
  python build/lint_solutions.py                 # lint every solution
  python build/lint_solutions.py panama          # one øving (by slug)
  python build/lint_solutions.py --json
  python build/lint_solutions.py --fail-on error  # exit 1 if any error (CI gate)
  python build/lint_solutions.py --llm            # add the toolkit-grounding pass
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QDIR = ROOT / "assignments" / "questions"
NOTATION = ROOT / "book" / "foundations" / "notation.org"
COURSE_JSON = ROOT / "docs" / "course.json"

BLOCKS = ("goodanswer", "examplesolution")


def active_slugs() -> list[str]:
    """Slugs that actually reach a build — the union of
      · docs/course.json ovinger[]            (the student-site decks), and
      · #+PROPERTY: oving <slug> in book/chapters/* (what inject_oving pulls).
    A solution outside this union is an orphan (no build reads it)."""
    slugs: list[str] = []
    try:
        cd = json.loads(COURSE_JSON.read_text(encoding="utf-8"))
        slugs += [ov["slug"] for ov in cd.get("ovinger", []) if ov.get("slug")]
    except (OSError, ValueError):
        pass
    for ch in sorted((ROOT / "book" / "chapters").glob("*.org")):
        slugs += re.findall(r"^#\+PROPERTY:\s*oving\s+(\S+)\s*$",
                            ch.read_text(encoding="utf-8"), re.M)
    # de-dup, preserve order
    return list(dict.fromkeys(slugs))


# ---- the exact extraction inject_oving.py uses (keep in sync) ---------------
def extract_block(text: str, name: str):
    m = re.search(rf"^#\+begin_{name}\s*\n(.*?)\n#\+end_{name}\s*$",
                  text, re.DOTALL | re.MULTILINE | re.IGNORECASE)
    return m.group(1) if m else None


def canonical_symbols() -> set[str]:
    """Core-model symbols declared in notation.org (the | \\(G\\) | … | table)."""
    if not NOTATION.exists():
        return {"G", "P", "T", "W"}
    syms = set(re.findall(r"^\|\s*\\\(([A-Za-z])\\\)", NOTATION.read_text(encoding="utf-8"), re.M))
    return syms or {"G", "P", "T", "W"}


# the English course's core-model notation — explicitly NOT used by ELE this year. We flag only
# the clear leak indicators: lowercase \(p\) (ELE's probability is uppercase \(P\)) and
# \(S\) (ELE's severity is \(T\)). NOT \(B\): solutions legitimately define local
# variables like a bounty \(B\) (see panama), so flagging every \(B\) is a false positive.
MST_SYMBOLS = {"p", "S"}


def lint_file(stem: str, llm: bool = False) -> dict:
    qf, sf = QDIR / f"{stem}.org", QDIR / f"{stem}_solution.org"
    findings: list[tuple[str, str]] = []   # (level, message); level ∈ error|warn|info

    if not qf.exists():
        findings.append(("error", f"missing question file {qf.name}"))
    sol = sf.read_text(encoding="utf-8")

    # --- structure / book-compatibility ---
    blocks = {}
    for name in BLOCKS:
        body = extract_block(sol, name)
        if body is None:
            findings.append(("error", f"missing #+begin_{name} … #+end_{name} block "
                                      f"(house convention; required by inject_oving)"))
        else:
            blocks[name] = body

    for name, body in blocks.items():
        for ln in body.splitlines():
            if re.match(r"^\*+\s", ln):
                findings.append(("error", f"{name}: org heading inside block "
                                          f"(use *bold lead-ins*, not headings): {ln.strip()[:60]!r}"))
            if re.match(r"^#\+begin_", ln):
                findings.append(("warn", f"{name}: nested block inside ({ln.strip()}) "
                                         f"— no precedent, may break the book build"))

    # teacher-only blocks must sit OUTSIDE the extracted blocks
    for extra in re.findall(r"#\+begin_(awarenessbox|examplebox|intuitionbox|robustnessbox)", sol):
        if any(extra in (blocks.get(b) or "") for b in BLOCKS):
            findings.append(("warn", f"{extra} appears INSIDE an extracted block "
                                     f"→ it would leak into the book; move it outside"))

    # --- notation consistency ---
    canon = canonical_symbols()
    inline_math = " ".join(re.findall(r"\\\((.*?)\\\)", sol, re.DOTALL))
    for m in sorted(MST_SYMBOLS):
        if re.search(rf"(?<![A-Za-z]){re.escape(m)}(?![A-Za-z])", inline_math):
            findings.append(("warn", f"notation: MST-style symbol \\({m}\\) in math — "
                                     f"ELE uses {', '.join(sorted(canon))} this year (notation.org)"))

    # --- optional LLM toolkit-grounding pass ---
    if llm:
        findings.append(_llm_toolkit_check(stem, sol))

    return {"stem": stem, "findings": findings,
            "ok": not any(l == "error" for l, _ in findings)}


def _llm_toolkit_check(stem: str, sol: str) -> tuple[str, str]:
    """Scaffold: judge toolkit-grounding with OpenAI. Key-free fallback = info."""
    import os
    if not os.environ.get("OPENAI_API_KEY"):
        return ("info", "llm: skipped (no OPENAI_API_KEY)")
    try:
        from openai import OpenAI
    except ImportError:
        return ("info", "llm: skipped (openai not installed)")
    foundations = "\n\n".join(
        p.read_text(encoding="utf-8") for p in sorted((ROOT / "book" / "foundations").glob("*.org")))
    client = OpenAI()
    prompt = (
        "Du vurderer et eksempelsvar i rettsøkonomi mot kursets verktøykasse "
        "(foundations). Svar med JSON {\"grounded\": bool, \"issues\": [str]}. "
        "Flagg KUN: (a) teori brukt som ikke finnes i verktøykassen, (b) notasjon "
        "som avviker fra notation.org, (c) påstander utenfor pensum.\n\n"
        f"=== VERKTØYKASSE ===\n{foundations}\n\n=== SVAR ({stem}) ===\n{sol}")
    r = client.chat.completions.create(
        model="gpt-5.2", messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"})
    data = json.loads(r.choices[0].message.content)
    if data.get("grounded") and not data.get("issues"):
        return ("info", "llm: toolkit-grounded, no issues")
    return ("warn", "llm: " + "; ".join(data.get("issues") or ["not grounded"]))


TEMPLATE = ROOT / "docs" / "example_solution_template.org"


def canonical_sections() -> list[str]:
    """The canonical section names from docs/example_solution_template.org
    (the '- *Name* …' bullets under 'Seksjonsbibliotek'). Empty if absent."""
    if not TEMPLATE.exists():
        return []
    body = TEMPLATE.read_text(encoding="utf-8")
    m = re.search(r"\*+\s*Seksjonsbibliotek(.*?)(?:\n\*+\s|\Z)", body, re.DOTALL)
    region = m.group(1) if m else ""
    return [mm.group(1).strip() for mm in re.finditer(r"^- \*([^*]+)\*", region, re.M)]


def section_leads(stem: str) -> list[str]:
    """Bold lead-in 'section titles' at the start of lines in the examplesolution
    (e.g. '*Teori og mekanisme.* …' → 'Teori og mekanisme'). Heuristic."""
    sf = QDIR / f"{stem}_solution.org"
    if not sf.exists():
        return []
    ex = extract_block(sf.read_text(encoding="utf-8"), "examplesolution") or ""
    leads = []
    for ln in ex.splitlines():
        m = re.match(r"^\*([^*\n]+)\*", ln.strip())
        if m:
            leads.append(re.split(r"[.:–-]", m.group(1).strip(), 1)[0].strip())
    return leads


def report_sections(stems: list[str]) -> None:
    """Optional, informational: show each solution's section leads and whether they
    match the template's canonical library. Custom leads are expected for
    decision-logic (Type-3) solutions like panama — this is a conformance aid, not
    a gate."""
    canon = canonical_sections()
    canon_lc = {c.lower() for c in canon}
    print(f"Kanoniske seksjoner (mal): {', '.join(canon) or '(mal mangler)'}\n")
    for s in stems:
        leads = section_leads(s)
        print(f"{s}:")
        if not leads:
            print("   (ingen fet-ledetekst-seksjoner)")
        for t in leads:
            print(f"   {'✓' if t.lower() in canon_lc else '·'} {t}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("slugs", nargs="*", help="øving slugs to lint (default: all)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--llm", action="store_true", help="add the OpenAI toolkit-grounding pass")
    ap.add_argument("--sections", action="store_true",
                    help="(optional) report section leads vs the template's canonical library")
    ap.add_argument("--fail-on", choices=["error", "warn"], default=None,
                    help="exit 1 if any finding at this level or above")
    args = ap.parse_args()

    on_disk = sorted(p.stem[:-9] for p in QDIR.glob("*_solution.org"))
    active = active_slugs()
    # Default: lint the øvinger wired into the course. Explicit slugs override.
    stems = args.slugs or (active or on_disk)
    orphans = [] if args.slugs else [s for s in on_disk if active and s not in active]

    if args.sections:
        report_sections(stems)
        return 0

    results = [lint_file(s, llm=args.llm) for s in stems]

    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        ICON = {"error": "✗", "warn": "⚠", "info": "·"}
        for r in results:
            if not r["findings"]:
                print(f"✓ {r['stem']}")
                continue
            print(f"{'✓' if r['ok'] else '✗'} {r['stem']}")
            for level, msg in r["findings"]:
                print(f"   {ICON[level]} {msg}")
        n_err = sum(1 for r in results for l, _ in r["findings"] if l == "error")
        n_warn = sum(1 for r in results for l, _ in r["findings"] if l == "warn")
        print(f"\n{len(results)} solution(s) · {n_err} error(s) · {n_warn} warning(s)")
        if orphans:
            print(f"· orphaned (not in course.json ovinger, not linted): {', '.join(orphans)}")

    levels = [l for r in results for l, _ in r["findings"]]
    if args.fail_on == "error" and "error" in levels:
        return 1
    if args.fail_on == "warn" and ("warn" in levels or "error" in levels):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
