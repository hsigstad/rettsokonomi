#!/usr/bin/env python3
"""
studentsite — shared builder for the per-course student-facing sites.

Source of truth lives in teach/build/; it is **vendored** into each course's
build/ dir (like teach/slides and teach/book) so each course's CI, which checks
out only that course repo, has it locally. Each course keeps a thin
build/build_site.py that constructs a Cfg and calls main()/assemble().

The builder assembles docs/course.json + reveal decks + book + syllabus + practice
sets + past exams into a static, unlisted (noindex) site served by GitHub Pages
from a gh-pages branch. Everything user-visible is data-driven (course.json) or a
label in Cfg.labels (English defaults → the English course's output is unchanged by the
extraction; a course passes Norwegian overrides).

Solution gating: solutions.mode == "by_date" emits a solution page only once its
session date has passed (relative to --as-of, default today); "explicit" gates on
each session's solution_released flag.
"""
import argparse
import datetime as _dt
import hashlib
import html
import json
import pathlib
import re
import shutil
import subprocess
import urllib.request


DEFAULT_LABELS = {
    "slides": "Slides",
    "slides_pending": "Available just before the lecture",  # tooltip on a time-gated deck chip
    "reading": "Reading",
    "chapter_abbr": "Ch.",                   # reading-chip prefix, e.g. "Ch. 12"
    "problem_set": "Problem set",           # fallback when a set has no label
    "solution": "Solution",
    "roadmap_heading": "Weekly roadmap",
    "roadmap_sub": "Each session links to its slides, reading, and problem set. {sol_help}",
    "sol_help_by_date": "Solutions appear once each session has passed.",
    "sol_help_explicit": "Solutions are released by the instructor.",
    "exam_heading": "Exam",
    "past_exams_empty": "Past exams will appear here.",
    "rubric": "Grading rubric",
    # Exams page (facts card, past-papers list, gated solution modal)
    "exam_fact_date": "Date",
    "exam_fact_time": "Time",
    "exam_fact_format": "Format",
    "exam_fact_aids": "Aids",
    "exam_hours": "hours",
    "exam_past_heading": "Past papers",
    "exam_do": "Do",
    "exam_skip": "Skip",
    "sol_link": "📝 Sensorveiledning (model solution)",
    "sol_warn_title": "Solve it yourself first",
    "sol_warn_body": ("The model solution is most useful after you have worked the "
                      "paper on your own. Reading it first makes the exam feel easy "
                      "but teaches little."),
    "sol_warn_cancel": "Not yet — take me back",
    "sol_warn_go": "Show solution",
    "ai_heading": "AI study tools",
    "ai_empty": "Study tools will be listed here.",
    "coming_soon": "coming soon",
    "back": "← Course home",
    "instructor_prefix": "Instructor: ",
    "last_updated": "Last updated",
    # Per-lecture reading page (slide image + transcript) — Feature 2.
    "transcript_chip": "Transcript",                     # roadmap chip → reading/lec<n>.html
    "video_chip": "Recording",                           # roadmap chip → Panopto recording (login-gated)
    "reading_title": "Lecture {n} — slides and transcript",
    "reading_title_deck": "{deck} — slides and transcript",   # per-deck reading page heading
    "reading_intro": "Each slide with what was said in the lecture underneath.",
    "reading_no_transcript": "(This slide has no narration.)",
}


class Cfg:
    """Per-course build config. Only `root` is required; the rest default to the
    the English course's layout so an unspecified field keeps the original behaviour."""
    def __init__(self, root, **kw):
        self.root = pathlib.Path(root)
        self.lang = kw.get("lang", "en")
        self.book = kw.get("book", True)   # False → no book.html, no reading/book chip
        self.gate_slides = kw.get("gate_slides", False)  # True → deck link+file withheld until its session date
        self.gate_assignments = kw.get("gate_assignments", False)  # True → øving link+page withheld until its session date
        self.slide_lead_days = kw.get("slide_lead_days", 0)  # publish a deck/øving this many days before its session
        self.question_lead_days = kw.get("question_lead_days", 0)  # a per-question øving link goes live this many days before its lecture
        self.slide_release = kw.get("slide_release")  # "HH:MM" local time on the session date when a deck goes live
        self.tz = kw.get("tz", "Europe/Oslo")         # timezone for slide_release (and other wall-clock gating)
        self.docs = kw.get("docs") or self.root / "docs"
        self.slides_src = kw.get("slides_src") or self.root / "slides" / "reveal"
        self.past_exams = kw.get("past_exams") or self.root / "exams" / "past_exams"
        self.problem_sets = kw.get("problem_sets") or self.root / "problem_sets"
        self.syllabus_src = kw.get("syllabus_src") or self.root / "syllabus" / "syllabus.org"
        self.book_html = kw.get("book_html") or self.root / "book" / "book-html.html"
        self.book_css = kw.get("book_css") or self.root / "book" / "style.css"
        self.legacy_book = kw.get("legacy_book", "https://hsigstad.github.io/book.html")
        self.legacy_book_css = kw.get("legacy_book_css", "https://hsigstad.github.io/book-style.css")
        self.past_exam_glob = kw.get("past_exam_glob", "exam20*.md")
        self.ps_href_prefix = kw.get("ps_href_prefix", "problem-sets/")
        self.ps_out_dir = kw.get("ps_out_dir", "problem-sets")
        # Open-access / hub visibility toggles. Defaults keep the full teaching hub;
        # a public book+slides build turns the hub pages off and makes the landing a
        # redirect to the book (landing="book_toc"). See build_site.py's PUBLIC gate.
        self.landing = kw.get("landing", "roadmap")
        self.show_exams = kw.get("show_exams", True)
        self.show_syllabus = kw.get("show_syllabus", True)
        self.show_assignments = kw.get("show_assignments", True)
        self.show_runbook = kw.get("show_runbook", True)
        # Lecture transcripts (Features 1 & 2). `transcripts_dir` holds the
        # slide-aligned markdown (one file per lecture, name matching
        # `transcript_glob` and carrying a `_lecNN_` token → session number).
        # `deck_pdfs` maps a deck stem → the root-relative slides PDF whose pages
        # the reading page renders (inverted from the course's DECK_PDFS map).
        self.transcripts_dir = kw.get("transcripts_dir")
        self.transcript_glob = kw.get("transcript_glob", "*_lec*.md")
        self.deck_pdfs = kw.get("deck_pdfs") or {}
        # Optional deck-stem → human title map for the per-deck reading page's
        # heading; course.json has no per-deck title, so unset stems fall back to
        # the capitalized deck stem (e.g. "intro" → "Intro").
        self.deck_titles = kw.get("deck_titles") or {}
        self.reading_dpi = kw.get("reading_dpi", 110)
        self.labels = {**DEFAULT_LABELS, **(kw.get("labels") or {})}
        # Base URL for a session's `video` field when it's a bare Panopto delivery id
        # (a full http(s) URL in the field is used as-is). Recordings are login-gated.
        self.panopto_base = kw.get("panopto_base") or \
            "https://your-panopto-host/Panopto/Pages/Viewer.aspx?id="


def esc(s):
    return html.escape(str(s), quote=True)


_MD_LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")


def linkify(s):
    """Escape S, but render inline `[text](href)` markdown links as anchors
    (text and href are still escaped). Lets data-driven strings (e.g. a tool
    description) carry cross-reference links — everything that points at another
    page on the site or the book should be a real hyperlink, not bare text."""
    s = str(s)
    out, last = [], 0
    for m in _MD_LINK.finditer(s):
        out.append(esc(s[last:m.start()]))
        out.append(f'<a href="{esc(m.group(2))}">{esc(m.group(1))}</a>')
        last = m.end()
    out.append(esc(s[last:]))
    return "".join(out)


def _long_date(iso):
    """'2026-12-17' -> '17 December 2026'."""
    d = _dt.date.fromisoformat(iso)
    return f"{d.day} {d:%B %Y}"


def logistics_meeting(course):
    """'Thursdays 12:00–13:45, Oslo C2-045' derived from logistics.meeting."""
    m = (course.get("logistics") or {}).get("meeting") or {}
    if not m:
        return course.get("course", {}).get("meeting", "")
    return f"{m['weekday']}s {m['start']}–{m['end']}, {m['room']}"


def logistics_term(course):
    """'20 August – 26 November 2026' derived from logistics.term."""
    t = (course.get("logistics") or {}).get("term") or {}
    if not t:
        return ""
    a = _dt.date.fromisoformat(t["first_session"])
    b = _dt.date.fromisoformat(t["last_session"])
    return f"{a.day} {a:%B} – {b.day} {b:%B %Y}"


def logistics_exam_when(course):
    """'Thursday 17 December 2026, 09:00–12:00' derived from logistics.exam."""
    e = (course.get("logistics") or {}).get("exam") or {}
    if not e:
        return ""
    d = _dt.date.fromisoformat(e["date"])
    return f"{d:%A} {_long_date(e['date'])}, {e['start']}–{e['end']}"


def load_course(cfg):
    with open(cfg.docs / "course.json", encoding="utf-8") as fh:
        course = json.load(fh)
    # logistics is the single source of truth for the year-varying meeting string
    # shown in the site header; derive it so course.json never duplicates it.
    if course.get("logistics"):
        course.setdefault("course", {})["meeting"] = logistics_meeting(course)
    return course


def solution_visible(sess, mode, today):
    sol = sess.get("solution")
    if not sol or not sol.get("href"):
        return False
    if mode == "explicit":
        return bool(sess.get("solution_released"))
    try:
        d = _dt.date.fromisoformat(sess["date"])
    except (KeyError, ValueError):
        return False
    return today >= d


def slide_visible(sess, today, lead_days=0):
    """A deck is published once today is within lead_days of its session date."""
    try:
        d = _dt.date.fromisoformat(sess["date"])
    except (KeyError, ValueError, TypeError):
        return True   # no usable date → do not gate
    return today >= (d - _dt.timedelta(days=lead_days))


def ps_question_visible(cfg, sess, today):
    """Whether an øving's QUESTIONS may be shown. With gate_assignments on they
    default to their session date (topic start), but a per-øving release date
    (`problem_set.release: "YYYY-MM-DD"`) unlocks them earlier — e.g. hand out a
    practice set before its lecture. Solutions are gated separately."""
    if not getattr(cfg, "gate_assignments", False):
        return True
    rel = (sess.get("problem_set") or {}).get("release")
    if rel:
        try:
            return today >= _dt.date.fromisoformat(rel)
        except (ValueError, TypeError):
            pass
    return slide_visible(sess, today, cfg.question_lead_days)


_NO_MONTHS = ["", "jan.", "feb.", "mars", "apr.", "mai", "juni",
              "juli", "aug.", "sep.", "okt.", "nov.", "des."]


def _fmt_date(iso, lang="no"):
    """ISO date → short human string (Norwegian for lang 'no', else e.g. '24 Aug 2026')."""
    try:
        d = _dt.date.fromisoformat(iso)
    except (TypeError, ValueError):
        return iso or ""
    if lang == "no":
        return f"{d.day}. {_NO_MONTHS[d.month]} {d.year}"
    return f"{d.day} {d.strftime('%b')} {d.year}"


def _question_title(cfg, slug):
    """A per-question øving's own #+TITLE (title only), cached. Single source of
    truth for the display title — the chip label and page header both read it."""
    cache = getattr(cfg, "_qtitle", None)
    if cache is None:
        cache = cfg._qtitle = {}
    if slug in cache:
        return cache[slug]
    for base in (cfg.problem_sets / "questions", cfg.problem_sets):
        p = base / f"{slug}.org"
        if p.exists():
            for line in p.read_text(encoding="utf-8").splitlines()[:12]:
                m = re.match(r"#\+TITLE:\s*(.*)", line, re.I)
                if m:
                    cache[slug] = m.group(1).strip()
                    return cache[slug]
    cache[slug] = slug
    return slug


def oving_entry(cfg, course, ov):
    """Normalize a manifest øving (from course.json `ovinger`) into a render/chip
    entry. `discuss`/`solution` are session numbers; the dates come from those
    sessions — the single source of truth. `n` numbers the chip ("Øving N: …")."""
    byn = {s.get("n"): s for s in course.get("sessions", [])}
    n = ov.get("n")
    slug = ov["slug"]
    title = _question_title(cfg, slug)
    return {
        "n": n, "slug": slug, "title": title,
        "label": f"Øving {n}: {title}" if n else title,
        "href": f"{cfg.ps_href_prefix}{slug}.html",
        "solution": f"{cfg.ps_href_prefix}{slug}_solution.html",
        "release": ov.get("release"),
        "solution_released": ov.get("solution_released", False),
        "discuss_date": (byn.get(ov.get("discuss")) or {}).get("date"),
        "solution_date": (byn.get(ov.get("solution")) or {}).get("date"),
        "slides": ov.get("slides"),   # optional root-relative deck href (e.g. "decks/oving1.html")
                                       # for the in-class discussion deck, linked on the question page
        "solution_slides": ov.get("solution_slides"),  # optional deck href for the SOLUTION
    }                                                  # walkthrough; linked on the (gated) solution page


def session_assignments(cfg, course, sess):
    """Normalized list of a session's øving entries. Merges manifest øvinger (the
    per-question `ovinger` list whose `discuss` == this session) with any legacy
    per-session `problem_sets` list or single `problem_set` + `solution`."""
    entries = [oving_entry(cfg, course, ov)
               for ov in course.get("ovinger", []) if ov.get("discuss") == sess.get("n")]
    plural = sess.get("problem_sets")
    if plural:
        entries += [{
            "label": e.get("label"), "href": e.get("href"),
            "release": e.get("release"), "solution": e.get("solution"),
            "solution_released": e.get("solution_released", False),
        } for e in plural]
    elif sess.get("problem_set"):
        ps = sess["problem_set"]
        sol = sess.get("solution") or {}
        entries.append({
            "label": ps.get("label"), "href": ps.get("href"),
            "release": ps.get("release"), "solution": sol.get("href"),
            "solution_released": sess.get("solution_released", False),
        })
    return entries


