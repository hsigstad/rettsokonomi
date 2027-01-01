#!/usr/bin/env python3
"""Rettsøkonomi deterministic chapter linter (no LLM).

Checks the mechanically-verifiable rules from docs/authoring_spec.md and
docs/chapter_writing_instructions.md:
  - box tags balanced (#+begin_X / #+end_X)
  - mandatory skeleton present (Oversikt box; closing sections)
  - every [[#slug][text]] resolves to a real :CUSTOM_ID: in the book
  - orientation-box list links: text == target heading verbatim (house rule 3)
  - no author/meta notes or leftover placeholders in rendered prose

The LLM-judgment aspects (toolkit, scope, language, fidelity) are NOT here —
those run as Claude agents against ai/qc/rubrics/*.md. See ai/qc/README.md.

Usage:
  python ai/qc/lint.py --chapters 17
  python ai/qc/lint.py --chapters 17,18 --json
  python ai/qc/lint.py --all
Exit code is non-zero if any ERROR-severity finding is present (use --fail-on
to change the threshold).
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys

BOOK = os.path.join(os.path.dirname(__file__), "..", "..", "book")
BOOK = os.path.normpath(BOOK)

LINK_RE = re.compile(r"\[\[#([A-Za-z0-9-]+)\]\[([^\]]+)\]\]")
HEADING_RE = re.compile(r"^(\*+)\s+(.*?)\s*$")
CUSTOMID_RE = re.compile(r"^\s*:CUSTOM_ID:\s+(\S+)\s*$")

# Rendered-prose tokens that must never ship (meta notes / placeholders).
FORBIDDEN = [
    (re.compile(r"\[Plassholder"), "leftover [Plassholder …] placeholder"),
    (re.compile(r"\[TOKEN\]"), "leftover [TOKEN] placeholder"),
    (re.compile(r"\(TODO\)|\bTODO\b"), "TODO note in rendered text"),
    (re.compile(r"\(kort\)"), "author meta-note '(kort)'"),
    (re.compile(r"\(bekreft\)|\bbekreft\b", re.IGNORECASE), "unresolved 'bekreft' note"),
    (re.compile(r"beyond source", re.IGNORECASE), "'beyond source' fidelity flag"),
]

SEV_ORDER = {"error": 3, "warning": 2, "info": 1}


def strip_tags(title: str) -> str:
    """Drop a trailing org tag cluster like ' :foo:bar:' from a heading."""
    return re.sub(r"\s+:[A-Za-z0-9_@#%:]+:\s*$", "", title).strip()


def build_anchor_index(book_dir: str) -> dict[str, str]:
    """Map every :CUSTOM_ID: in the book to its nearest preceding heading title."""
    index: dict[str, str] = {}
    for path in glob.glob(os.path.join(book_dir, "**", "*.org"), recursive=True):
        if path.endswith("~"):
            continue
        last_heading = None
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                hm = HEADING_RE.match(line)
                if hm:
                    last_heading = strip_tags(hm.group(2))
                    continue
                cm = CUSTOMID_RE.match(line)
                if cm and last_heading is not None:
                    index[cm.group(1)] = last_heading
    return index


def role_of(path: str) -> str:
    base = os.path.basename(path)
    if "/foundations/" in path.replace("\\", "/"):
        return "foundation"
    if re.match(r"^00", base):
        return "meta"
    return "application"


def lint_chapter(path: str, anchors: dict[str, str]) -> list[dict]:
    findings: list[dict] = []
    with open(path, encoding="utf-8") as fh:
        lines = fh.readlines()
    rel = os.path.relpath(path, os.path.dirname(os.path.dirname(os.path.dirname(path))))

    def add(sev, check, msg, line=None):
        findings.append({"severity": sev, "check": check, "msg": msg, "line": line})

    # --- box balance ---
    stack: list[tuple[str, int]] = []
    in_export = False
    heading_titles: set[str] = set()
    orient_box_range: tuple[int, int] | None = None
    box_start = None
    for i, line in enumerate(lines, 1):
        bm = re.match(r"^\s*#\+begin_([a-zA-Z]+)", line)
        em = re.match(r"^\s*#\+end_([a-zA-Z]+)", line)
        if bm:
            name = bm.group(1).lower()
            stack.append((name, i))
            if name.endswith("orientationbox"):
                box_start = i
            if name == "export":
                in_export = True
        elif em:
            name = em.group(1).lower()
            if not stack:
                add("error", "boxes", f"#+end_{name} with no open box", i)
            elif stack[-1][0] != name:
                add("error", "boxes",
                    f"#+end_{name} does not match open #+begin_{stack[-1][0]} (line {stack[-1][1]})", i)
                stack.pop()
            else:
                stack.pop()
            if name.endswith("orientationbox") and box_start:
                orient_box_range = (box_start, i)
            if name == "export":
                in_export = False
        hm = HEADING_RE.match(line)
        if hm:
            heading_titles.add(strip_tags(hm.group(2)))
    for name, i in stack:
        add("error", "boxes", f"#+begin_{name} never closed", i)

    # --- structure (skeleton) ---
    role = role_of(path)
    if not orient_box_range:
        add("error", "structure", "no Oversikt orientation box (*orientationbox)")
    if role == "application":
        for sec in ("Gjennomgåtte eksempler", "Hovedpoeng", "Eksamensoppgaver"):
            if sec not in heading_titles:
                add("error", "structure", f"missing mandatory section: *** {sec}")
    elif role == "foundation":
        if "Hovedpoeng" not in heading_titles:
            add("warning", "structure", "foundation has no *** Hovedpoeng section")

    # --- links + meta-note scan (skip export blocks & comment lines) ---
    in_export = False
    for i, line in enumerate(lines, 1):
        if re.match(r"^\s*#\+begin_export", line):
            in_export = True
        elif re.match(r"^\s*#\+end_export", line):
            in_export = False
            continue
        if in_export:
            continue

        for slug, text in LINK_RE.findall(line):
            if slug not in anchors:
                add("error", "links", f"[[#{slug}]] does not resolve to any :CUSTOM_ID:", i)
            else:
                target = anchors[slug]
                in_orient = orient_box_range and orient_box_range[0] <= i <= orient_box_range[1]
                is_list_item = line.lstrip().startswith("- ")
                if text.strip() != target and in_orient and is_list_item:
                    add("error", "links",
                        f"orientation-box link text '{text}' != target heading '{target}' (house rule 3)", i)
                elif text.strip() != target:
                    add("info", "links",
                        f"link text '{text}' differs from target heading '{target}' (ok if intentional)", i)

        # meta-note / placeholder scan — skip org comment lines ('# ' / bare '#')
        if re.match(r"^\s*#(\s|$)", line) and not line.lstrip().startswith("#+"):
            continue
        for rx, label in FORBIDDEN:
            if rx.search(line):
                add("warning", "meta", f"{label}: {line.strip()[:80]}", i)

    for f in findings:
        f["file"] = rel
    return findings


def resolve_chapters(spec: str, all_: bool) -> list[str]:
    paths = []
    search = [os.path.join(BOOK, "chapters"), os.path.join(BOOK, "foundations")]
    if all_:
        for d in search:
            paths += sorted(glob.glob(os.path.join(d, "*.org")))
    else:
        for num in spec.split(","):
            num = num.strip().zfill(2)
            hits = []
            for d in search:
                hits += glob.glob(os.path.join(d, f"{num}_*.org"))
            if not hits:
                print(f"warning: no chapter file for '{num}'", file=sys.stderr)
            paths += sorted(hits)
    return [p for p in paths if not p.endswith("~")]


def main() -> int:
    ap = argparse.ArgumentParser(description="Rettsøkonomi deterministic chapter linter")
    ap.add_argument("--chapters", default="", help="comma-separated chapter numbers, e.g. 17,18")
    ap.add_argument("--all", action="store_true", help="lint every chapter + foundation")
    ap.add_argument("--json", action="store_true", help="emit JSON")
    ap.add_argument("--fail-on", choices=list(SEV_ORDER), default="error",
                    help="minimum severity that makes the run fail (default: error)")
    args = ap.parse_args()

    if not args.chapters and not args.all:
        ap.error("pass --chapters N[,M…] or --all")

    anchors = build_anchor_index(BOOK)
    chapters = resolve_chapters(args.chapters, args.all)

    all_findings: list[dict] = []
    for path in chapters:
        all_findings += lint_chapter(path, anchors)

    if args.json:
        print(json.dumps(all_findings, ensure_ascii=False, indent=2))
    else:
        if not all_findings:
            print("✓ no findings")
        cur = None
        for f in sorted(all_findings, key=lambda x: (x["file"], -SEV_ORDER[x["severity"]], x["line"] or 0)):
            if f["file"] != cur:
                cur = f["file"]
                print(f"\n{cur}")
            loc = f":{f['line']}" if f["line"] else ""
            sym = {"error": "✗", "warning": "⚠", "info": "·"}[f["severity"]]
            print(f"  {sym} [{f['check']}{loc}] {f['msg']}")
        counts = {s: sum(1 for f in all_findings if f["severity"] == s) for s in SEV_ORDER}
        print(f"\n{counts['error']} error(s) · {counts['warning']} warning(s) · {counts['info']} info")

    thresh = SEV_ORDER[args.fail_on]
    return 1 if any(SEV_ORDER[f["severity"]] >= thresh for f in all_findings) else 0


if __name__ == "__main__":
    sys.exit(main())
