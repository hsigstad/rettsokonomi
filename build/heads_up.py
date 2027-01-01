#!/usr/bin/env python3
"""Generate (and optionally post) the weekly "heads up before next lecture"
Canvas announcement for Rettsøkonomi.

Content is derived entirely from docs/course.json: for lecture L we *discuss*
the øving(er) whose `discuss == L` and go over the *solution* of the øving(er)
whose `solution == L`. Lecture number is computed from the Monday date
(first lecture 2026-08-17).

Usage:
    python build/heads_up.py                 # next Monday from today; print draft
    python build/heads_up.py --date 2026-09-07   # a specific Monday; print draft
    python build/heads_up.py --post          # ALSO post to Canvas (sign-off gate!)

Cadence: run on Wednesdays for the *following* Monday's lecture.
See docs/announcement_templates.md.
"""
import argparse
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Shared Canvas-announcement scaffolding lives in the meta `teach` repo (sibling
# of courses/<slug>): courses/rettsokonomi/build -> ../../../teach/teach/build.
sys.path.insert(0, os.path.join(HERE, "..", "..", "teach", "build"))
from canvas_announce import next_weekday, lecture_number, post_announcement, render_plain  # noqa: E402

COURSE_JSON = os.path.join(HERE, "docs", "course.json")
FIRST_LECTURE = dt.date(2026, 8, 17)   # Monday, lecture 1
LAST_LECTURE = dt.date(2026, 11, 16)   # Monday, lecture 14
COURSE_ID = 2284
SITE = "https://hsigstad.github.io/rettsokonomi/assessments"


def oving_link(o) -> str:
    return f'<a href="{SITE}/{o["slug"]}.html">Øving {o["n"]}</a>'


def join_links(ovinger) -> str:
    links = [oving_link(o) for o in ovinger]
    if len(links) <= 1:
        return "".join(links)
    return ", ".join(links[:-1]) + " og " + links[-1]


def build(monday: dt.date):
    course = json.load(open(COURSE_JSON))
    ov = course["ovinger"]
    L = lecture_number(monday, FIRST_LECTURE)
    discuss = [o for o in ov if o.get("discuss") == L]
    solution = [o for o in ov if o.get("solution") == L]
    if not discuss and not solution:
        return None  # nothing to announce this week

    title = "Til forelesningen mandag"
    if discuss:
        title += " — " + ", ".join(o["slug"] for o in discuss)

    paras = []
    if discuss:
        noun = "øvingen" if len(discuss) == 1 else "øvingene"
        paras.append(
            f"På mandag vil vi diskutere {join_links(discuss)}. "
            f"Ta en titt på {noun} før forelesningen."
        )
    if solution:
        den = "den" if len(solution) == 1 else "dem"
        paras.append(
            f"Vi går også gjennom løsningen på {join_links(solution)}. "
            f"Sørg for at du har forsøkt å løse {den} og skrevet ned ditt eget "
            f"svar først — ellers går du glipp av sjansen til å øve før eksamen."
        )
    paras.append("Vi sees!")
    message = "".join(f"<p>{p}</p>" for p in paras)
    return {"lecture": L, "title": title, "message": message}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", help="target Monday YYYY-MM-DD (default: next Monday)")
    ap.add_argument("--post", action="store_true", help="post to Canvas")
    a = ap.parse_args()
    monday = (dt.date.fromisoformat(a.date) if a.date
              else next_weekday(dt.date.today(), 0))   # 0 = Monday
    if monday > LAST_LECTURE or monday < FIRST_LECTURE:
        sys.exit(f"{monday} is outside the lecture term — nothing to post.")
    res = build(monday)
    if res is None:
        print(f"Lecture on {monday}: no øving to discuss or solve — no post.")
        return
    print(f"# Lecture {res['lecture']} — Monday {monday}")
    print(f"Title: {res['title']}\n")
    print(render_plain(res["message"]))
    if a.post:
        post_announcement(COURSE_ID, res["title"], res["message"], dry_run=False)
    else:
        print("\n(dry run — pass --post to publish)")


if __name__ == "__main__":
    main()