def _entry_q_visible(cfg, sess, entry, today):
    """Whether one øving entry's QUESTION link may resolve. Gated to the lecture
    (question_lead_days ahead) unless the entry carries an explicit `release`."""
    if not getattr(cfg, "gate_assignments", False):
        return True
    rel = entry.get("release")
    if rel:
        try:
            return today >= _dt.date.fromisoformat(rel)
        except (ValueError, TypeError):
            pass
    return slide_visible(sess, today, cfg.question_lead_days)


def _entry_sol_visible(cfg, sess, entry, mode, today):
    """Whether one øving entry's SOLUTION may be shown. `explicit` mode → the
    entry's own solution_released flag; `by_date` → on/after the øving's SOLUTION
    session date (entry['solution_date']) — the lecture where the solution is
    covered. Gate on solution_date, NOT `sess`: most callers pass the DISCUSS
    session, so keying on sess['date'] would reveal the solution a week early.
    Falls back to sess['date'] for legacy entries with no solution session."""
    if not entry.get("solution"):
        return False
    if mode == "explicit":
        return bool(entry.get("solution_released"))
    try:
        d = _dt.date.fromisoformat(entry.get("solution_date") or sess["date"])
    except (KeyError, ValueError, TypeError):
        return False
    return today >= d


def _withheld_solution_decks(cfg, course):
    """Solution-deck filenames to keep OUT of the public decks/ dir until their øving's
    solution is released. Solution decks carry the answer, so unlike lecture/discussion
    decks (public-by-URL, gated only at the link) they are TRULY gated — the file is
    withheld, mirroring the gated solution pages (see _entry_sol_visible)."""
    mode = (course.get("solutions") or {}).get("mode", "by_date")
    today = _now(cfg).date()
    byn = {s.get("n"): s for s in course.get("sessions", [])}
    out = set()
    for ov in course.get("ovinger", []):
        ss = ov.get("solution_slides")
        if not ss:
            continue
        entry = oving_entry(cfg, course, ov)
        sess = byn.get(ov.get("solution")) or {}
        if not _entry_sol_visible(cfg, sess, entry, mode, today):
            out.add(pathlib.Path(ss).name)
    return out


def _course_tz(cfg):
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(getattr(cfg, "tz", None) or "Europe/Oslo")
    except Exception:
        return _dt.timezone.utc


def _now(cfg):
    """Current tz-aware 'now' for wall-clock gating, cached on cfg. Set by main()
    (real now, or the --as-of date at 23:59); falls back to a live clock."""
    n = getattr(cfg, "_now", None)
    if n is None:
        n = _dt.datetime.now(_course_tz(cfg))
        cfg._now = n
    return n


def deck_file_visible(cfg, sess):
    """Whether a deck's LINK may be exposed on the site at build time (its roadmap
    "Lysbilder" chip and reading page). NOT the file: every deck .html is deployed
    regardless (see the copytree in build_site) so direct URLs never 404 — this
    gates only what the site links to. Gated by DATE (the daily CI rebuild exposes
    the link the lecture morning); the exact-minute reveal is handled client-side
    (see deck_release_dt). Ungated courses always return True."""
    if not cfg.gate_slides:
        return True
    if sess.get("publish_now"):
        return True   # force-deploy this session's deck(s) early for preview; the
                      # roadmap button stays date-gated (dashed until its release)
    try:
        d = _dt.date.fromisoformat(_deck_date(sess))
    except (KeyError, ValueError, TypeError):
        return True   # no usable date → do not gate
    return _now(cfg).date() >= (d - _dt.timedelta(days=cfg.slide_lead_days))


def deck_release_dt(cfg, sess):
    """The tz-aware instant a deck's button should become live, or None when the
    course sets no slide_release (then the file-visible date is release enough)."""
    rel = getattr(cfg, "slide_release", None)
    if not rel:
        return None
    try:
        d = _dt.date.fromisoformat(_deck_date(sess))
    except (KeyError, ValueError, TypeError):
        return None
    hh, mm = (int(x) for x in str(rel).split(":"))
    return _dt.datetime(d.year, d.month, d.day, hh, mm, tzinfo=_course_tz(cfg))


def _deck_date(sess):
    """Date basis for a session's slide gating: a per-session `slides_release`
    override (YYYY-MM-DD) when set — e.g. to unlock a deck on an earlier date
    than its own lecture, when a lecture is likely to reach the next deck — else
    the session's own date."""
    return sess.get("slides_release") or sess.get("date")


def deck_released(cfg, sess):
    """True once the release instant has passed (server-side check at build time)."""
    r = deck_release_dt(cfg, sess)
    return r is None or _now(cfg) >= r


def _slides_chip(cfg, sess, href, label):
    """A deck chip with the course's slide-release gating applied. Reused for a
    session's primary deck and any secondary decks (course.json 'slides_extra')."""
    if not (href and cfg.gate_slides):
        return chip(label, href, "chip chip-slides")
    if not deck_file_visible(cfg, sess):
        return chip(label, None, "chip chip-slides")            # file not up yet → dashed
    if deck_released(cfg, sess):
        return chip(label, href, "chip chip-slides")            # release passed → live
    # deployed but the release minute hasn't arrived: dashed chip the page's clock
    # flips to a live link at data-release (see RELEASE_JS).
    rel = deck_release_dt(cfg, sess)
    return (f'<span class="chip chip-slides chip-off" data-release="{esc(rel.isoformat())}"'
            f' data-href="{esc(href)}" data-label="{esc(label)}"'
            f' title="{esc(cfg.labels["slides_pending"])}">{esc(label)}</span>')


def _transcript_chip(cfg, sess, href):
    """A 'Transkript' chip → reading/<deckstem>.html for the given deck (`href`),
    where <deckstem> = Path(href).stem. Shown only when that deck has ANY transcript
    (its merged per-slide transcript has ≥1 non-null section) AND its slides are
    released — gated on the same instant as the deck chip (dashed until
    deck_file_visible; a client-side clock flips it to a live link at the slide-release
    minute, exactly like the slides chip). The OUTPUT unit is the deck: transcript
    accumulates across every recording that taught it. Called once per deck a session
    covers (primary `slides` + each `slides_extra`), so multi-deck sessions expose one
    transcript link per deck rather than only the primary."""
    if not href:
        return None
    stem = pathlib.Path(href).stem
    if not deck_has_transcript(cfg, stem):
        return None
    # Only offer the chip if its reading page will actually exist. The reading page is
    # built only when the deck has an exported slides PDF (cfg.deck_pdfs → published/
    # <stem>.pdf, an instructor-side slides_to_pdf.py artifact). Without the PDF the
    # reading page is skipped, so a chip linking to it would 404 — so suppress it.
    _pdf = (getattr(cfg, "deck_pdfs", None) or {}).get(stem)
    if not _pdf or not (cfg.root / str(_pdf)).is_file():
        return None
    label = cfg.labels["transcript_chip"]
    href = f"reading/{stem}.html"
    if not cfg.gate_slides:
        return chip(label, href, "chip chip-tx")
    if not deck_file_visible(cfg, sess):
        return None                                     # page not generated → no chip
    if deck_released(cfg, sess):
        return chip(label, href, "chip chip-tx")
    rel = deck_release_dt(cfg, sess)
    return (f'<span class="chip chip-tx chip-off" data-release="{esc(rel.isoformat())}"'
            f' data-href="{esc(href)}" data-label="{esc(label)}"'
            f' title="{esc(cfg.labels["slides_pending"])}">{esc(label)}</span>')


def _video_chip(cfg, sess):
    """An 'Opptak' chip → the lecture's Panopto recording, opened in a new tab.
    Shown only when the session has a `video` field (a full URL, or a bare Panopto
    delivery id resolved against cfg.panopto_base). The recording is login-gated,
    so the link resolves only for enrolled students; public visitors hit the login."""
    v = (sess.get("video") or "").strip()
    if not v:
        return None
    href = v if v.startswith(("http://", "https://")) else cfg.panopto_base + v
    label = cfg.labels["video_chip"]
    return (f'<a class="chip chip-video" href="{esc(href)}"'
            f' target="_blank" rel="noopener noreferrer">{esc(label)}</a>')


def fmt_date(iso):
    try:
        d = _dt.date.fromisoformat(iso)
    except (ValueError, TypeError):
        return iso or ""
    return d.strftime("%b %-d")


def chip(label, href, kind="chip", enabled=True):
    if href and enabled:
        return f'<a class="{kind}" href="{esc(href)}">{esc(label)}</a>'
    return f'<span class="{kind} chip-off" title="Coming soon">{esc(label)}</span>'


_CHAP_PREFIX_RE = re.compile(r"^(\d+)_")


def chapter_index(cfg):
    """Map a course.json chapter reference (the numeric file prefix, e.g. "12")
    to its book anchor + title by scanning the book org sources. Cached on cfg.
    Returns {} for courses with no numbered book sources (feature stays inert)."""
    idx = getattr(cfg, "_chap_index", None)
    if idx is not None:
        return idx
    idx = {}
    book_dir = (cfg.book_html.parent if getattr(cfg, "book_html", None)
                else cfg.root / "book")
    for sub in ("chapters", "foundations"):
        d = book_dir / sub
        if not d.is_dir():
            continue
        for f in sorted(d.glob("*.org")):
            m = _CHAP_PREFIX_RE.match(f.name)
            if not m:
                continue
            txt = f.read_text(encoding="utf-8", errors="ignore")
            cid = re.search(r":CUSTOM_ID:\s*(\S+)", txt)
            head = re.search(r"^\*\*\s+(.+?)\s*$", txt, re.M)
            idx[str(int(m.group(1)))] = {
                "anchor": cid.group(1) if cid else None,
                "title": head.group(1).strip() if head else "",
            }
    cfg._chap_index = idx
    return idx


def reading_chip(label, href, tooltip="", enabled=True):
    tip = tooltip or ("" if (href and enabled) else "Coming soon")
    t = f' title="{esc(tip)}"' if tip else ""
    if href and enabled:
        return f'<a class="chip chip-read" href="{esc(href)}"{t}>{esc(label)}</a>'
    return f'<span class="chip chip-read chip-off"{t}>{esc(label)}</span>'


def render_session(cfg, course, sess, mode, today):
    L = cfg.labels
    n = sess["n"]
    date = fmt_date(sess["date"])
    title = esc(sess["title"])
    chaps = sess.get("chapters") or []
    chips = []
    # Each deck a session covers gets its slide chip immediately followed by its own
    # transcript chip, so multi-deck sessions expose one transcript link per deck
    # (not just the primary). Single-deck sessions are unchanged: one slides + one tx.
    # Button text = the deck's own title-slide name (see _deck_title), never a generic
    # "Slides"; an explicit slides_extra label, then the file stem, are only fallbacks
    # when no <h1> is found. Sessions with no deck get no slides chip at all.
    _decks = []
    if sess.get("slides"):
        _decks.append((sess["slides"], None))
    _decks += [(ex.get("href"), ex.get("label")) for ex in sess.get("slides_extra", []) if ex.get("href")]
    # Respect the session's explicit presentation order (same as the run book), so the
    # roadmap lists decks in the sequence they were covered — not primary-deck-first.
    order = sess.get("deck_order")
    if order:
        _explicit_by_href = {h: lab for h, lab in _decks}
        _decks = [(h, _explicit_by_href.get(h)) for h in order]
    for _href, _explicit in _decks:
        _label = _deck_title(cfg, _href) or _explicit or pathlib.Path(_href).stem
        chips.append(_slides_chip(cfg, sess, _href, _label))
        _tx = _transcript_chip(cfg, sess, _href)
        if _tx:
            chips.append(_tx)
    v_chip = _video_chip(cfg, sess)
    if v_chip:
        chips.append(v_chip)
    if cfg.book and chaps:
        # one reading link per chapter covered, jumping straight to it in the book;
        # draft chapters (still placeholders in the book) show as dashed "coming soon".
        cidx = chapter_index(cfg)
        drafts = getattr(cfg, "_drafts", set())
        for c in chaps:
            info = cidx.get(str(c), {})
            anchor = info.get("anchor")
            is_draft = bool(anchor) and anchor in drafts
            href = f"book.html#{anchor}" if anchor else "book.html"
            # label by the chapter's own title (the book shows titles, not numbers,
            # and the file-prefix numbers in course.json don't match the book order),
            # falling back to "Ch. N" only if a title can't be read from the source.
            label = info.get("title") or f'{L["chapter_abbr"]} {c}'
            tip = "Coming soon" if is_draft else ""
            chips.append(reading_chip(label, href, tip, enabled=not is_draft))
    elif cfg.book and sess.get("reading"):
        chips.append(chip(L["reading"], "book.html", "chip chip-read"))
    # Optional pointer to the equivalent chapters in a physical textbook, for
    # students who read that instead. Rendered as a muted, non-link chip; inert
    # for courses whose sessions have no `reading_physical`.
    if sess.get("reading_physical"):
        tip = L.get("reading_physical_tip", "")
        lbl = L.get("reading_physical_label", "Textbook")
        t = f' title="{esc(tip)}"' if tip else ""
        chips.append(
            f'<span class="chip chip-read chip-off"{t}>'
            f'{esc(lbl)}: {esc(sess["reading_physical"])}</span>')
    for entry in session_assignments(cfg, course, sess):
        q_href = entry.get("href")
        if q_href and not _entry_q_visible(cfg, sess, entry, today):
            q_href = None   # not yet released → dashed "coming soon" chip
        chips.append(chip(entry.get("label") or L["problem_set"], q_href, "chip chip-ps"))
        if _entry_sol_visible(cfg, sess, entry, mode, today):
            chips.append(chip(L["solution"], entry["solution"], "chip chip-sol"))
    chips_html = "\n        ".join(chips)
    return f"""      <div class="session">
        <div class="s-num"><span class="s-n">{n}</span><span class="s-date">{esc(date)}</span></div>
        <div class="s-body">
          <div class="s-title">{title}</div>
          <div class="s-chips">
        {chips_html}
          </div>
        </div>
      </div>"""


