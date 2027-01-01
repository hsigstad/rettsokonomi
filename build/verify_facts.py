#!/usr/bin/env python3
"""
verify_facts — static (offline) consistency checks for Rettsøkonomi's year-varying
facts in docs/course.json. This is Step 1 of the /course-facts skill; the live
checks (Google Calendar, official exam schedule, Canvas) are done by the skill
using session tools.

    python build/verify_facts.py        # exit 0 = consistent, 1 = problems

Rettsøkonomi note: unlike the English course, this course's Canvas room is NOT generated from
the repo and its student site shows Norwegian free strings, so only the exam
datetime is kept structured under logistics. This checker therefore validates
the logistics.exam schema + sanity and prints the facts to compare against the
live sources; it does not compare generated Canvas HTML (there is none) and does
not flag hard-coded dates in the hand-written Norwegian syllabus.
"""
import datetime as _dt
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
COURSE = ROOT / "docs" / "course.json"
problems, notes = [], []


def check(cond, msg):
    (notes if cond else problems).append(("ok" if cond else "FAIL", msg))


def main():
    course = json.loads(COURSE.read_text(encoding="utf-8"))
    log = course.get("logistics") or {}
    e = log.get("exam") or {}

    check(bool(e), "logistics.exam present")
    for k in ("date", "start", "end"):
        check(k in e, f"logistics.exam.{k} present")

    try:
        exam = _dt.date.fromisoformat(e["date"])
        sessions = course.get("sessions") or []
        last = max(_dt.date.fromisoformat(s["date"]) for s in sessions) if sessions else None
        check(e["start"] < e["end"], f"exam start < end ({e.get('start')}–{e.get('end')})")
        if last:
            check(last <= exam, f"exam ({exam}) is after the last session ({last})")
        wd = exam.strftime("%A")
        notes.append(("info", f"exam: {wd} {exam.day} {exam:%B %Y}, {e['start']}–{e['end']} "
                              f"({e.get('tool','')}), confirmed={e.get('confirmed', False)}"))
    except (KeyError, ValueError) as ex:
        problems.append(("FAIL", f"logistics.exam dates do not parse: {ex}"))

    if not e.get("confirmed"):
        notes.append(("info", "exam.confirmed is false — verify the datetime against the "
                              "official exam schedule / StudentWeb, then set confirmed:true"))
    # meeting/term are intentionally free strings on this course
    notes.append(("info", f"meeting (free string): {course.get('course', {}).get('meeting', '')}"))

    print("course-facts · static verification (Rettsøkonomi)\n")
    for tag, msg in notes:
        print(f"  [{tag}] {msg}")
    for tag, msg in problems:
        print(f"  [{tag}] {msg}")
    print()
    if problems:
        print(f"✗ {len(problems)} problem(s). Fix docs/course.json, then re-run.")
        return 1
    print("✓ static checks passed. Next: run the live checks (calendar / exam schedule / Canvas).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
