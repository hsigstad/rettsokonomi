#!/usr/bin/env python3
"""
exam_release_status — the eksamensøving solution-release dashboard.

Exam-question solutions in the book are date-gated: the student build
(`export_to_html.sh --gate`) omits a solution until its `#+PROPERTY: release`
date has passed. Preliminary dates are set conservatively (safely AFTER planned
coverage) so a solution can never appear before it is taught; as the semester
firms up you UPDATE each date to just after the lecture where it is covered.

Usage:
    python build/exam_release_status.py                 # status table (as of today)
    python build/exam_release_status.py --as-of 2026-09-15
    python build/exam_release_status.py --set <id> <YYYY-MM-DD>   # update one date
    python build/exam_release_status.py --json          # machine-readable (for reminders)

After a --set, rebuild to apply: `build/export_to_html.sh --gate`.
"""
import argparse, datetime as dt, json, pathlib, re, sys

BOOK = pathlib.Path(__file__).resolve().parent.parent / "book"
SCAN_DIRS = ["chapters", "foundations"]

ID_RE      = re.compile(r":data-question-id\s+(\S+)")
TITLE_RE   = re.compile(r"^#\+TITLE:\s*(.*)$")
RELEASE_RE = re.compile(r"^#\+PROPERTY:\s*release\s+(\S+)")
PROP_RE    = re.compile(r"^#\+PROPERTY:\s*(\w+)\s+(.*)$")
PROVIS_RE  = re.compile(r"^#\s*PROVISIONAL")


def org_files():
    for d in SCAN_DIRS:
        yield from sorted((BOOK / d).glob("*.org"))


def scan():
    """Return a list of question dicts across all book org files."""
    out = []
    for f in org_files():
        lines = f.read_text(encoding="utf-8").splitlines()
        pending_id = None
        i = 0
        while i < len(lines):
            m = ID_RE.search(lines[i])
            if m:
                pending_id = m.group(1)
            if lines[i].startswith("#+begin_examquestion"):
                q = {"id": pending_id, "file": f.name, "title": None,
                     "release": None, "chapter": None, "source": None,
                     "provisional": False}
                j = i + 1
                while j < len(lines) and not lines[j].startswith("#+end_examquestion"):
                    t = TITLE_RE.match(lines[j])
                    if t: q["title"] = t.group(1).strip()
                    r = RELEASE_RE.match(lines[j])
                    if r:
                        q["release"] = r.group(1)
                        if j > 0 and PROVIS_RE.match(lines[j-1]): q["provisional"] = True
                    p = PROP_RE.match(lines[j])
                    if p and p.group(1) in ("chapter", "source"):
                        q[p.group(1)] = p.group(2).strip()
                    j += 1
                out.append(q); pending_id = None; i = j
            i += 1
    return out


def status_of(rel, as_of):
    if not rel: return "NO DATE"
    try: d = dt.date.fromisoformat(rel)
    except ValueError: return "BAD DATE"
    n = (d - as_of).days
    if n <= 0: return "released"
    return f"in {n}d"


def cmd_status(qs, as_of, as_json):
    qs = sorted(qs, key=lambda q: (q["release"] or "9999-99-99", q["id"] or ""))
    if as_json:
        for q in qs: q["status"] = status_of(q["release"], as_of)
        print(json.dumps({"as_of": as_of.isoformat(), "questions": qs},
                         ensure_ascii=False, indent=2)); return
    print(f"Eksamensøving solution-release status  (as of {as_of})\n")
    print(f"  {'ID':40} {'release':11} {'status':9} title")
    print(f"  {'-'*40} {'-'*11} {'-'*9} {'-'*30}")
    pend = 0
    for q in qs:
        st = status_of(q["release"], as_of)
        flag = " *" if q["provisional"] else "  "
        if st not in ("released",): pend += 1
        print(f"  {(q['id'] or '?'):40} {(q['release'] or '—'):11} {st:9} {q['title'] or ''}{flag}")
    print(f"\n  * = provisional date (confirm/update once you know the coverage date).")
    print(f"  {pend} solution(s) not yet released. Update a date:")
    print(f"    python build/exam_release_status.py --set <id> <YYYY-MM-DD>")
    print(f"  then rebuild the student book:  build/export_to_html.sh --gate")


def cmd_set(qs, qid, date):
    try: dt.date.fromisoformat(date)
    except ValueError: sys.exit(f"bad date (want YYYY-MM-DD): {date}")
    match = [q for q in qs if q["id"] == qid]
    if not match: sys.exit(f"no exam question with id '{qid}'. Run without args to list.")
    f = BOOK / [d for d in SCAN_DIRS if (BOOK/d/match[0]['file']).exists()][0] / match[0]["file"]
    lines = f.read_text(encoding="utf-8").splitlines()
    # locate the block, then set/insert its release property (and drop a preceding PROVISIONAL note)
    pend = None; i = 0; done = False
    while i < len(lines) and not done:
        m = ID_RE.search(lines[i])
        if m: pend = m.group(1)
        if lines[i].startswith("#+begin_examquestion") and pend == qid:
            j = i + 1; rel_idx = None; title_idx = None
            while j < len(lines) and not lines[j].startswith("#+end_examquestion"):
                if RELEASE_RE.match(lines[j]): rel_idx = j
                if TITLE_RE.match(lines[j]): title_idx = j
                j += 1
            if rel_idx is not None:
                lines[rel_idx] = f"#+PROPERTY: release {date}"
                if rel_idx > 0 and PROVIS_RE.match(lines[rel_idx-1]): del lines[rel_idx-1]
            else:
                at = (title_idx if title_idx is not None else i) + 1
                lines.insert(at, f"#+PROPERTY: release {date}")
            done = True
        i += 1
    f.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"set release of {qid} → {date} (in {f.name}).")
    print("rebuild the student book to apply:  build/export_to_html.sh --gate")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--as-of")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--set", nargs=2, metavar=("ID", "DATE"))
    a = ap.parse_args()
    as_of = dt.date.fromisoformat(a.as_of) if a.as_of else dt.date.today()
    qs = scan()
    if a.set: cmd_set(qs, a.set[0], a.set[1])
    else:     cmd_status(qs, as_of, a.json)


if __name__ == "__main__":
    main()