def render_roadmap(cfg, course):
    mode = course.get("solutions", {}).get("mode", "by_date")
    today = render_roadmap._today
    cfg._drafts = set(((course.get("book") or {}).get("draft_chapters")) or [])
    blocks = course.get("blocks", {})
    out = []
    current_block = None
    for sess in course["sessions"]:
        b = sess.get("block")
        if b != current_block:
            current_block = b
            label = blocks.get(b, b or "")
            out.append(f'      <div class="block-head"><span class="block-tag">{esc(b)}</span>{esc(label)}</div>')
        out.append(render_session(cfg, course, sess, mode, today))
    return "\n".join(out)


def _deck_title(cfg, href):
    """A deck's own name: the text of the first <h1> on its title slide, read from
    slides_src/<stem>.html. Used as the run-book label so each deck reads as itself
    (e.g. "Tort Law: Strict Liability") rather than its lecture's broad session title
    (e.g. "Tort — liability rules, precaution, negligence vs. strict liability").
    Returns None if the href is empty, or the file or an <h1> is missing."""
    if not href:
        return None
    src = getattr(cfg, "slides_src", None)
    if not src:
        return None
    p = pathlib.Path(src) / (pathlib.Path(href).stem + ".html")
    if not p.is_file():
        return None
    try:
        txt = p.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return None
    m = re.search(r"<h1[^>]*>(.*?)</h1>", txt, re.S | re.I)
    if not m:
        return None
    inner = re.sub(r"<[^>]+>", "", m.group(1))        # strip any inline tags
    return html.unescape(" ".join(inner.split())) or None


def _session_decks(cfg, course, sess):
    """Ordered (label, href) deck list for a session's run book: primary deck, then
    slides_extra, then the øving discussion/solution decks tied to this session.
    Labels come from each deck's own title slide (see _deck_title), not the session
    title, so a deck reads as itself; explicit slides_extra labels still win."""
    out = []
    if sess.get("slides"):   # primary deck → its own title-slide name, not the session title
        label = _deck_title(cfg, sess["slides"]) or sess.get("title") or pathlib.Path(sess["slides"]).stem
        out.append((label, sess["slides"]))
    for e in sess.get("slides_extra", []):
        if e.get("href"):
            label = _deck_title(cfg, e["href"]) or e.get("label") or pathlib.Path(e["href"]).stem
            out.append((label, e["href"]))
    for ov in course.get("ovinger", []):
        n, title = ov.get("n"), _question_title(cfg, ov["slug"])
        if ov.get("discuss") == sess.get("n") and ov.get("slides"):
            out.append((f'Øving {n}: {title}', ov["slides"]))
        if ov.get("solution") == sess.get("n") and ov.get("solution_slides"):
            out.append((f'Øving {n}: {title} — løsning', ov["solution_slides"]))
    # Optional explicit running order for the run book: course.json session `deck_order`
    # = the deck hrefs in the sequence to present them. When set it fully replaces the
    # derived order (and can drop decks); labels are reused from the derived list.
    order = sess.get("deck_order")
    if order:
        labels = {href: lab for lab, href in out}
        out = [(labels.get(h, pathlib.Path(h).stem), h) for h in order]
    return out


def _transcript_last_slide(site_dir, href):
    """Belt-and-suspenders resume anchor from the transcript skill's committed record:
    the last slide the recorded lecture actually reached, read from the built
    decks/<stem>.transcript.json (one entry per section; html non-null = covered).
    Returns the 0-based section index of the last covered slide, or None (no transcript
    / no coverage). Persistent server-side, so it works even with no browser localStorage."""
    stem = pathlib.Path(href).stem
    p = pathlib.Path(site_dir) / "decks" / f"{stem}.transcript.json"
    if not p.is_file():
        return None
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None
    last = None
    for i, e in enumerate(data):
        if isinstance(e, dict) and e.get("html"):
            last = i
    return last


RUNBOOK_JS = """
<style>
.rb-sess{border:1px solid var(--line);background:var(--card);border-radius:12px;padding:4px 18px 12px;margin:1em 0}
.rb-sess h2{font-size:1.05rem;margin:.7em 0 .2em}
.rb-date{color:var(--muted);font-weight:400;font-size:.82rem;margin-left:.4em}
.rb-today{border-color:var(--accent);box-shadow:0 0 0 2px var(--accent)}
.rb-decks{margin:.2em 0}
.rb-resume{margin-left:.55em;font-size:.8rem;background:var(--accent);color:#fff;
  padding:1px 9px;border-radius:12px;text-decoration:none}
.rb-tr{margin-left:.4em;font-size:.78rem;color:var(--muted);text-decoration:none;
  border:1px solid var(--line);padding:0 8px;border-radius:12px}
.rb-none{color:var(--muted);list-style:none;margin-left:-1em}
</style>
<script>
(function(){
  var t=document.querySelector('.rb-today'); if(t) t.scrollIntoView({block:'center'});
  document.querySelectorAll('a.rb-deck').forEach(function(a){
    try{
      var path=new URL(a.getAttribute('href'),location.href).pathname;
      var h=localStorage.getItem('revealResume:'+path);
      if(h && h!=='#/' && h!=='#/0' && h!=='#/0/0'){
        var r=document.createElement('a');
        r.className='rb-resume'; r.href=a.getAttribute('href')+h; r.textContent='fortsett '+h;
        a.after(r);
      }
    }catch(e){}
  });
})();
</script>
"""


def render_runbook(cfg, course, site_dir, today):
    """Instructor kjøreplan (one page): every lecture with its decks in presentation
    order, today's highlighted. A per-deck 'fortsett' link is added client-side from
    localStorage (see transcript.js trackResume) so it jumps to where you stopped —
    per browser, only yours. Instructor-facing but on the (noindex) student site, so
    it is reachable from the lecture-room browser; linked only discreetly."""
    L = cfg.labels
    tstr = today.isoformat() if hasattr(today, "isoformat") else str(today)
    # Highlight the session to run next: today's lecture, else the nearest upcoming one
    # (so opening this the night before shows tomorrow's lecture), else the last session.
    sessions = course["sessions"]
    upcoming = [s for s in sessions if (s.get("date") or "") >= tstr]
    target_n = (upcoming[0] if upcoming else (sessions[-1] if sessions else {})).get("n")
    rows = []
    for sess in sessions:
        decks = _session_decks(cfg, course, sess)
        li = []
        for label, href in decks:
            tr = _transcript_last_slide(site_dir, href)
            tr_link = (
                f'<a class="rb-tr" href="{esc(href)}#/{tr}" '
                f'title="{esc(L.get("runbook_transcript_tip", "der forrige opptak nadde"))}">'
                f'{esc(L.get("runbook_transcript", "transkript"))} {tr + 1}</a>'
                if tr is not None else "")
            li.append(f'<li><a class="rb-deck" href="{esc(href)}">{esc(label)}</a>{tr_link}</li>')
        items = "".join(li) or f'<li class="rb-none">{esc(L.get("runbook_nodecks", "(ingen lysbilder)"))}</li>'
        cls = " rb-today" if sess.get("n") == target_n else ""
        rows.append(
            f'<section class="rb-sess{cls}" id="s{sess.get("n")}">'
            f'<h2>{esc(L.get("runbook_session", "Forelesning"))} {sess.get("n")} · '
            f'{esc(sess.get("title", ""))}'
            f'<span class="rb-date">{esc(_fmt_date(sess.get("date"), cfg.lang))}</span></h2>'
            f'<ol class="rb-decks">{items}</ol></section>'
        )
    title = L.get("runbook_heading", "Kjøreplan")
    body = f'<h1>{esc(title)}</h1>\n' + "\n".join(rows) + RUNBOOK_JS
    (site_dir / "kjoreplan.html").write_text(
        EXAM_SHELL.format(lang=esc(cfg.lang), title=esc(title), body=body,
                          back=esc(cfg.labels["back"]), home="index.html"),
        encoding="utf-8")
    print("  · kjoreplan.html ← instructor run book")


def render_quicklinks(course):
    cells = []
    for q in course.get("quicklinks", []):
        cells.append(
            f'<a class="ql" href="{esc(q["href"])}">'
            f'<span class="ql-label">{esc(q["label"])}</span>'
            f'<span class="ql-desc">{esc(q.get("desc",""))}</span></a>'
        )
    return "\n      ".join(cells)


def _exams_body(cfg, course):
    """Body of the standalone exams.html page: a facts card + a compact
    do/skip list of past papers (each linking to its rendered paper)."""
    L = cfg.labels
    ex = course.get("exam") or {}
    lg = (course.get("logistics") or {}).get("exam") or {}

    _NB_MONTHS = ["januar", "februar", "mars", "april", "mai", "juni", "juli",
                  "august", "september", "oktober", "november", "desember"]
    facts = []
    if lg.get("date"):
        try:
            d = _dt.date.fromisoformat(lg["date"])
            datestr = (f"{d.day}. {_NB_MONTHS[d.month - 1]} {d.year}"
                       if cfg.lang == "no" else f"{d.day} {d:%B %Y}")
        except ValueError:
            datestr = lg["date"]
        facts.append((L["exam_fact_date"], datestr))
    if lg.get("start") and lg.get("end"):
        dur = lg.get("duration_hours")
        facts.append((L["exam_fact_time"], f'{lg["start"]}–{lg["end"]}'
                      + (f' ({dur} {L["exam_hours"]})' if dur else "")))
    # form_display is a complete, ready-to-show string; the raw `form` gets the
    # tool appended. Never both.
    if lg.get("form_display"):
        fmt = lg["form_display"]
    else:
        fmt = lg.get("form") or ex.get("format")
        if fmt and lg.get("tool"):
            fmt += f' ({lg["tool"]})'
    if fmt:
        facts.append((L["exam_fact_format"], fmt))
    if lg.get("aids"):
        facts.append((L["exam_fact_aids"], lg["aids"]))
    facts_html = "".join(
        f'<div class="fact"><span class="fact-k">{esc(k)}</span>'
        f'<span class="fact-v">{esc(v)}</span></div>' for k, v in facts)
    facts_block = f'<div class="exam-facts">{facts_html}</div>' if facts_html else ""

    def pe_row(p):
        bits = []
        if p.get("do"):
            bits.append(f'<b>{esc(L["exam_do"])}</b> {esc(p["do"])}')
        if p.get("skip"):
            bits.append(f'<b>{esc(L["exam_skip"])}</b> {esc(p["skip"])}')
        note = " · ".join(bits) if bits else esc(p.get("note", ""))
        note_html = f' <span class="pe-note">{note}</span>' if note else ""
        return (f'<div class="pe-row"><a class="chip" href="{esc(p["href"])}">'
                f'{esc(p["label"])}</a>{note_html}</div>')

    past = ex.get("past_exams") or []
    rows = "".join(pe_row(p) for p in past) or \
        f'<span class="muted">{esc(L["past_exams_empty"])}</span>'
    caveat = (f'<p class="exam-caveat">{esc(ex["caveat"])}</p>'
              if ex.get("caveat") else "")
    return (f'<h1>{esc(L["exam_heading"])}</h1>\n{facts_block}\n'
            f'<h2>{esc(L["exam_past_heading"])}</h2>\n{caveat}\n'
            f'<div class="past-exams">{rows}</div>')


def render_exams_page(cfg, site_dir, course):
    """Write the standalone exams.html at the site root."""
    (site_dir / "exams.html").write_text(
        EXAM_SHELL.format(lang=esc(cfg.lang), title=esc(cfg.labels["exam_heading"]),
                          body=_exams_body(cfg, course),
                          back=esc(cfg.labels["back"]), home="index.html"),
        encoding="utf-8")


def _ps_release_map(course):
    """Map a problem set's code (e.g. 'PS1') to its release info taken from the
    sessions: the question href (None until released) and the session it sits on."""
    m = {}
    for s in course.get("sessions", []):
        ps = s.get("problem_set")
        if not ps:
            continue
        label = ps.get("label", "")
        code = (label.split("—")[0].strip() if "—" in label else label.strip())
        if code:
            m[code] = {"href": ps.get("href"), "session_n": s.get("n"), "date": s.get("date")}
    return m


def _problem_sets_index_body(cfg, course, today):
    """Body of the standalone problem-sets index: an intro (rules + how to hand in)
    plus one row per graded assignment, each showing its deadline and either a link
    to the released questions or an 'opens around Session N' note. Single-sourced
    from course.json `coursework.assignments` + the sessions' problem_set entries."""
    pg = course.get("problem_sets_page") or {}
    heading = pg.get("heading", "Problem Sets")
    intro = pg.get("intro", "")
    dl_label = pg.get("deadline_label", "Deadline")
    pending_label = pg.get("pending_label", "Opens around Session")
    submit_label = pg.get("submit_label", "Submit on Canvas →")
    canvas_base = (course.get("canvas_base") or "").rstrip("/")
    rel = _ps_release_map(course)
    rows = []
    for a in (course.get("coursework") or {}).get("assignments", []):
        code = a.get("short") or a.get("code") or ""
        info = rel.get(a.get("code")) or rel.get(code) or {}
        # An assignment may carry its own href (e.g. an open assignment, tied to no
        # single session); otherwise fall back to the session release map.
        href = a.get("href") or info.get("href")
        bits = []
        if a.get("topic"):
            bits.append(f'<b>{esc(a["topic"])}</b>')
        if a.get("deadline"):
            bits.append(f'{esc(dl_label)}: {esc(_fmt_deadline(a["deadline"]))}')
        if href:
            chip = f'<a class="chip" href="{esc(href)}">{esc(code)}</a>'
            # direct link straight to the Canvas assignment (works even when the
            # Assignments nav tab is hidden) — only for released sets.
            if canvas_base and a.get("canvas_id"):
                bits.append(f'<a class="ps-submit-link" href="{esc(canvas_base)}/assignments/{esc(str(a["canvas_id"]))}">{esc(submit_label)}</a>')
        else:
            chip = f'<span class="chip chip-off">{esc(code)}</span>'
            sn = info.get("session_n")
            if sn:
                d = _fmt_date(info.get("date"), cfg.lang) if info.get("date") else ""
                bits.append(f'{esc(pending_label)} {sn}' + (f' ({esc(d)})' if d else ""))
        note = " · ".join(bits)
        rows.append(f'<div class="pe-row">{chip} <span class="pe-note">{note}</span></div>')
    body_rows = "\n".join(rows) or '<span class="muted">—</span>'
    intro_html = f'<p class="ps-intro">{intro}</p>' if intro else ""
    return f'<h1>{esc(heading)}</h1>\n{intro_html}\n<div class="past-exams">{body_rows}</div>'


