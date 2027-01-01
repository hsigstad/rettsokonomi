#!/usr/bin/env python3
"""
release_due_solutions — flip øving solution gates on the Monday they are due.

Each øving in docs/course.json carries a `solution` field: the lecture number
in which its solution is discussed. Lectures run on Mondays, 10:00–11:45, from
the first session (see FIRST_SESSION) weekly through the last (LAST_SESSION).

Run early each Monday (before the lecture). The script computes today's lecture
number from the Monday schedule and releases the øving whose solution lecture IS
today (solution == today's lecture) if it is still `solution_released: false`.

Exact-match is deliberate: it releases only the deck actually due today and never
surprise-publishes an earlier one whose gate was left down because the live
schedule drifted from course.json. Overdue-but-unreleased øvinger are reported
so you can flip them by hand if that was an oversight.

It only acts on a Monday inside the term; any other day it is a no-op, so it is
safe to run unconditionally from cron/a routine.

Usage:
    python build/release_due_solutions.py              # dry-run, print what would flip
    python build/release_due_solutions.py --apply      # flip + write course.json
    python build/release_due_solutions.py --apply --push   # + git commit & push main
    python build/release_due_solutions.py --as-of 2026-09-28 [--apply ...]
"""
import argparse, datetime as dt, json, pathlib, subprocess, sys

REPO = pathlib.Path(__file__).resolve().parent.parent
COURSE_JSON = REPO / "docs" / "course.json"

# Lecture schedule — Mondays 10:00–11:45 (logistics note in course.json,
# confirmed against Henrik's Google Calendar).
FIRST_SESSION = dt.date(2026, 8, 17)
LAST_SESSION = dt.date(2026, 11, 16)


def lecture_number(today: dt.date):
    """Return the lecture number if `today` is a term Monday, else None."""
    if today.weekday() != 0:  # 0 = Monday
        return None
    if not (FIRST_SESSION <= today <= LAST_SESSION):
        return None
    return (today - FIRST_SESSION).days // 7 + 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--as-of", help="YYYY-MM-DD; default today (local date)")
    ap.add_argument("--apply", action="store_true", help="write the flips to course.json")
    ap.add_argument("--push", action="store_true", help="git commit & push main (implies --apply)")
    args = ap.parse_args()
    if args.push:
        args.apply = True

    today = dt.date.fromisoformat(args.as_of) if args.as_of else dt.date.today()
    lec = lecture_number(today)
    if lec is None:
        print(f"{today} is not a term Monday — nothing to do.")
        return 0

    data = json.loads(COURSE_JSON.read_text(encoding="utf-8"))
    ovinger = data.get("ovinger", [])
    due = [
        o for o in ovinger
        if not o.get("solution_released", False) and o.get("solution") == lec
    ]
    overdue = [
        o for o in ovinger
        if not o.get("solution_released", False) and o.get("solution") is not None
        and o["solution"] < lec
    ]

    print(f"{today} = Forelesning {lec}. Due today: "
          + (", ".join(f'øving {o["n"]} ({o["slug"]})' for o in due) if due else "none"))
    if overdue:
        print("  ! overdue & still unreleased (flip by hand if that was an oversight): "
              + ", ".join(f'øving {o["n"]} ({o["slug"]}, solution=F{o["solution"]})' for o in overdue))
    if not due:
        return 0

    if not args.apply:
        print("(dry-run — pass --apply to write, --push to also deploy)")
        return 0

    for o in due:
        o["solution_released"] = True
    COURSE_JSON.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Flipped {len(due)} solution gate(s) in {COURSE_JSON.relative_to(REPO)}.")

    if not args.push:
        print("(not pushed — pass --push to commit & deploy)")
        return 0

    slugs = ", ".join(o["slug"] for o in due)
    msg = (f"Release due øving solution(s) for Forelesning {lec}: {slugs}\n\n"
           "Auto-flip by build/release_due_solutions.py on the solution's Monday.\n\n"
           "Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>")
    subprocess.run(["git", "-C", str(REPO), "add", str(COURSE_JSON)], check=True)
    subprocess.run(["git", "-C", str(REPO), "commit", "-m", msg], check=True)
    subprocess.run(["git", "-C", str(REPO), "push", "origin", "main"], check=True)
    print("Committed and pushed to main — CI will rebuild the site.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