def render_problem_sets_index(cfg, site_dir, course, today):
    """Write the standalone problem-sets.html index at the site root. Opt-in: only
    rendered when course.json defines `problem_sets_page` (so courses without it are
    unaffected). Returns True if written."""
    pg = course.get("problem_sets_page")
    if not pg:
        return False
    (site_dir / "problem-sets.html").write_text(
        EXAM_SHELL.format(lang=esc(cfg.lang), title=esc(pg.get("heading", "Problem Sets")),
                          body=_problem_sets_index_body(cfg, course, today),
                          back=esc(cfg.labels["back"]), home="index.html"),
        encoding="utf-8")
    return True


def _ovinger_body(cfg, course, today):
    """Body of the standalone eksamensøvinger overview (ovinger.html): an intro plus
    one row per øving — a chip linking to the released question (dashed/off until it
    opens), the discussion date, and either a link to the example answer once it is
    released or the date it will be. Single-sourced from course.json `ovinger` +
    the sessions those øvinger point at."""
    L = cfg.labels
    mode = (course.get("solutions") or {}).get("mode", "by_date")
    byn = {s.get("n"): s for s in course.get("sessions", [])}
    rows = []
    for ov in course.get("ovinger", []):
        entry = oving_entry(cfg, course, ov)
        disc = byn.get(ov.get("discuss")) or {}
        q_ok = _entry_q_visible(cfg, disc, entry, today)
        sol_ok = bool(entry.get("solution")) and _entry_sol_visible(cfg, disc, entry, mode, today)
        label = entry.get("label") or entry.get("title") or entry.get("slug")
        if q_ok:
            chip = f'<a class="chip" href="{esc(entry["href"])}">{esc(label)}</a>'
        else:
            chip = f'<span class="chip chip-off">{esc(label)}</span>'
        bits = []
        dd = _fmt_date(entry.get("discuss_date"), cfg.lang)
        sd = _fmt_date(entry.get("solution_date"), cfg.lang)
        if dd:
            bits.append(f'{esc(L.get("oving_discussed", "Discussed"))}: <b>{esc(dd)}</b>')
        if sol_ok:
            bits.append(f'<a class="chip chip-sol" href="{esc(entry["solution"])}">'
                        f'{esc(L.get("solution", "Solution"))}</a>')
        elif sd:
            bits.append(f'{esc(L.get("oving_solution_on", "Example answer"))}: <b>{esc(sd)}</b>')
        elif not q_ok:
            bits.append(esc(L.get("oving_pending", "Coming")))
        note = " · ".join(bits)
        note_html = f' <span class="pe-note">{note}</span>' if note else ""
        rows.append(f'<div class="pe-row">{chip}{note_html}</div>')
    body_rows = "\n".join(rows) or \
        f'<span class="muted">{esc(L.get("ovinger_empty", ""))}</span>'
    intro = L.get("ovinger_intro", "")
    intro_html = f'<p class="ps-intro">{esc(intro)}</p>' if intro else ""
    return (f'<h1>{esc(L.get("ovinger_heading", "Eksamensøvinger"))}</h1>\n'
            f'{intro_html}\n<div class="past-exams">{body_rows}</div>')


def render_ovinger(cfg, site_dir, course, today):
    """Write the standalone eksamensøvinger overview (ovinger.html) at the site root.
    Opt-in: only rendered when course.json defines an `ovinger` list (so courses
    without it are unaffected). Returns True if written."""
    if not course.get("ovinger"):
        return False
    (site_dir / "ovinger.html").write_text(
        EXAM_SHELL.format(lang=esc(cfg.lang),
                          title=esc(cfg.labels.get("ovinger_heading", "Eksamensøvinger")),
                          body=_ovinger_body(cfg, course, today),
                          back=esc(cfg.labels["back"]), home="index.html"),
        encoding="utf-8")
    return True


def render_ai(cfg, course):
    L = cfg.labels
    tools = course.get("ai_tools") or []
    rows = "".join(
        f'<li><b>{esc(t["label"])}</b> — {linkify(t.get("desc",""))}'
        + (f' <a class="chip" href="{esc(t["href"])}">open</a>' if t.get("href") else f' <span class="chip chip-off">{esc(L["coming_soon"])}</span>')
        + "</li>"
        for t in tools
    ) or f'<li class="muted">{esc(L["ai_empty"])}</li>'
    return f"""    <section id="ai" class="panel">
      <h2>{esc(L["ai_heading"])}</h2>
      <ul class="ai-list">{rows}</ul>
    </section>"""


PAGE = """<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="robots" content="noindex, nofollow">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{code} · {title}</title>
<style>
:root{{ --bg:#f4f4f2; --fg:#1a1a1a; --muted:#5c6070; --accent:#12508f; --accent2:#0f9d78;
  --line:#e3e5ea; --card:#fff; }}
*{{ box-sizing:border-box; }}
html{{ scroll-behavior:smooth; }}
body{{ margin:0; background:var(--bg); color:var(--fg);
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
  line-height:1.45; }}
a{{ color:var(--accent); text-decoration:none; }}
a:hover{{ text-decoration:underline; }}
.wrap{{ max-width:920px; margin:0 auto; padding:0 20px 80px; }}
.muted{{ color:var(--muted); }}

header.hero{{ padding:44px 0 26px; border-bottom:1px solid var(--line); margin-bottom:26px; }}
.course-code{{ color:var(--accent); font-weight:700; letter-spacing:.12em; text-transform:uppercase; font-size:.8rem; }}
h1{{ font-size:2rem; font-weight:750; letter-spacing:-.01em; line-height:1.12; margin:.25em 0 .15em; }}
.hero .tagline{{ font-size:1.05rem; color:var(--muted); max-width:640px; margin:.4em 0 1em; }}
.meta{{ display:flex; flex-wrap:wrap; gap:6px 22px; font-size:.86rem; color:var(--muted); }}
.meta b{{ color:var(--fg); font-weight:600; }}
.accentbar{{ height:6px; width:120px; background:var(--accent); border-radius:4px; margin:0 0 20px; }}

.quicklinks{{ display:grid; grid-template-columns:repeat(4,1fr); gap:12px; margin:0 0 34px; }}
.ql{{ display:flex; flex-direction:column; gap:3px; background:var(--card); border:1px solid var(--line);
  border-radius:14px; padding:14px 15px; }}
.ql:hover{{ border-color:var(--accent); text-decoration:none; }}
.ql-label{{ font-weight:700; color:var(--fg); }}
.ql-desc{{ font-size:.78rem; color:var(--muted); }}

h2{{ font-size:1.25rem; font-weight:750; margin:34px 0 6px; }}
.section-sub{{ color:var(--muted); font-size:.9rem; margin:0 0 16px; }}

.block-head{{ display:flex; align-items:center; gap:10px; margin:26px 0 10px; font-weight:700; color:var(--muted);
  font-size:.82rem; letter-spacing:.06em; text-transform:uppercase; }}
.block-tag{{ display:inline-grid; place-items:center; width:22px; height:22px; border-radius:6px;
  background:var(--accent); color:#fff; font-size:.72rem; }}

.session{{ display:grid; grid-template-columns:64px 1fr; gap:16px; padding:14px 0; border-top:1px solid var(--line); }}
.session:hover{{ background:color-mix(in srgb,var(--accent) 3%, transparent); }}
.s-num{{ display:flex; flex-direction:column; align-items:center; padding-top:2px; }}
.s-n{{ display:grid; place-items:center; width:32px; height:32px; border-radius:9px; background:var(--card);
  border:1px solid var(--line); font-weight:700; }}
.s-date{{ font-size:.72rem; color:var(--muted); margin-top:5px; }}
.s-title{{ font-weight:600; }}
.chapmark{{ font-size:.7rem; color:var(--muted); border:1px solid var(--line); border-radius:20px;
  padding:1px 8px; margin-left:6px; white-space:nowrap; }}
.s-chips{{ display:flex; flex-wrap:wrap; gap:8px; margin-top:9px; }}
.chip{{ font-size:.76rem; font-weight:600; padding:4px 11px; border-radius:20px; border:1px solid var(--line);
  background:var(--card); color:var(--accent); }}
a.chip:hover{{ border-color:var(--accent); text-decoration:none; }}
.chip-slides{{ color:#fff; background:var(--accent); border-color:var(--accent); }}
.chip-tx{{ color:var(--accent); border-color:color-mix(in srgb, var(--accent) 45%, var(--line)); }}
.chip-tx::before{{ content:"\\1F4DD\\00A0"; }}
.chip-video{{ color:var(--accent); border-color:color-mix(in srgb, var(--accent) 45%, var(--line)); }}
.chip-video::before{{ content:"\\25B6\\00A0"; }}
.chip-sol{{ color:#fff; background:var(--accent2); border-color:var(--accent2); }}
.chip-read{{ color:var(--accent2); border-color:color-mix(in srgb, var(--accent2) 45%, var(--line)); }}
.chip-read::before{{ content:"\\1F4D6\\00A0"; }}
.chip-off{{ color:var(--muted); background:transparent; border-style:dashed; cursor:default; }}
.chip-read.chip-off::before{{ opacity:.55; }}

.panel{{ background:var(--card); border:1px solid var(--line); border-radius:16px; padding:20px 22px; margin:18px 0; }}
.exam-caveat{{ margin:12px 0; font-size:.9rem; line-height:1.5; border-left:3px solid var(--accent2);
  background:color-mix(in srgb, var(--accent2) 7%, transparent); padding:11px 15px; border-radius:0 8px 8px 0; }}
.past-exams{{ margin-top:12px; display:flex; flex-direction:column; gap:10px; }}
.pe-row{{ display:flex; flex-wrap:wrap; align-items:baseline; gap:8px; }}
.pe-note{{ font-size:.82rem; color:var(--muted); line-height:1.45; flex:1; min-width:12em; }}
.ai-list{{ margin:.4em 0 0; padding-left:1.1em; }}
.ai-list li{{ margin:.5em 0; }}

.canvas-note{{ background:color-mix(in srgb,var(--accent) 6%, var(--card)); border:1px solid var(--line);
  border-left:5px solid var(--accent); border-radius:0 12px 12px 0; padding:14px 18px; font-size:.9rem; margin:30px 0 0; }}
footer{{ margin-top:40px; padding-top:18px; border-top:1px solid var(--line); font-size:.8rem; color:var(--muted);
  display:flex; justify-content:space-between; flex-wrap:wrap; gap:10px; }}
.rb-link{{ color:var(--muted); text-decoration:none; }}

@media (max-width:640px){{
  .quicklinks{{ grid-template-columns:repeat(2,1fr); }}
  h1{{ font-size:1.6rem; }}
}}
@media (prefers-color-scheme:dark){{
  :root{{ --bg:#15171c; --fg:#eef0f4; --muted:#9aa0b0; --accent:#5aa0e0; --accent2:#3fc59b;
    --line:#2a2e38; --card:#1c1f26; }}
}}
</style>
</head>
<body>
<div class="wrap">
  <header class="hero">
    <div class="course-code">{code} · {semester}</div>
    <h1>{title}</h1>
    <p class="tagline">{tagline}</p>
    <div class="meta">
      <span><b>{credits}</b></span>
      <span>{program}</span>
      <span>{meeting}</span>
      <span>{instructor_prefix}<b>{instructor}</b></span>
    </div>
  </header>

  <div class="quicklinks">
      {quicklinks}
  </div>

  <h2 id="roadmap">{roadmap_heading}</h2>
  <p class="section-sub">{roadmap_sub}</p>
  <div class="accentbar"></div>
{roadmap}

{exam}

{ai}

  <div class="canvas-note">{canvas_note}</div>

  <footer>
    <span>{code} — {program}</span>
    <span>{last_updated} {built} · <a href="kjoreplan.html" class="rb-link">{runbook_link}</a></span>
  </footer>
</div>
{release_js}
</body>
</html>
"""


RELEASE_JS = """  <script>
  // Time-gated deck buttons: a dashed .chip-slides[data-release] becomes a live
  // link the moment the visitor's clock passes data-release (ISO with offset).
  // Re-checks periodically so a page left open flips at release time, no reload.
  (function () {
    function refresh() {
      var now = Date.now();
      document.querySelectorAll('span.chip[data-release]').forEach(function (el) {
        var t = Date.parse(el.getAttribute('data-release'));
        if (isNaN(t) || now < t) return;
        var a = document.createElement('a');
        // keep the chip's own kind (chip-slides / chip-tx …), drop the dashed-off state
        a.className = el.className.replace(/\\bchip-off\\b/, '').replace(/\\s+/g, ' ').trim();
        a.href = el.getAttribute('data-href');
        a.textContent = el.getAttribute('data-label') || el.textContent;
        el.replaceWith(a);
      });
    }
    refresh();
    setInterval(refresh, 30000);
  })();
  </script>"""


# ---------------------------------------------------------------------------
# Minimal markdown -> HTML (headings, bold/italic, ordered/unordered lists,
# paragraphs). Deliberately tiny and dependency-free so local builds == CI.
# ---------------------------------------------------------------------------
def _inline(text):
    text = esc(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<em>\1</em>", text)
    return text


_UNWRAP_BLOCK = re.compile(r"^(#{1,4}\s|[-*]\s|\d+\.\s|>|`?\[[^\]]+\]`?$)")


def _unwrap(md):
    """Join hard-wrapped continuation lines so an inline span (**bold**, *em*,
    [text](url)) or a list item that straddles a physical line break stays whole.
    Transcript markdown is hard-wrapped, so the per-line renderer would otherwise
    leave a dangling literal `**` when a bold span opens on one line and closes on
    the next. A blank line, heading, list marker, blockquote or standalone
    `[marker]` starts a new logical line; any other non-blank line continues the
    previous paragraph/list item — unless that previous line is a heading."""
    logical = []
    for raw in md.splitlines():
        line = raw.rstrip()
        s = line.strip()
        if (not s or _UNWRAP_BLOCK.match(s) or not logical
                or logical[-1] == "" or logical[-1].lstrip().startswith("#")):
            logical.append(line if s else "")
        else:
            logical[-1] = logical[-1].rstrip() + " " + s
    return "\n".join(logical)


def md_to_html_body(md):
    md = _unwrap(md)
    out, para, list_type, list_items = [], [], None, []

    def flush_para():
        if para:
            # Inline formatting on the JOINED paragraph, not per line: transcript
            # markdown is hard-wrapped, so a **bold**/*italic*/[link] span often
            # straddles a line break — matching per line would leave literal ** in.
            out.append("<p>" + _inline(" ".join(para)) + "</p>")
            para.clear()

    def flush_list():
        nonlocal list_type
        if list_items:
            tag = list_type
            out.append(f"<{tag}>" + "".join(f"<li>{it}</li>" for it in list_items) + f"</{tag}>")
            list_items.clear()
        list_type = None

    for raw in md.splitlines():
        line = raw.rstrip()
        if not line.strip():
            flush_para(); flush_list(); continue
        h = re.match(r"^(#{1,4})\s+(.*)$", line)
        if h:
            flush_para(); flush_list()
            lvl = len(h.group(1))
            out.append(f"<h{lvl}>{_inline(h.group(2))}</h{lvl}>"); continue
        ol = re.match(r"^\d+\.\s+(.*)$", line)
        ul = re.match(r"^[-*]\s+(.*)$", line)
        if ol or ul:
            flush_para()
            want = "ol" if ol else "ul"
            if list_type and list_type != want:
                flush_list()
            list_type = want
            list_items.append(_inline((ol or ul).group(1))); continue
        flush_list()
        para.append(line)  # raw; _inline applied to the joined paragraph in flush_para
    flush_para(); flush_list()
    return "\n".join(out)


EXAM_SHELL = """<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8">
<meta name="robots" content="noindex, nofollow">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
:root{{ --bg:#f4f4f2; --fg:#1a1a1a; --muted:#5c6070; --accent:#12508f; --line:#e3e5ea; --card:#fff; }}
@media (prefers-color-scheme:dark){{ :root{{ --bg:#15171c; --fg:#eef0f4; --muted:#9aa0b0; --accent:#5aa0e0; --line:#2a2e38; --card:#1c1f26; }} }}
html{{ scroll-behavior:smooth; }}
body{{ margin:0; background:var(--bg); color:var(--fg);
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif; line-height:1.5; }}
.wrap{{ max-width:760px; margin:0 auto; padding:30px 20px 80px; }}
a{{ color:var(--accent); }}
.back{{ font-size:.85rem; }}
h1{{ font-size:1.5rem; margin:.4em 0; }} h2{{ font-size:1.15rem; margin-top:1.4em; }}
strong{{ color:var(--accent); }}
ol,ul{{ padding-left:1.3em; }} li{{ margin:.4em 0; }}
hr{{ border:none; border-top:1px solid var(--line); margin:1.5em 0; }}
table{{ border-collapse:collapse; margin:1em 0 1.6em; width:100%; font-size:.95rem; }}
th,td{{ border:1px solid var(--line); padding:7px 11px; text-align:left; vertical-align:top; }}
thead th{{ background:var(--card); }}
.exam-facts{{ display:grid; gap:8px; margin:1em 0 1.6em; }}
.fact{{ display:flex; gap:12px; align-items:baseline; padding:11px 13px;
  background:var(--card); border:1px solid var(--line); border-radius:10px; }}
.fact-k{{ flex:0 0 74px; color:var(--muted); font-size:.72rem; font-weight:700;
  text-transform:uppercase; letter-spacing:.05em; }}
.fact-v{{ flex:1; }}
.past-exams{{ margin-top:.6em; }}
.pe-row{{ display:flex; gap:10px; align-items:baseline; margin:.7em 0; }}
.pe-note{{ color:var(--muted); font-size:.92rem; }}
.pe-note b{{ color:var(--fg); font-weight:600; }}
.chip{{ flex:0 0 auto; display:inline-block; background:var(--accent); color:#fff;
  padding:3px 11px; border-radius:20px; font-size:.82rem; font-weight:600; text-decoration:none; }}
.exam-caveat{{ color:var(--muted); font-size:.92rem; border-left:3px solid var(--line);
  padding-left:12px; margin:.4em 0 1em; }}
.ps-submit{{ display:flex; align-items:center; gap:8px 14px; flex-wrap:wrap;
  background:color-mix(in srgb, var(--accent) 7%, var(--card)); border:1px solid var(--line);
  border-left:4px solid var(--accent); border-radius:0 10px 10px 0; padding:10px 15px; margin:.3em 0 1.6em; font-size:.95rem; }}
.ps-submit-btn{{ padding:5px 13px; }}
.ps-submit-btn:hover{{ text-decoration:none; opacity:.92; }}
.ps-submit-meta{{ font-size:.9rem; color:var(--muted); }}
.chip-off{{ background:var(--muted); }}
.chip-sol{{ background:#2e7d32; }}
.oving-solution-link{{ margin:.2em 0 1.4em; }}
.ps-intro{{ font-size:.95rem; margin:.2em 0 1.6em; }}
.ps-submit-link{{ font-weight:600; white-space:nowrap; }}
.ps-guide-link{{ font-size:.85rem; margin:.4em 0 1.3em; }}
#how-to-answer{{ scroll-margin-top:16px; }}
.oving-meta{{ color:var(--muted); font-size:.9rem; margin:.1em 0 1.5em; }}
.oving-meta b{{ color:var(--fg); font-weight:600; }}
.oving-guide{{ background:var(--card); border:1px solid var(--line); border-radius:12px;
  padding:6px 20px 14px; margin:2.4em 0 0; font-size:.9rem; color:var(--muted); }}
.oving-guide p{{ margin:.7em 0 .3em; }}
.oving-guide h2{{ font-size:1rem; margin:.9em 0 .3em; }}
.oving-guide ol{{ margin:.3em 0 0; }}
</style></head>
<body><div class="wrap"><p class="back"><a href="{home}">{back}</a></p>
{body}
</div></body></html>
"""


def _solution_gate(cfg, sol_href):
    """Solution link on an exam page, gated by a warning modal (custom, not a
    native confirm) so students commit to attempting the paper first."""
    L = cfg.labels
    return f"""
<hr>
<p><a href="{esc(sol_href)}" class="sol-link" onclick="return _solGate(event,this)">{esc(L["sol_link"])}</a></p>
<div class="sol-modal" id="_solModal" role="dialog" aria-modal="true" aria-labelledby="_solTitle" hidden>
  <div class="sol-modal-card">
    <h2 id="_solTitle">{esc(L["sol_warn_title"])}</h2>
    <p>{esc(L["sol_warn_body"])}</p>
    <div class="sol-modal-actions">
      <button type="button" class="sol-btn-cancel" onclick="_solClose()">{esc(L["sol_warn_cancel"])}</button>
      <a class="sol-btn-go" id="_solGo" href="#">{esc(L["sol_warn_go"])}</a>
    </div>
  </div>
</div>
<style>
.sol-modal{{position:fixed;inset:0;z-index:5000;display:flex;align-items:center;
  justify-content:center;padding:20px;background:rgba(0,0,0,.5)}}
.sol-modal[hidden]{{display:none}}
.sol-modal-card{{background:var(--card);color:var(--fg);max-width:400px;width:100%;
  border-radius:14px;padding:22px 22px 18px;box-shadow:0 12px 40px rgba(0,0,0,.35)}}
.sol-modal-card h2{{margin:0 0 .5em;font-size:1.15rem}}
.sol-modal-actions{{display:flex;flex-direction:column;gap:9px;margin-top:16px}}
.sol-modal-actions .sol-btn-go{{background:var(--accent);color:#fff;text-align:center;
  padding:11px;border-radius:9px;font-weight:600;text-decoration:none}}
.sol-modal-actions .sol-btn-cancel{{background:transparent;border:1px solid var(--line);
  color:var(--fg);padding:11px;border-radius:9px;font:inherit;font-weight:600;cursor:pointer}}
</style>
<script>
function _solGate(e,a){{e.preventDefault();var m=document.getElementById('_solModal');
  document.getElementById('_solGo').href=a.getAttribute('href');m.hidden=false;return false;}}
function _solClose(){{document.getElementById('_solModal').hidden=true;}}
document.getElementById('_solModal').addEventListener('click',function(e){{if(e.target===this)_solClose();}});
</script>"""


def render_past_exams(cfg, site_dir):
    """Render past-exam markdown into site_dir/exams/. Each paper's model solution
    (a sibling *_solution.md) is published alongside and linked from the paper via
    a warning-gated link."""
    dst = site_dir / "exams"
    made = []
    dst.mkdir(parents=True, exist_ok=True)

    for md_path in sorted(cfg.past_exams.glob(cfg.past_exam_glob)):
        if md_path.stem.endswith("_solution"):
            continue  # solutions are rendered on demand for their paper, below
        md = md_path.read_text(encoding="utf-8")
        title = md.splitlines()[0].lstrip("# ").strip() if md.strip() else md_path.stem
        body = md_to_html_body(md)

        sol_md = md_path.with_name(f"{md_path.stem}_solution.md")
        if sol_md.exists():
            # publish the solution page …
            sol = sol_md.read_text(encoding="utf-8")
            sol_title = (sol.splitlines()[0].lstrip("# ").strip()
                         if sol.strip() else f"{title} — solution")
            (dst / f"{sol_md.stem}.html").write_text(
                EXAM_SHELL.format(lang=esc(cfg.lang), title=esc(sol_title),
                                  body=md_to_html_body(sol), back=esc(cfg.labels["back"]),
                                  home="../index.html"),
                encoding="utf-8")
            # … and gate it from the paper.
            body += _solution_gate(cfg, f"{sol_md.stem}.html")

        (dst / f"{md_path.stem}.html").write_text(
            EXAM_SHELL.format(lang=esc(cfg.lang), title=esc(title), body=body,
                              back=esc(cfg.labels["back"]), home="../index.html"),
            encoding="utf-8")
        made.append(md_path.stem)
    return made


def _render_source(src):
    """Exam/solution source → HTML body. .org via pandoc, otherwise markdown."""
    if src.suffix.lower() == ".org":
        return subprocess.run(["pandoc", "-f", "org", "-t", "html5", str(src)],
                              capture_output=True, text=True, check=True).stdout
    return md_to_html_body(src.read_text(encoding="utf-8"))


def render_declared_exams(cfg, site_dir, course):
    """Render past-exam pages declared explicitly in course.json (each entry with a
    `src`, and optional `solution_src`), for courses whose papers don't match the
    glob (e.g. the Norwegian course's org files under exams/<year>/). Each paper is a rendered
    HTML page; its solution is published and linked behind the warning gate — same
    shape as the glob-based papers."""
    dst = site_dir / "exams"
    made = []
    for p in (course.get("exam") or {}).get("past_exams") or []:
        if not p.get("src"):
            continue
        src = cfg.root / p["src"]
        if not src.exists():
            print(f"  · WARN declared exam source missing: {src}")
            continue
        out = site_dir / p["href"]
        out.parent.mkdir(parents=True, exist_ok=True)
        title = p.get("label") or src.stem
        body = f"<h1>{esc(title)}</h1>\n{_render_source(src)}"
        ssrc = cfg.root / p["solution_src"] if p.get("solution_src") else None
        if ssrc and ssrc.exists():
            sol_name = out.stem + "_solution.html"
            (dst / sol_name).write_text(
                EXAM_SHELL.format(lang=esc(cfg.lang), title=esc(title),
                                  body=f"<h1>{esc(title)}</h1>\n{_render_source(ssrc)}",
                                  back=esc(cfg.labels["back"]), home="../index.html"),
                encoding="utf-8")
            body += _solution_gate(cfg, sol_name)
        out.write_text(
            EXAM_SHELL.format(lang=esc(cfg.lang), title=esc(title), body=body,
                              back=esc(cfg.labels["back"]), home="../index.html"),
            encoding="utf-8")
        made.append(out.name)
        # Copy web image assets sitting next to the source(s) so inline figures
        # (e.g. [[file:laks.svg]] in a solution) resolve on the site. PDFs are
        # instructor LaTeX artifacts, not web images, so they are skipped.
        for adir in {src.parent} | ({ssrc.parent} if ssrc and ssrc.exists() else set()):
            for img in adir.iterdir():
                if img.suffix.lower() in (".svg", ".png", ".jpg", ".jpeg", ".gif", ".webp"):
                    shutil.copy(img, dst / img.name)
    return made


def _org_title(src):
    title = subtitle = ""
    for line in src.read_text(encoding="utf-8").splitlines()[:12]:
        m = re.match(r"#\+TITLE:\s*(.*)", line, re.I)
        if m:
            title = m.group(1).strip()
        m = re.match(r"#\+SUBTITLE:\s*(.*)", line, re.I)
        if m:
            subtitle = m.group(1).strip()
    return f"{title} — {subtitle}" if subtitle else (title or src.stem)


def _org_to_html(cfg, src, out_path, home="../index.html", note="", tail=""):
    """org -> styled standalone HTML via pandoc (body) wrapped in the site shell.
    `home` is the back-to-index href relative to out_path's depth (default assumes a
    one-level-deep page like assessments/<x>.html; pass "index.html" for a top-level page).
    `note` is optional raw HTML inserted just below the title (e.g. the submit banner);
    `tail` is optional raw HTML appended after the body (e.g. the guidelines box)."""
    body = subprocess.run(
        ["pandoc", "-f", "org", "-t", "html5", str(src)],
        capture_output=True, text=True, check=True,
    ).stdout
    title = _org_title(src)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        EXAM_SHELL.format(lang=esc(cfg.lang), title=esc(title), body=f"<h1>{esc(title)}</h1>\n{note}\n{body}\n{tail}", back=esc(cfg.labels["back"]), home=home),
        encoding="utf-8",
    )


def render_problem_sets(cfg, site_dir, course, mode, today):
    """Build the practice-set pages the roadmap links to. Questions are always
    built; a solution is built ONLY once its session's release gate has passed."""
    if shutil.which("pandoc") is None:
        print("  · WARN pandoc not found — practice-set pages skipped")
        return []
    made = []

    def build(entry, is_solution, gated_ok, sol_href=None):
        href = entry["solution"] if is_solution else entry.get("href")
        if not href or not href.startswith(cfg.ps_href_prefix) or not href.endswith(".html"):
            return
        if not gated_ok:
            return
        stem = pathlib.Path(href).stem
        # per-question øvinger live in problem_sets/questions/; grouped øvinger
        # (legacy) sit flat in problem_sets/ — prefer the per-question file.
        src = cfg.problem_sets / "questions" / f"{stem}.org"
        if not src.exists():
            src = cfg.problem_sets / f"{stem}.org"
        if not src.exists():
            print(f"  · WARN {href} → no source {src}")
            return
        out = site_dir / cfg.ps_out_dir / f"{stem}.html"
        note = _submit_note(cfg, course, entry) if not is_solution else ""   # 'hand in on Canvas' banner (question pages only)
        guide = _guidelines_box(cfg, course) if not is_solution else ""  # single-sourced 'how to answer' box
        if guide:                 # small top link that scrolls down to the guidelines box
            note = note + _guidelines_link(cfg, course)
        if entry.get("n"):        # manifest øving → numbered header + dates + guidance box (appends _guidelines_box itself)
            _render_oving_page(cfg, course, entry, src, out, is_solution, note=note, sol_href=sol_href)
        else:                     # legacy grouped øving / plain problem set → plain render + guidelines tail
            _org_to_html(cfg, src, out, note=note, tail=guide)
        made.append(stem)

    for sess in course["sessions"]:
        for entry in session_assignments(cfg, course, sess):
            sol_ok = bool(entry.get("solution")) and _entry_sol_visible(cfg, sess, entry, mode, today)
            # Once the solution's gate has opened, link it from the question page.
            # Both live in the same dir (assessments/), so a bare filename resolves.
            q_sol_href = pathlib.Path(entry["solution"]).name if sol_ok else None
            build(entry, False, _entry_q_visible(cfg, sess, entry, today), sol_href=q_sol_href)  # questions
            if entry.get("solution"):
                build(entry, True, sol_ok)  # solutions: gated

    # Standalone coursework assignments that carry their own href and belong to no
    # single session (e.g. an open assignment that runs all semester). Build the same
    # way as a plain set; skip external links and anything a session already built.
    for a in (course.get("coursework") or {}).get("assignments", []):
        href = a.get("href")
        if not href or href.startswith("http"):
            continue
        if pathlib.Path(href).stem not in made:
            build({"label": a.get("label"), "href": href}, False, True)
    return made


def _assignment_for_entry(course, entry):
    """The coursework assignment dict matching a problem-set entry, resolved via the
    code in its chip label (e.g. 'PS1 — Crime & Tort' → 'PS1'), or None."""
    label = (entry or {}).get("label", "") or ""
    code = label.split("—")[0].strip() if "—" in label else label.strip()
    for a in (course.get("coursework") or {}).get("assignments", []):
        if code and (a.get("short") == code or a.get("code") == code):
            return a
        if label and (a.get("label") == label or a.get("code") == label):
            return a
    return None


def _submit_note(cfg, course, entry=None):
    """The 'hand in on Canvas' banner at the top of a problem-set QUESTION page: a
    direct 'Submit on Canvas' button straight to the assignment (works even when the
    Assignments nav tab is hidden), plus the deadline and a short note from course.json
    `coursework.submit_note`. Opt-in — returns '' when there's nothing to show."""
    cw = course.get("coursework") or {}
    note = cw.get("submit_note")
    canvas_base = (course.get("canvas_base") or "").rstrip("/")
    a = _assignment_for_entry(course, entry) if entry is not None else None
    btn = ""
    if a and a.get("canvas_id") and canvas_base:
        blabel = esc(cw.get("submit_button_label", "Submit on Canvas →"))
        btn = f'<a class="chip ps-submit-btn" href="{esc(canvas_base)}/assignments/{esc(str(a["canvas_id"]))}">{blabel}</a>'
    meta = []
    if a and a.get("deadline"):
        meta.append(f'{esc(cw.get("deadline_label", "Deadline"))}: {esc(_fmt_deadline(a["deadline"]))}')
    if note:
        meta.append(note)  # short, raw HTML
    if not (btn or meta):
        return ""
    meta_html = f'<span class="ps-submit-meta">{" · ".join(meta)}</span>' if meta else ""
    return f'<div class="ps-submit">{btn}{meta_html}</div>'


def _guidelines_box(cfg, course):
    """The shared 'how to answer' box shown on every problem-set / øving question page.
    Single-sourced from course.json `problem_set_guidelines` (falls back to the legacy
    `oving_guidelines`); renders nothing when neither is set."""
    g = course.get("problem_set_guidelines") or course.get("oving_guidelines") or {}
    pts = g.get("points") or []
    if not pts:
        return ""
    head = esc(g.get("heading", ""))
    head_html = f'<h2>{head}</h2>' if head else ""
    intro_html = f'<p>{esc(g["intro"])}</p>' if g.get("intro") else ""
    lis = "".join(f"<li>{esc(p)}</li>" for p in pts)
    return f'<div class="oving-guide" id="how-to-answer">{head_html}{intro_html}<ol>{lis}</ol></div>'


def _guidelines_link(cfg, course):
    """Small top-of-page link that jumps to the guidelines box (#how-to-answer).
    Empty when there are no guidelines to jump to. Label from `link_label`."""
    g = course.get("problem_set_guidelines") or course.get("oving_guidelines") or {}
    if not (g.get("points")):
        return ""
    label = esc(g.get("link_label", "How to answer"))
    return f'<p class="ps-guide-link"><a href="#how-to-answer">{label} ↓</a></p>'


def _oving_meta(cfg, course, entry, is_solution):
    """The dates line under a per-question øving header, derived from the sessions
    the manifest points at (single source of truth)."""
    L = cfg.labels
    dd = _fmt_date(entry.get("discuss_date"), cfg.lang)
    sd = _fmt_date(entry.get("solution_date"), cfg.lang)
    bits = []
    if dd:
        bits.append(f'{esc(L.get("oving_discussed", "Discussed"))}: <b>{esc(dd)}</b>')
    if sd:
        bits.append(f'{esc(L.get("oving_solution_on", "Example answer"))}: <b>{esc(sd)}</b>')
    return f'<p class="oving-meta">{" · ".join(bits)}</p>' if bits else ""


def _render_oving_page(cfg, course, entry, src, out, is_solution, note="", sol_href=None):
    """Render a per-question øving page: numbered header ('Øving N: Title'), the
    discuss/solution dates, the question body, and (on the question page) the
    shared how-to-answer box. `note` is optional raw HTML (the submit banner).
    `sol_href` is the released example answer's href (relative to this page); when
    set on a QUESTION page it adds a link to the solution."""
    body = subprocess.run(["pandoc", "-f", "org", "-t", "html5", str(src)],
                          capture_output=True, text=True, check=True).stdout
    L = cfg.labels
    h1 = f'Øving {entry["n"]}: {entry["title"]}'
    if is_solution:
        h1 += f' — {L.get("solution", "Solution")}'
    meta = _oving_meta(cfg, course, entry, is_solution)
    # Deck links: øving pages live one level deep (assessments/<slug>.html), so a
    # root-relative deck href is prefixed "../". Question page → discussion deck;
    # solution page → solution walkthrough deck (both optional).
    slides_link = ""
    if not is_solution and entry.get("slides"):
        href = "../" + entry["slides"].lstrip("/")
        slides_link = (f'<p class="oving-slides"><a href="{esc(href)}">'
                       f'{esc(L.get("oving_slides", "Slides"))}</a></p>')
    elif is_solution and entry.get("solution_slides"):
        href = "../" + entry["solution_slides"].lstrip("/")
        slides_link = (f'<p class="oving-slides"><a href="{esc(href)}">'
                       f'{esc(L.get("oving_solution_slides", "Slides"))}</a></p>')
    # Question page → link to the example answer once it is released (the caller
    # passes sol_href only when the solution's gate has opened).
    sol_link = ""
    if not is_solution and sol_href:
        sol_link = (f'<p class="oving-solution-link"><a class="chip chip-sol" '
                    f'href="{esc(sol_href)}">{esc(L.get("solution", "Solution"))} →</a></p>')
    tail = "" if is_solution else _guidelines_box(cfg, course)
    full = f'<h1>{esc(h1)}</h1>\n{meta}\n{note}\n{slides_link}\n{sol_link}\n{body}\n{tail}'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        EXAM_SHELL.format(lang=esc(cfg.lang), title=esc(h1), body=full,
                          back=esc(cfg.labels["back"]), home="../index.html"),
        encoding="utf-8")


def gate_draft_chapters(html_txt, course):
    """Show unfinished chapters as 'coming soon' placeholders in the DEPLOYED book,
    keeping their heading (and sidebar TOC entry). course.json 'book.draft_chapters'."""
    book = course.get("book") or {}
    drafts = book.get("draft_chapters") or []
    if not drafts:
        return html_txt
    notice = book.get(
        "placeholder",
        "This chapter is still being written and will be published later in the semester.",
    )
    gated = []
    for cid in drafts:
        m = re.search(r'<div id="outline-container-%s" class="(outline-[0-9])">' % re.escape(cid), html_txt)
        if not m:
            print(f"  · WARN draft chapter '{cid}' not found in book.html — skipped")
            continue
        cls = m.group(1)
        depth, end = 1, None
        for t in re.finditer(r'<div\b|</div>', html_txt[m.end():]):
            depth += 1 if t.group() == '<div' else -1
            if depth == 0:
                end = m.end() + t.end()
                break
        if end is None:
            print(f"  · WARN draft chapter '{cid}' container unbalanced — skipped")
            continue
        h3 = re.search(r'<h3\b[^>]*>.*?</h3>', html_txt[m.start():end], re.S)
        heading = h3.group() if h3 else ''
        replacement = (
            f'<div id="outline-container-{cid}" class="{cls}">\n{heading}\n'
            f'<div class="outline-text-3">\n'
            f'<div class="chapter-coming-soon"><p><em>{esc(notice)}</em></p></div>\n'
            f'</div>\n</div>'
        )
        html_txt = html_txt[:m.start()] + replacement + html_txt[end:]
        gated.append(cid)
    if gated:
        print(f"  · book: {len(gated)} draft chapter(s) shown as placeholders → {', '.join(gated)}")
    return html_txt


def add_book(cfg, site_dir, course):
    """Put the textbook at site_dir/book.html. Prefer the locally built HTML;
    otherwise mirror the canonical published copy so CI never drops it."""
    dst_html = site_dir / "book.html"
    dst_css = site_dir / "book-style.css"
    txt = source = None
    if cfg.book_html.exists():
        txt = cfg.book_html.read_text(encoding="utf-8")
        if cfg.book_css.exists():
            shutil.copy(cfg.book_css, dst_css)
        source = "local"
        print(f"  · book.html ← {cfg.book_html.name} (local build)")
    elif cfg.legacy_book:
        try:
            req = urllib.request.Request(cfg.legacy_book, headers={"User-Agent": "course-site-build"})
            with urllib.request.urlopen(req, timeout=30) as r:
                txt = r.read().decode("utf-8", "replace")
            try:
                with urllib.request.urlopen(cfg.legacy_book_css, timeout=30) as r:
                    dst_css.write_bytes(r.read())
            except Exception:
                pass
            source = "mirror"
            print(f"  · book.html ← mirrored {cfg.legacy_book}")
        except Exception as e:                 # offline / not yet published
            print(f"  · WARN book not included ({e}); Textbook link will 404 until next build")
            return None
    else:
        print("  · WARN no book source; Textbook link will 404")
        return None
    txt = txt.replace('href="style.css"', 'href="book-style.css"')
    txt = gate_draft_chapters(txt, course)
    dst_html.write_text(txt, encoding="utf-8")
    return source


def _fmt_deadline(iso):
    """'2026-09-16' -> 'Wed 16 Sep 2026' (leading-zero-free, platform-independent)."""
    d = _dt.date.fromisoformat(iso)
    return f"{d:%a} {d.day} {d:%b %Y}"


def _coursework_org_table(course):
    """Render course.json 'coursework' as an org 2-column table (label | deadline).
    Single source of truth: the syllabus never hard-codes these dates."""
    cw = course.get("coursework") or {}
    rows = cw.get("assignments") or []
    if not rows:
        return "(deadlines to be confirmed)"
    body = "\n".join(f"| {a['label']}: | {_fmt_deadline(a['deadline'])} |" for a in rows)
    return "|--+--|\n" + body + "\n|--+--|"


def _lecture_plan_org(course):
    """Render course.json 'sessions' as the syllabus lecture plan (org), grouped by
    block. course.json is the single source of truth for the session list."""
    blocks = course.get("blocks", {})
    out, current = [], object()
    for s in course.get("sessions", []):
        b = s.get("block")
        if b != current:
            current = b
            out.append(f"\n** Block {b} — {blocks.get(b, b or '')}\n")
        reading = s.get("reading")
        tail = f" ({reading})" if reading else ""
        out.append(f"   - {s['n']} ({fmt_date(s['date'])}): :: {s['title']}{tail}")
    return "\n".join(out).lstrip("\n")


SYLLABUS_TOKENS = {
    "{{COURSEWORK_TABLE}}": _coursework_org_table,
    "{{LECTURE_PLAN}}": _lecture_plan_org,
    "{{EXAM_WHEN}}": logistics_exam_when,
    "{{MEETING}}": logistics_meeting,
    "{{TERM}}": logistics_term,
}


def render_syllabus(cfg, site_dir):
    if shutil.which("pandoc") is None:
        print("  · WARN pandoc not found — syllabus page skipped")
        return False
    if not cfg.syllabus_src.exists():
        print(f"  · WARN syllabus source {cfg.syllabus_src} missing — Syllabus link will 404")
        return False
    src = cfg.syllabus_src
    text = src.read_text(encoding="utf-8")
    if any(tok in text for tok in SYLLABUS_TOKENS):
        course = load_course(cfg)
        for tok, render in SYLLABUS_TOKENS.items():
            if tok in text:
                text = text.replace(tok, render(course))
        src = site_dir / "_syllabus.built.org"          # transient; removed below
        src.write_text(text, encoding="utf-8")
    _org_to_html(cfg, src, site_dir / "syllabus.html", home="index.html")  # top-level page
    if src != cfg.syllabus_src:
        src.unlink()
    print(f"  · syllabus.html ← {cfg.syllabus_src.name}")
    return True


# Toolkit/poll assets that change together; a deck (or vote.html) that cached an
# older copy must refetch when any of them changes. We stamp ?v=<hash-of-these>
# onto every local reference so the version tracks their content automatically —
# no manual bumping, and unchanged assets keep their cached copy.
_CB_ASSETS = ("poll.js", "polls.js", "transcript.js", "theme.css", "config.js")


def _cachebust_decks(decks_dir):
    h = hashlib.sha1()
    for a in _CB_ASSETS:
        p = decks_dir / a
        if p.exists():
            h.update(p.read_bytes())
    ver = h.hexdigest()[:8]
    pat = re.compile(r'(src|href)="(' + "|".join(re.escape(a) for a in _CB_ASSETS)
                     + r')(?:\?v=[^"]*)?"')
    for htmlf in decks_dir.glob("*.html"):
        txt = htmlf.read_text(encoding="utf-8")
        new = pat.sub(lambda m: f'{m.group(1)}="{m.group(2)}?v={ver}"', txt)
        if new != txt:
            htmlf.write_text(new, encoding="utf-8")
    return ver


# ---------------------------------------------------------------------------
# Lecture transcripts → per-deck section arrays (Feature 1: in-deck toggle) and
# per-lecture reading pages (Feature 2: slide image + transcript). Both consume
# the same slide-aligned transcript markdown and the same title-overlap join, so
# the parsing/matching lives here once.
#
# Transcript md shape (see ai/notebooklm/published/*_lecNN.md):
#   # <course> — Forelesning N …          (doc title, ignored)
#   ---
#   # Del 1 — <Del title>
#   ## Lysbilde 1 — <slide title>
#   <narration…>  (may carry `[Gruppearbeid]`/`[Pause]` markers)
#   ## Lysbilde 9–12 — <slide title>      (ranges span several slides)
#   ---
#   # Del 2 — …
# ---------------------------------------------------------------------------
# Accept both the Norwegian ("Del"/"Lysbilde") and English (
# "Part"/"Slide") structural keywords, matching annotate_slides.parse_md — the
# same slide-aligned md drives both courses.
_DEL_RE = re.compile(r"^#\s+(?:Del|Part)\s+(\d+)\s*[—–-]\s*(.*)$", re.I)
_SLIDE_RE = re.compile(r"^##\s+(?:Lysbilde|Slide)\s+(.+)$", re.I)
_LYS_PREFIX_RE = re.compile(r"^(?:lysbilde|slide)\b[\s\d–—\-()a-zæøå.]*[—–-]\s*", re.I)


def _norm_title(s):
    """Normalize a slide/section title for matching: unescape entities, lowercase,
    drop any leading `Lysbilde N —` prefix, fold ø/å/æ, collapse whitespace."""
    if not s:
        return ""
    s = html.unescape(str(s)).strip().lower()
    s = _LYS_PREFIX_RE.sub("", s)
    s = s.replace("ø", "o").replace("å", "a").replace("æ", "ae")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _parse_transcript(md_text):
    """Parse transcript markdown into ordered Dels, each with ordered slide blocks.
    Returns [{'n':int, 'title':str, 'blocks':[{'title':str,'body_md':str}]}]."""
    dels, cur_del, cur_block, buf = [], None, None, []

    def _flush():
        if cur_block is not None:
            cur_block["body_md"] = "\n".join(buf).strip()

    for line in md_text.splitlines():
        md = _DEL_RE.match(line)
        if md:
            _flush()
            cur_del = {"n": int(md.group(1)), "title": md.group(2).strip(), "blocks": []}
            dels.append(cur_del)
            cur_block, buf = None, []
            continue
        sm = _SLIDE_RE.match(line)
        if sm and cur_del is not None:
            _flush()
            # "1 — Title" / "9–12 — Title" / "2 (forts.) — Title": the title is the
            # part after the em-dash (ranges use en-dash, so split on em-dash).
            rest = sm.group(1)
            parts = rest.split("—", 1)
            title = parts[1].strip() if len(parts) == 2 else rest.strip()
            nm = re.match(r"\s*(\d+)", rest)   # "Lysbilde N" number == deck section index
            cur_block = {"title": title, "body_md": "",
                         "num": int(nm.group(1)) if nm else None}
            cur_del["blocks"].append(cur_block)
            buf = []
            continue
        if line.strip() == "---":
            continue
        if cur_block is not None:
            buf.append(line)
    _flush()
    return dels


_MARKER_RE = re.compile(r"<p>`?\[([^\]]+)\]`?</p>")


def _block_html(body_md):
    """Render a block's narration markdown to HTML, turning `[Gruppearbeid]` /
    `[Pause]` marker lines into a small muted note rather than literal backticks."""
    out = md_to_html_body(body_md)
    out = _MARKER_RE.sub(
        lambda m: f'<p class="tx-note">{esc(m.group(1))}</p>', out)
    return out


def _deck_sections(deck_html_text):
    """Ordered per-<section> titles for a (flat) reveal deck: the section's first
    <h2>, else its first <h1>, stripped of tags and unescaped; None when neither
    exists (poll / image-only slides). Length == the deck's <section> count.

    HTML comments are stripped first, so a `<!-- ... <section> ... -->`-hidden slide
    (e.g. a deck's temporarily-hidden block) is NOT counted — matching what reveal
    renders into the DOM and into the slides PDF. Otherwise commented-out sections
    would inflate the section list and shift every later slide's transcript
    alignment against the (comment-free) PDF page count."""
    deck_html_text = re.sub(r"<!--.*?-->", "", deck_html_text, flags=re.S)
    out = []
    for body in re.findall(r"<section\b[^>]*>(.*?)</section>", deck_html_text,
                           re.S | re.I):
        m = (re.search(r"<h2\b[^>]*>(.*?)</h2>", body, re.S | re.I)
             or re.search(r"<h1\b[^>]*>(.*?)</h1>", body, re.S | re.I))
        if m:
            txt = html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip()
            out.append(txt or None)
        else:
            out.append(None)
    return out


def _del_overlap(section_titles, del_block):
    """How many of a Del's block titles also appear as deck section titles
    (normalized). Used to assign a Del to the deck it was lectured against."""
    secs = {_norm_title(t) for t in section_titles if t}
    blocks = {_norm_title(b["title"]) for b in del_block["blocks"] if b["title"]}
    return len(secs & (blocks - {""}))


def _join_del_blocks(section_titles, blocks):
    """Align a deck's ordered sections to a Del's ordered slide blocks. Returns the
    MATCHED BLOCK dict (or None) per section, so a caller can render its narration
    to HTML (reading page / toggle) or extract its raw text (annotated PDF).

    Block-driven in-order walk: for each block, consume the next not-yet-passed
    section whose normalized title matches it, plus any immediately following
    sections with the same title (so a ranged block like "Lysbilde 9–12 —
    Kaldor-Hicks" fills all 4 consecutive Kaldor-Hicks slides). A block with no
    matching section is an orphan and skipped — it never blocks later blocks. A
    section with no title or no block yields None.

    Driving from the blocks (not the sections) is deliberate: a section title that
    happens to equal a *later* block's title — e.g. the title slide's <h1>
    "Rettsøkonomi" vs the real "Rettsøkonomi" slide — cannot steal that block,
    because each block claims the first still-unclaimed matching section in order."""
    norm_secs = [(_norm_title(t) if t else "") for t in section_titles]
    result = [None] * len(section_titles)
    sp = 0
    for b in blocks:
        bt = _norm_title(b["title"])
        if not bt:
            continue
        s = next((k for k in range(sp, len(norm_secs)) if norm_secs[k] == bt), None)
        if s is None:
            # Title didn't match a slide. Fall back to the "## Lysbilde N" number,
            # which equals the deck section index (N -> section N): this catches
            # grouped/paraphrased headers whose title doesn't equal the slide title
            # (e.g. "Lysbilde 17–19 — Markedsteori: tilbud…" vs slide 17 "Markedsteori").
            # Place on section N if it's still free; only truly-unplaceable blocks drop.
            n = b.get("num")
            if n is not None and 1 <= n <= len(norm_secs) and result[n - 1] is None:
                result[n - 1] = b
                continue
            print(f"  · WARN transcript block '{b['title']}' matched no slide title or number "
                  f"— narration DROPPED; align the '## Lysbilde' header to a deck slide")
            continue
        result[s] = b
        k = s + 1
        while k < len(norm_secs) and norm_secs[k] == bt:   # consecutive same-title run
            result[k] = b
            k += 1
        sp = k
    return result


def _join_del(section_titles, blocks):
    """Rendered narration HTML (or None) per section — thin wrapper over
    _join_del_blocks (see it for the matching rules)."""
    return [(_block_html(b["body_md"]) if b else None)
            for b in _join_del_blocks(section_titles, blocks)]


def _load_transcripts(cfg):
    """Parse every transcript (recording) md under cfg.transcripts_dir. Returns a
    list of {'lec':int, 'path':Path, 'dels':[…]} in lecture-number order. Cached on
    cfg — a build reuses it across every deck / roadmap chip."""
    cached = getattr(cfg, "_tx_cache", None)
    if cached is not None:
        return cached
    d = getattr(cfg, "transcripts_dir", None)
    if not d or not pathlib.Path(d).is_dir():
        cfg._tx_cache = []
        return cfg._tx_cache
    out = []
    for p in sorted(pathlib.Path(d).glob(cfg.transcript_glob)):
        m = re.search(r"_lec(\d+)", p.name)
        if not m:
            continue
        out.append({"lec": int(m.group(1)), "path": p,
                    "dels": _parse_transcript(p.read_text(encoding="utf-8"))})
    out.sort(key=lambda e: e["lec"])
    cfg._tx_cache = out
    return out


def _all_deck_sections(cfg):
    """{deck_stem: section_titles} for every reveal deck in cfg.slides_src (cached).
    Used to assign a recording's Del to the ONE deck it matches best, so a Del whose
    topics also appear in a second deck (e.g. welfare/NKA slides in both narkotika and
    nka) doesn't bleed into that second deck."""
    cache = getattr(cfg, "_deck_sections_cache", None)
    if cache is not None:
        return cache
    cache = {}
    src = pathlib.Path(cfg.slides_src)
    if src.is_dir():
        for f in sorted(src.glob("*.html")):
            txt = f.read_text(encoding="utf-8", errors="ignore")
            if '<div class="slides"' not in txt and "class='slides'" not in txt:
                continue                              # not a reveal deck (e.g. vote.html)
            cache[f.stem] = _deck_sections(txt)
    cfg._deck_sections_cache = cache
    return cache


def deck_merged_transcript(cfg, deck_stem, section_titles=None):
    """The per-DECK merged transcript: for one deck, aggregate the transcript across
    EVERY recording md that taught part of it. For each recording, the Del that best
    matches this deck (by title overlap with the deck's reveal <section> titles)
    contributes its per-section join; later recordings fill sections still blank.

    Returns (entries, covered):
      entries = ordered list, one per reveal <section>, of
                {"title": str, "html": str|None, "text": str|None}
      covered = True iff any section has narration.
    `html` is rendered narration (reading page / in-deck toggle); `text` is the raw
    narration markdown (annotated PDF). Both None on a slide not yet taught — that
    is desired: a deck shows ALL its slides, blank where the topic isn't taught yet.
    The reveal deck's <section> count equals the deck's slides-PDF page count by
    construction, so a caller rendering the PDF pairs page i with entries[i]."""
    if section_titles is None:
        deck = pathlib.Path(cfg.slides_src) / f"{deck_stem}.html"
        if not deck.is_file():
            return [], False
        section_titles = _deck_sections(deck.read_text(encoding="utf-8"))
    if not section_titles:
        return [], False
    merged = [None] * len(section_titles)          # matched block dict per section
    covered = False
    all_decks = _all_deck_sections(cfg)
    for f in _load_transcripts(cfg):               # lecture order → later fills gaps
        best = max(f["dels"], key=lambda d: _del_overlap(section_titles, d),
                   default=None)
        if best is None:
            continue
        this_ov = _del_overlap(section_titles, best)
        if this_ov < 2:
            continue
        # Only take this Del if THIS deck matches it best of all decks — otherwise a
        # Del whose topics also appear in another deck would bleed into both.
        maxov = max((_del_overlap(secs, best) for secs in all_decks.values()),
                    default=this_ov)
        if this_ov < maxov:
            continue
        if this_ov == maxov:                       # tie → the Del lands on one deck only
            winners = sorted(s for s, secs in all_decks.items()
                             if _del_overlap(secs, best) == maxov)
            if winners and winners[0] != deck_stem:
                continue
        arr = _join_del_blocks(section_titles, best["blocks"])
        for i, b in enumerate(arr):
            if merged[i] is None and b:
                merged[i] = b
                covered = True
    entries = [{"title": (t or ""),
                "html": _block_html(merged[i]["body_md"]) if merged[i] else None,
                "text": merged[i]["body_md"] if merged[i] else None}
               for i, t in enumerate(section_titles)]
    return entries, covered


def deck_has_transcript(cfg, deck_stem):
    """True iff deck_stem's merged transcript has ≥1 narrated section."""
    if not _load_transcripts(cfg):
        return False
    return deck_merged_transcript(cfg, deck_stem)[1]


def build_deck_transcripts(cfg, site_dir):
    """Feature-1 data: for each deck with transcript coverage, write
    decks/<deck>.transcript.json — a JSON array with one {title, html|null} entry
    per deck <section>, in order (see deck_merged_transcript for the per-deck merge
    across recordings). Generated for every deck in the source (even ones gated out
    of this build), so the JSON is ready when the deck is later released."""
    src = cfg.slides_src
    if not pathlib.Path(src).is_dir():
        return []
    if not _load_transcripts(cfg):
        return []
    decks_dir = site_dir / "decks"
    decks_dir.mkdir(parents=True, exist_ok=True)
    made = []
    for deck in sorted(pathlib.Path(src).glob("*.html")):
        if deck.stem == "vote":
            continue
        section_titles = _deck_sections(deck.read_text(encoding="utf-8"))
        if not section_titles:
            continue
        entries, covered = deck_merged_transcript(cfg, deck.stem, section_titles)
        if not covered:
            continue
        data = [{"title": e["title"], "html": e["html"]} for e in entries]
        (decks_dir / f"{deck.stem}.transcript.json").write_text(
            json.dumps(data, ensure_ascii=False), encoding="utf-8")
        made.append(deck.stem)
    return made


READING_SHELL = """<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8">
<meta name="robots" content="noindex, nofollow">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
:root{{ --bg:#f4f4f2; --fg:#1a1a1a; --muted:#5c6070; --accent:#12508f; --line:#e3e5ea; --card:#fff; }}
@media (prefers-color-scheme:dark){{ :root{{ --bg:#15171c; --fg:#eef0f4; --muted:#9aa0b0; --accent:#5aa0e0; --line:#2a2e38; --card:#1c1f26; }} }}
html{{ scroll-behavior:smooth; }}
body{{ margin:0; background:var(--bg); color:var(--fg);
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif; line-height:1.55; }}
.wrap{{ max-width:900px; margin:0 auto; padding:30px 20px 90px; }}
a{{ color:var(--accent); }}
.back{{ font-size:.85rem; }}
h1{{ font-size:1.6rem; margin:.3em 0 .1em; }}
.lead{{ color:var(--muted); margin:.2em 0 1.6em; }}
.del-head{{ font-size:1.15rem; margin:1.8em 0 .4em; padding-top:.6em;
  border-top:2px solid var(--line); color:var(--accent); }}
.slide{{ margin:0 0 2.2em; }}
.slide img{{ width:100%; height:auto; display:block; border:1px solid var(--line);
  border-radius:12px; background:var(--card); box-shadow:0 1px 6px rgba(0,0,0,.06); }}
.slide .tx{{ margin:.8em 2px 0; }}
.slide .tx p{{ margin:.55em 0; }}
.slide .tx h1,.slide .tx h2,.slide .tx h3,.slide .tx h4{{ font-size:1rem; margin:.7em 0 .3em; }}
.slide .tx-title{{ font-weight:700; color:var(--fg); margin:.2em 2px .1em; }}
.slide .tx-empty{{ color:var(--muted); font-style:italic; }}
.slide .tx-note{{ color:var(--muted); font-style:italic; font-size:.92rem; }}
.slide strong{{ color:var(--accent); }}
.slide .snum{{ font-size:.72rem; color:var(--muted); letter-spacing:.05em;
  text-transform:uppercase; margin:0 2px .35em; font-weight:700; }}
ol,ul{{ padding-left:1.3em; }} li{{ margin:.3em 0; }}
</style></head>
<body><div class="wrap"><p class="back"><a href="{home}">{back}</a></p>
<h1>{title}</h1>
<p class="lead">{intro}</p>
{body}
</div></body></html>
"""


def _deck_human_title(cfg, deck_stem):
    """Human title for a deck's reading page. course.json carries no per-deck
    title, so fall back to the capitalized deck stem ('intro' → 'Intro'); a course
    may override via Cfg(deck_titles={...})."""
    t = (getattr(cfg, "deck_titles", None) or {}).get(deck_stem)
    return t or (deck_stem[:1].upper() + deck_stem[1:])


def render_deck_reading_page(cfg, site_dir, deck_stem):
    """Feature 2: one scrollable reading/<deckstem>.html PER DECK (topic). Renders
    ALL of the deck's slides — from its slides PDF via cfg.deck_pdfs (pymupdf →
    PNG, one page per <section>) — each followed by its merged transcript. Slides
    taught (across every recording) show narration; slides not yet taught show the
    blank note. Returns the page href, or None (no PDF / no transcript coverage)."""
    try:
        import pymupdf as _fitz
    except ImportError:
        try:
            import fitz as _fitz
        except ImportError:
            print("  · WARN pymupdf not available — reading page skipped")
            return None

    pdf_rel = cfg.deck_pdfs.get(deck_stem)
    if not pdf_rel:
        return None
    pdf_path = cfg.root / str(pdf_rel)
    if not pdf_path.is_file():
        print(f"  · WARN reading {deck_stem}: missing slides PDF {pdf_path}")
        return None
    entries, covered = deck_merged_transcript(cfg, deck_stem)
    if not covered:
        return None

    L = cfg.labels
    empty = esc(L["reading_no_transcript"])
    out_dir = site_dir / "reading"
    img_dir = out_dir / deck_stem
    img_dir.mkdir(parents=True, exist_ok=True)
    doc = _fitz.open(str(pdf_path))
    n_pages = doc.page_count
    parts = []
    for i in range(n_pages):
        pix = doc[i].get_pixmap(dpi=cfg.reading_dpi)
        fname = f"{deck_stem}_{i + 1:03d}.png"
        pix.save(str(img_dir / fname))
        e = entries[i] if i < len(entries) else None
        title = e["title"] if e else None
        tx = e["html"] if e else None
        title_html = (f'<div class="tx-title">{esc(title)}</div>'
                      if (title and tx) else "")
        body_html = tx if tx else f'<p class="tx-empty">{empty}</p>'
        parts.append(
            f'<div class="slide"><div class="snum">{esc(deck_stem)} · {i + 1}</div>'
            f'<img src="{deck_stem}/{fname}" alt="Lysbilde {i + 1}" loading="lazy">'
            f'<div class="tx">{title_html}{body_html}</div></div>')
    doc.close()

    title = L.get("reading_title_deck", "{deck} — slides and transcript").format(
        deck=_deck_human_title(cfg, deck_stem))
    out = out_dir / f"{deck_stem}.html"
    out.write_text(
        READING_SHELL.format(lang=esc(cfg.lang), title=esc(title),
                             intro=esc(L["reading_intro"]), body="\n".join(parts),
                             back=esc(L["back"]), home="../index.html"),
        encoding="utf-8")
    print(f"  · reading/{deck_stem}.html ← {n_pages} slide(s)")
    return f"reading/{deck_stem}.html"


def assemble(cfg, site_dir, today):
    """Build the full publishable site into site_dir (CI-only; never committed)."""
    site_dir = pathlib.Path(site_dir)
    if site_dir.exists():
        shutil.rmtree(site_dir)
    site_dir.mkdir(parents=True)

    course = build_index(cfg, site_dir / "index.html", today)

    (site_dir / ".nojekyll").write_text("", encoding="utf-8")
    (site_dir / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")

    if cfg.slides_src.is_dir():
        # Deploy EVERY deck .html — no date-gating on the FILE — EXCEPT solution decks
        # whose øving solution is not yet released (those are truly withheld, see
        # _withheld_solution_decks). Future lecture/discussion slides are reachable by
        # URL so a direct link never 404s. Link exposure is gated separately: the
        # roadmap "Lysbilder" chip stays non-clickable until each deck's own release
        # (see _slides_chip / deck_file_visible / deck_released), so publishing the
        # file early does not surface it on the site — it only means someone holding
        # the direct URL can open it ahead of the lecture. (Any non-solution .html in
        # slides/reveal/ is therefore public-by-URL; keep a deck out of that dir if it
        # must stay truly private and is not gated as a solution deck.)
        _withhold = _withheld_solution_decks(cfg, course)
        _ignore = None
        if _withhold:
            _src_top = str(cfg.slides_src)
            def _ignore(d, names):
                return [n for n in names if n in _withhold] if d == _src_top else []
        shutil.copytree(cfg.slides_src, site_dir / "decks", ignore=_ignore)
        print(f"  · decks/ ← {cfg.slides_src.name}/ ({sum(1 for _ in (site_dir/'decks').rglob('*'))} files)")
        ver = _cachebust_decks(site_dir / "decks")
        if ver:
            print(f"  · decks toolkit cache-bust → ?v={ver}")
        # Feature 1: per-deck transcript arrays for the in-deck toggle.
        tj = build_deck_transcripts(cfg, site_dir)
        print(f"  · decks/*.transcript.json ← {', '.join(tj) if tj else '(none)'}")
    else:
        print("  · WARN slides source not found — deck chips stay dark")

    # Feature 2: one reading page per DECK (topic) that has transcript coverage and
    # whose slides are released (gated like the deck itself). A deck aggregates its
    # transcript across every recording; the reading page shows ALL the deck's
    # slides, blank where the topic isn't taught yet. A deck is keyed by its
    # session's primary slides stem (Path(sess['slides']).stem).
    reading, seen_decks = [], set()
    for sess in course["sessions"]:
        sl = sess.get("slides")
        if not sl:
            continue
        stem = pathlib.Path(sl).stem
        if stem in seen_decks or stem not in cfg.deck_pdfs:
            continue
        seen_decks.add(stem)
        if cfg.gate_slides and not deck_file_visible(cfg, sess):
            continue
        if render_deck_reading_page(cfg, site_dir, stem):
            reading.append(stem)
    print(f"  · reading/ ← {', '.join(reading) if reading else '(none)'}")

    if cfg.show_exams:
        made = render_past_exams(cfg, site_dir)
        made += render_declared_exams(cfg, site_dir, course)
        print(f"  · exams/ ← {', '.join(made) if made else '(none)'}")
        render_exams_page(cfg, site_dir, course)
        print("  · exams.html ← exam facts + past papers")

    if cfg.show_runbook:
        render_runbook(cfg, course, site_dir, _now(cfg).date())

    if cfg.book:
        add_book(cfg, site_dir, course)

    if cfg.show_assignments:
        ps_mode = course.get("solutions", {}).get("mode", "by_date")
        ps_made = render_problem_sets(cfg, site_dir, course, ps_mode, today)
        print(f"  · {cfg.ps_out_dir}/ ← {', '.join(ps_made) if ps_made else '(none released yet)'}")

        if render_problem_sets_index(cfg, site_dir, course, today):
            print("  · problem-sets.html ← problem-set index")

        if render_ovinger(cfg, site_dir, course, today):
            print("  · ovinger.html ← eksamensøvinger overview")

    if cfg.show_syllabus:
        render_syllabus(cfg, site_dir)

    print(f"✓ assembled site → {site_dir}  (as-of={today})")
    return course


def _book_redirect_html(title):
    """Open-access landing: a bare redirect to the book — the public site IS the
    book, so there is no weekly roadmap/hub to show."""
    return (
        '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="robots" content="noindex, nofollow">\n'
        '<meta http-equiv="refresh" content="0; url=book.html">\n'
        '<link rel="canonical" href="book.html">\n'
        f'<title>{esc(title)}</title>\n'
        '</head>\n<body style="font-family:-apple-system,BlinkMacSystemFont,'
        "'Segoe UI',Roboto,sans-serif;padding:2rem\">\n"
        '<p>Redirecting to the <a href="book.html">textbook</a>…</p>\n'
        '</body>\n</html>\n'
    )


def build_index(cfg, out_path, today):
    """Render index.html to out_path; returns the parsed course dict. With
    cfg.landing == "book_toc" (open-access), index is just a redirect to the book."""
    render_roadmap._today = today
    L = cfg.labels
    course = load_course(cfg)
    c = course["course"]
    pathlib.Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    if cfg.landing == "book_toc":
        pathlib.Path(out_path).write_text(
            _book_redirect_html(c.get("title") or "Textbook"), encoding="utf-8")
        return course
    sol_mode = course.get("solutions", {}).get("mode", "by_date")
    sol_help = L["sol_help_by_date"] if sol_mode == "by_date" else L["sol_help_explicit"]
    page = PAGE.format(
        lang=esc(cfg.lang),
        code=esc(c["code"]), title=esc(c["title"]), semester=esc(c["semester"]),
        tagline=esc(c["tagline"]), credits=esc(c["credits"]), program=esc(c["program"]),
        meeting=esc(c.get("meeting", "")), instructor=esc(c["instructor"]),
        quicklinks=render_quicklinks(course), roadmap=render_roadmap(cfg, course),
        exam="", ai=render_ai(cfg, course),  # exam now lives on its own exams.html
        canvas_note=esc(course.get("canvas_note", "")),
        instructor_prefix=esc(L["instructor_prefix"]), last_updated=esc(L["last_updated"]),
        roadmap_heading=esc(L["roadmap_heading"]),
        roadmap_sub=esc(L["roadmap_sub"]).replace("{sol_help}", esc(sol_help)),
        built=today.strftime("%b %-d, %Y"),
        runbook_link=esc(L.get("runbook_link", "runbook")),
        release_js=RELEASE_JS if cfg.gate_slides else "",
    )
    pathlib.Path(out_path).write_text(page, encoding="utf-8")
    return course


def main(cfg):
    ap = argparse.ArgumentParser()
    ap.add_argument("--as-of", help="ISO date to treat as 'today' for solution gating")
    ap.add_argument("--assemble", metavar="DIR",
                    help="Build the full publishable site into DIR (used by CI). "
                         "Without this, only docs/index.html is written for local preview.")
    args = ap.parse_args()
    tz = _course_tz(cfg)
    if args.as_of:
        d = _dt.date.fromisoformat(args.as_of)
        cfg._now = _dt.datetime(d.year, d.month, d.day, 23, 59, 59, tzinfo=tz)
    else:
        cfg._now = _dt.datetime.now(tz)
    today = cfg._now.date()

    if args.assemble:
        assemble(cfg, args.assemble, today)
    else:
        course = build_index(cfg, cfg.docs / "index.html", today)
        mode = course.get("solutions", {}).get("mode", "by_date")
        print(f"✓ wrote docs/index.html  ({len(course['sessions'])} sessions, "
              f"mode={mode}, as-of={today}). Run with --assemble _site to build the full site.")
