#!/usr/bin/env python3
"""
Build the Rettsøkonomi student-facing course site from docs/course.json.

    python build/build_site.py            # write docs/index.html (fast preview)
    python build/build_site.py --assemble _site   # full publishable site (CI)
    python build/build_site.py --as-of 2026-09-14 # pin "today" for øving gating

Thin entry point: the rendering lives in the SHARED builder `studentsite.py`,
vendored from `teach/build/` (source of truth — edit there and re-vendor via
`teach/build/vendor.sh`, do not edit the local copy). This file supplies this course's
config: Norwegian labels, the `assignments/` → `assessments/` practice sets, and
the shared-toolkit book. See docs/student_site_plan.md.
"""
import os
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import studentsite  # noqa: E402  (vendored sibling)

ROOT = pathlib.Path(__file__).resolve().parent.parent

# ---- Branding: open-access by default; an institution-branded teaching build is opt-in.
# The published site carries no institutional course code. A gitignored build/branding.local.json
# (template: branding.example.json) injects the code for a live teaching build; its
# presence also switches on the full teaching hub (open-access is a book + slides +
# transcripts site). The book title is already "Retts0konomi" so only the code is added.
PUBLIC_TITLE = "Retts\u00f8konomi"
PUBLIC_SHORT = "Retts\u00f8konomi"
# Open-access site URL + one-line description, used by _enable_indexing() to write
# robots.txt / sitemap.xml / llms.txt for the public (PUBLIC) build.
SITE_URL = "https://hsigstad.github.io/rettsokonomi"
SITE_DESC = "\u00c5pen l\u00e6rebok og forelesningslysbilder i retts\u00f8konomi."
BOOK_LABEL = "Kursbok"


def _load_branding():
    """Optional institutional branding for a teaching build; absent from the public repo.
    Returns {code, code_spaced, goatcounter?} or None (the open-access default)."""
    p = ROOT / "build" / "branding.local.json"
    if not p.exists():
        return None
    import json as _json
    b = _json.loads(p.read_text(encoding="utf-8"))
    b.setdefault("code_spaced", b["code"])
    return b


BRANDING = _load_branding()
PUBLIC = BRANDING is None   # open-access (book-only) unless a branded teaching build

# Downloadable slide PDFs, mapping each committed source PDF (shared with the
# NotebookLM build) to its deck's own download name. Defined here (before Cfg) so
# it can be inverted into the deck→PDF map the reading page renders slides from.
DECK_PDFS = {
    "ai/notebooklm/published/2026-08-17_lec01_slides.pdf": "intro.pdf",
    "ai/notebooklm/published/2026-08-24_lec02_slides.pdf": "narkotika.pdf",
    "ai/notebooklm/published/app.pdf": "app.pdf",
    "ai/notebooklm/published/nka.pdf": "nka.pdf",
    "ai/notebooklm/published/oving1.pdf": "oving1.pdf",
    "ai/notebooklm/published/hvitvasking.pdf": "hvitvasking.pdf",
    "ai/notebooklm/published/aml.pdf": "aml.pdf",
    "ai/notebooklm/published/kontrakt.pdf": "kontrakt.pdf",
    # Lec06 (2026-09-21) multi-deck lecture: øving-4 solution recap, øving-5
    # discussion intro, and the India case (del I). Registered so their reading
    # pages + downloadable PDFs generate and the lec06 transcript aligns 0-dropped.
    "ai/notebooklm/published/oving4_solution.pdf": "oving4_solution.pdf",
    "ai/notebooklm/published/oving5.pdf": "oving5.pdf",
    "ai/notebooklm/published/india.pdf": "india.pdf",
    # Lec07 (2026-09-28) multi-deck lecture: øving-5 solution walkthrough
    # (bareboat), øving-6 discussion/hints (M&A), and the India case (main).
    # Registered so their reading pages + downloadable PDFs generate and the
    # lec07 transcript aligns 0-dropped.
    "ai/notebooklm/published/oving5_solution.pdf": "oving5_solution.pdf",
    "ai/notebooklm/published/oving6_solution.pdf": "oving6_solution.pdf",
    # oving6 = the Øving 6 (M&A) discussion/HINTS deck (shown lec07, no fasit);
    # distinct from oving6_solution (the worked solution, shown lec08). lec07's
    # hints narration was mis-pointed at oving6_solution — corrected to this deck.
    "ai/notebooklm/published/oving6.pdf": "oving6.pdf",
    # Lec08 (2026-10-05) multi-deck lecture: øving-6 solution (M&A), øving-7
    # (diamanter) intro + NotebookLM feedback demo, omdømme theory, and the
    # anti-corruption Kongsberg/Romania case. Registered so their reading pages +
    # downloadable PDFs generate and the lec08 transcript aligns 0-dropped.
    "ai/notebooklm/published/oving7.pdf": "oving7.pdf",
    "ai/notebooklm/published/mna_feedback_demo.pdf": "mna_feedback_demo.pdf",
    "ai/notebooklm/published/omdomme.pdf": "omdomme.pdf",
    "ai/notebooklm/published/romania.pdf": "romania.pdf",
    # Lec09 (2026-10-12) multi-deck lecture: øving-7 (diamanter) SOLUTION, then
    # the anti-corruption Kongsberg/Romania case continued (romania, from the
    # "En mulig tilnærming" slide onward — lec08 covered romania slides 1–13).
    # romania re-exported here (deck trimmed after lec08). Registered so the
    # oving7_solution reading page + PDF generate and lec09 aligns 0-dropped.
    "ai/notebooklm/published/oving7_solution.pdf": "oving7_solution.pdf",
    # Lec10 (2026-10-19) multi-deck lecture: anti-corruption Kongsberg/Romania
    # FINISHED (romania, section 59–68 — lec08 covered 1–13, lec09 covered 15–58),
    # then eksamensøving 8 MOTIVATION, then the start of Sivilprosess (prosess).
    # The Panama motivation was shown from the PROBLEM deck oving8 (its first 12
    # slides are title-identical to oving8_solution, but only oving8 has the
    # "Hint: hvilke teorier?" slide the OCR TOC captured — Henrik deferred the
    # solution to next week). So lec10's Panama Del aligns to oving8; oving8_solution
    # is registered too so its reading page + PDF are ready when the solution is
    # covered (lec11). Registered so the reading pages + PDFs generate and lec10
    # aligns 0-dropped.
    "ai/notebooklm/published/oving8.pdf": "oving8.pdf",
    "ai/notebooklm/published/oving8_solution.pdf": "oving8_solution.pdf",
    "ai/notebooklm/published/prosess.pdf": "prosess.pdf",
    # Lec11 (2026-10-26) multi-deck lecture: øving-8 SOLUTION (skjult eierskap /
    # Panama — ikke angi / ikke stjele), Sivilprosess FINISHED (prosess, section
    # 50–56 — asymmetric info about preferences, lawyers, reputation), øving-9
    # (patenttroll) discussed, and the start of Sivilprosess del 2 (rokke —
    # minoritetsvern / Røkke-saken, section 1–14). oving8_solution + prosess are
    # already registered above; add oving9 + rokke so their reading pages +
    # downloadable PDFs generate and the lec11 transcript aligns 0-dropped.
    "ai/notebooklm/published/oving9.pdf": "oving9.pdf",
    "ai/notebooklm/published/rokke.pdf": "rokke.pdf",
    # Lec12 (2026-11-02) multi-deck lecture: øving-9 SOLUTION (patenttroll —
    # troverdig trussel, Nash-forhandlinger, omdømme) and Sivilprosess del 2
    # FINISHED (rokke — minoritetsvern / Røkke-saken, section 12–56; lec11 covered
    # section 1–14). rokke is already registered above; add oving9_solution so its
    # reading page + downloadable PDF generate and the lec12 transcript aligns
    # 0-dropped. The planned advokat deck slipped to lec13.
    "ai/notebooklm/published/oving9_solution.pdf": "oving9_solution.pdf",
    # Lec13 (2026-11-09): single-deck lecture on the market for legal services
    # (advokat — chapter 19: hourly fee vs. contingency fee vs. selling the suit,
    # and why contingency fees are banned in Norway). Covered sections 1–65 of 85
    # (ended mid "Mulig svar"; 66–85 not reached). Registered so its reading page +
    # downloadable PDF generate and the lec13 transcript aligns 0-dropped. NB: the
    # deck now sets `pdfSeparateFragments: false` so its PDF is exactly one page per
    # <section> (85) — without it the 8 fragment steps inflated it to 92 pages and
    # shifted every reading-page image after the first fragment against the sections.
    "ai/notebooklm/published/advokat.pdf": "advokat.pdf",
    # Lec14 (2026-11-11, flyttet onsdagsøkt): multi-deck final lecture. advokat
    # FINISHED (sections 66–85 — kombinasjonskontrakt, verdijustert timehonorar,
    # advokatfirmaer, omdømme/relasjoner; lec13 covered 1–65). Then eksamensøving
    # 10 (meglerhonorar) discussed with hints (no fasit — solution session 15), and
    # the course summary (oppsummering, sections 1–21 of 32; 22–32 deferred to the
    # final session). advokat already registered above; oving10 is folded via the
    # §4c øving-deck path in build_notebooklm, but is registered here too so its
    # reading page + downloadable PDF generate and the lec14 transcript aligns
    # 0-dropped. oppsummering has no fragments, so its PDF is exactly 32 pages = 32
    # <section>s (no pdfSeparateFragments needed).
    "ai/notebooklm/published/oving10.pdf": "oving10.pdf",
    "ai/notebooklm/published/oppsummering.pdf": "oppsummering.pdf",
    # Lec15 (2026-11-16): final session. (1) oppsummering FINISHED (sections 22–32 —
    # spørsmålstyper, eksamen, eksamenstips; lec14 covered 1–21; already registered
    # above). (2) "Eksamensøving med KI" (ki_eksamen — a 5-slide link-hub: plan,
    # oppgavesett Strøm/Innbo, the two Oppgave-3 texts; the live NotebookLM demo
    # narration — generating practice questions, the graded answers + feedback, and
    # the løsningsforslag — folds onto these 5 slides; the companion pages ki_niva /
    # ki_losning_* / *_feedback are opened live and are not nav decks, so they get no
    # reading page). (3) eksamensøving 10 (meglerhonorar) SOLUTION (oving10_solution —
    # the fasit walkthrough: honorarmodellene + the 2007-forbudet mot progressiv
    # provisjon). Neither new deck uses fragments, so each PDF is exactly one page per
    # <section> (ki_eksamen 5, oving10_solution 24 — no pdfSeparateFragments needed).
    "ai/notebooklm/published/ki_eksamen.pdf": "ki_eksamen.pdf",
    "ai/notebooklm/published/oving10_solution.pdf": "oving10_solution.pdf",
}
# deck stem → root-relative slides PDF (inverse of DECK_PDFS), consumed by the
# shared builder's render_deck_reading_page (Feature 2) and build_notebooklm.
DECK_PDF_SOURCES = {pathlib.Path(name).stem: src for src, name in DECK_PDFS.items()}

# Ordered deck → book-chapter crosswalk for the standalone "Forelesningslysbilder"
# page (studentsite.render_deck_table → slides.html). One row per substantive LECTURE
# deck, in teaching order; øving discussion/solution decks are intentionally excluded
# (they live on ovinger.html). Each row: (stem, label, [chapters]).
#   label  — "" uses the deck's own title slide (<h1>); a non-empty string overrides it.
#   chapters — only the PRIMARY (first) entry is shown, to keep the list compact; the
#              number resolves to the book chapter's title + anchor at build time.
# NB: the primary-chapter picks below were seeded by Claude from the lecture-plan notes
# (docs/course.json session chapters mix in meta chapters, so the first-listed is not
# always the topic). KEEP CURATED — verify each deck points at the right chapter.
DECK_INDEX = [
    ("intro",        "Introduksjon", ["1"]),
    ("narkotika",    "", ["11"]),   # Når bør noe være straffbart?
    ("hvitvasking",  "", ["12"]),   # Optimal avskrekking
    ("aml",          "", ["13"]),   # Strategisk håndheving
    ("kontrakt",     "", ["14"]),   # Hvorfor kontrakter
    ("india",        "", ["16"]),   # Forretninger uten kontrakter
    ("omdomme",      "", ["9"]),    # Omdømme og gjentatte interaksjoner
    ("romania",      "", ["16"]),   # Anti-korrupsjon — Forretninger uten kontrakter
    ("prosess",      "", ["17"]),   # Forlik og søksmål (Sivilprosess, del I)
    ("rokke",        "", ["18"]),   # Sivilprosess og insentiver (del 2 — minoritetsvern / Røkke)
    ("advokat",      "", ["19"]),   # Advokatmarkedet
    ("oppsummering", "", ["20"]),   # Oppsummering
    ("ki_eksamen",   "", ["3"]),    # KI til eksamensforberedelse
]

CFG = studentsite.Cfg(
    ROOT,
    lang="no",
    docs=ROOT / "docs",
    slides_src=ROOT / "slides" / "reveal",
    # Lecture transcripts: slide-aligned markdown for the in-deck toggle (Feature 1)
    # and the per-lecture reading page (Feature 2).
    transcripts_dir=ROOT / "ai" / "notebooklm" / "published",
    transcript_glob="*_lec*.md",
    deck_pdfs=DECK_PDF_SOURCES,
    deck_index=DECK_INDEX,
    # eksamensøvinger: source .org in assignments/, published under assessments/
    problem_sets=ROOT / "assignments",
    ps_href_prefix="assessments/",
    ps_out_dir="assessments",
    # Course book is live (launched to students 2026-08-16). book.html is built
    # in CI (pages.yml) from book/book-html.org; unfinished chapters are shown as
    # "kommer senere" via docs/course.json book.draft_chapters.
    book=True,
    # Publish each lecture's DECK ahead of the lecture, but keep its øving gated:
    # Slides: the deck link appears slide_lead_days before the Monday lecture (the
    # daily CI rebuild exposes it), and the "Lysbilder" button flips to a live link
    # at slide_release on that lead day — a client-side clock, reliable to the
    # minute, no lecture-time cron. Lead 2 days + 08:00 = Saturday morning before the
    # Monday lecture (students asked to preview over the weekend). A reveal-heavy
    # deck can still be held to its own lecture via a per-session slides_release
    # override. (Øvinger stay date-gated via gate_assignments + question_lead_days.)
    gate_slides=True,
    slide_lead_days=2,       # deck published 2 days early = Saturday before the Monday lecture
    slide_release="08:00",   # button-reveal time on the lead (Saturday) morning, Europe/Oslo
    gate_assignments=True,
    # Per-question øving link goes live 8 days before the lecture it's discussed in
    # (dashed "kommer" until then, via the daily CI rebuild). Solutions gate separately.
    question_lead_days=8,
    # Fallback if a CI book build fails: mirror the last-good deployed book so the
    # Textbook link degrades to stale-but-present instead of 404.
    legacy_book="https://hsigstad.github.io/rettsokonomi/book.html",
    legacy_book_css="https://hsigstad.github.io/rettsokonomi/book-style.css",
    # This course's past-exam files aren't exam20*.md; leave the default glob (matches
    # none) so no past-exam pages are auto-generated for now — list them in
    # course.json `exam.past_exams` when ready.
    labels={
        "slides": "Lysbilder",
        "slides_pending": "Tilgjengelig rett før forelesningen",
        "chapter_abbr": "Kap.",   # short reading-chip label on slides.html, e.g. "Kap. 12"
        "reading": "Lærebok",
        "reading_physical_label": "Lærebok",
        "reading_physical_tip": "Valgfritt: tilsvarende kapittel i den fysiske læreboka «Rettsøkonomi – en eksamensrettet innføring». Du trenger den ikke – kursboka dekker alt.",
        "problem_set": "Øving",
        "solution": "Eksempelsvar",
        "oving_discussed": "Gjennomgås",
        "oving_solution_on": "Eksempelsvar",
        "oving_slides": "▶ Lysbilder fra diskusjonen",
        "oving_solution_slides": "▶ Lysbilder: gjennomgang av løsningen",
        # Standalone eksamensøvinger overview page (ovinger.html)
        "ovinger_heading": "Eksamensøvinger",
        "ovinger_intro": ("Øvingene er den beste eksamenstreningen. De gjennomgås i forelesning "
                          "og leveres ikke inn. Oppgaven kommer omtrent en uke før gjennomgang, "
                          "eksempelsvaret omtrent en uke etter."),
        "oving_question_link": "Oppgave",
        "oving_pending": "Kommer",
        "ovinger_empty": "Eksamensøvingene legges ut her.",
        # Instructor run book (kjøreplan) — discreet footer link + page strings
        "runbook_link": "kjøreplan",
        "runbook_heading": "Kjøreplan",
        "runbook_session": "Forelesning",
        "runbook_nodecks": "(ingen lysbilder)",
        "runbook_transcript": "transkript",
        "runbook_transcript_tip": "der forrige opptak nådde (fra transkript-skriptet)",
        "roadmap_heading": "Forelesningsplan",
        "roadmap_sub": "Hver forelesning lenker til kapitlene i kursboka – leseressursen som dekker hele kurset. Lysbilder og eksamensøving er også lenket. {sol_help}",
        "sol_help_by_date": "Eksempelsvar vises etter hver forelesning.",
        "sol_help_explicit": "Eksempelsvar publiseres av foreleser.",
        "exam_heading": "Eksamen",
        "past_exams_empty": "Tidligere eksamener kommer her.",
        # Exams page (facts card + gated sensorveiledning)
        "exam_fact_date": "Dato",
        "exam_fact_time": "Tid",
        "exam_fact_format": "Format",
        "exam_fact_aids": "Hjelpemidler",
        "exam_hours": "timer",
        "exam_past_heading": "Tidligere eksamener",
        "sol_link": "📝 Sensorveiledning",
        "sol_warn_title": "Løs den selv først",
        "sol_warn_body": ("Sensorveiledningen er mest nyttig etter at du har løst "
                          "settet selv. Leser du den først, føles eksamen enkel – "
                          "men du lærer lite."),
        "sol_warn_cancel": "Ikke ennå – ta meg tilbake",
        "sol_warn_go": "Vis sensorveiledning",
        "rubric": "Vurderingskriterier",
        "ai_heading": "KI-studieverktøy",
        "ai_empty": "Studieverktøy listes her.",
        "coming_soon": "kommer",
        "back": "← Til kurssiden",
        "instructor_prefix": "Foreleser: ",
        "last_updated": "Sist oppdatert",
        # Per-lecture reading page (slide + transcript)
        "transcript_chip": "Transkript",
        "video_chip": "Opptak",
        "reading_title": "Forelesning {n} — lysbilder og transkript",
        "reading_title_deck": "{deck} — lysbilder og transkript",
        "reading_intro": "Hvert lysbilde med det som ble sagt i forelesningen under.",
        "reading_no_transcript": "(Dette lysbildet har ingen egen tale.)",
        # Standalone slides.html crosswalk heading (render_slides_page)
        "deck_table_heading": "Forelesningslysbilder",
    },
    # Open-access build (the default; no build/branding.local.json): a book + slides
    # redirects to the book; the emneplan, weekly roadmap/runbook, øving pages AND the
    # exams page all move off the site (exam logistics → Canvas; the practice-exam
    # questions with solutions get wired into the book instead). The .org sources all
    # stay in the repo, just unrendered. Teaching build (unset) keeps the full hub.
    # See studentsite.Cfg for each toggle.
    **({"landing": "book_toc", "show_exams": False, "show_syllabus": False,
        "show_assignments": False, "show_runbook": False}
       if PUBLIC else {}),
)

# DECK_PDFS is defined above (before Cfg). Published next to their decks so students
# can grab them for annotation (GoodNotes/Notability): the committed, whitelisted
# source PDFs live under ai/notebooklm/published/ (shared with the NotebookLM build);
# we copy each in under its deck's own name so the deck links to a plain relative
# <deck>.pdf. Runs in BOTH the CI deploy (pages.yml) and the local deploy_site.sh —
# both invoke this module with --assemble. Add one entry per lecture as decks gain PDFs.


# Label on the "download slides" button injected into a deck's title slide.
DECK_DOWNLOAD_LABEL = "⬇ Last ned slides (PDF)"


def _inject_download_button(deck_html, pdf_name):
    """Insert the download button before the first </section> (the title slide) of
    the deck at DECK_HTML, pointing at PDF_NAME. Idempotent: skips if the deck
    already carries a pdf-download link, so a hand-authored button (should one ever
    reappear) is never duplicated."""
    text = deck_html.read_text(encoding="utf-8")
    if 'class="pdf-download"' in text:
        return
    close = text.find("</section>")
    if close == -1:
        return
    button = (
        f'      <a class="pdf-download" href="{pdf_name}" download\n'
        f'         style="display:inline-block;margin-top:1.2em;font-size:0.5em;opacity:0.8;\n'
        f'                text-decoration:none;border:1px solid currentColor;border-radius:8px;\n'
        f'                padding:0.35em 0.9em">{DECK_DOWNLOAD_LABEL}</a>\n'
    )
    deck_html.write_text(text[:close] + button + text[close:], encoding="utf-8")


def _publish_deck_pdfs(assemble_dir):
    import shutil
    decks = pathlib.Path(assemble_dir) / "decks"
    for src, name in DECK_PDFS.items():
        srcp = ROOT / src
        # Gate the PDF to its deck: only publish <deck>.pdf once <deck>.html is in
        # the built site. gate_slides withholds a deck until its lecture, so this
        # keeps a downloadable PDF from appearing before (or after) its slides.
        deck_html = decks / (pathlib.Path(name).stem + ".html")
        if not deck_html.is_file():
            print(f"  · skip {name} — deck {deck_html.name} not released yet")
            continue
        if srcp.is_file():
            shutil.copy(srcp, decks / name)
            # Single source of truth for the download button: it is injected here,
            # for exactly the decks that get a published PDF — never hand-authored in
            # the deck source. Register a PDF in DECK_PDFS and the button appears;
            # remove it and the button is gone. The two can never drift.
            _inject_download_button(deck_html, name)
            print(f"  · decks/{name} ← {src}  (+ download button)")
        else:
            print(f"  · WARN missing {src} — no download PDF for {name}")


# Phone-only "back to the roadmap" button, mirrored from the toolkit (poll.js
# mountHome) for decks that do NOT load poll.js — the øving SOLUTION decks and the KI
# exam-prep/feedback decks, which skip the poll toolkit. A deck is a full-screen reveal
# page with no app chrome (pwa_inject skips decks), so without this the installed app
# has no way back to the course home. Byte-identical to poll.js mountHome, so the two
# kinds of deck get the same button; idempotent via the .deck-home guard; styled by
# theme.css's .deck-home (shipped with every deck). NB: ELE decks already call
# Transcript.deck() in-source, so — unlike the English course — no transcript boot is injected.
_DECK_BACK_JS = (
    "<script>(function(w){try{"
    "var narrow=w.matchMedia&&w.matchMedia('(max-width: 820px), (pointer: coarse)').matches;"
    "if(!narrow)return;"
    "if(new URLSearchParams(w.location.search).has('room'))return;"
    "if(w.document.querySelector('.deck-home'))return;"
    "var b=w.document.createElement('button');b.className='deck-home';b.type='button';"
    "b.setAttribute('aria-label',w.DECK_HOME_LABEL||'Tilbake til oversikt');b.innerHTML='\\u2190';"
    "b.addEventListener('click',function(){var r=w.document.referrer;"
    "if(r&&r.indexOf(w.location.origin)===0)w.history.back();"
    "else w.location.href='../index.html';});"
    "w.document.body.appendChild(b);"
    "}catch(e){}})(window);</script>"
)


def _inject_deck_chrome(assemble_dir):
    """Give every deployed deck that skips the poll toolkit a phone-only back-to-roadmap
    button (lecture decks already get it via poll.js mountHome). Idempotent — a deck that
    already loads poll.js, or already carries a .deck-home button, is left untouched."""
    decks = pathlib.Path(assemble_dir) / "decks"
    if not decks.is_dir():
        return
    n_back = 0
    for deck_html in sorted(decks.glob("*.html")):
        text = deck_html.read_text(encoding="utf-8")
        close = text.rfind("</body>")
        if close == -1:
            continue
        if "poll.js" not in text and "deck-home" not in text:
            deck_html.write_text(text[:close] + _DECK_BACK_JS + "\n" + text[close:],
                                 encoding="utf-8")
            n_back += 1
    print(f"  · deck chrome ← phone back button on {n_back} deck(s)")


def _dedup_slide_credits(assemble_dir):
    """Build output only: when img_strip turned a copyrighted <img> into a captioned
    <figure class="img-omitted"> placeholder, the slide's ORIGINAL standalone credit line
    (<div|p class="src">…</div>) is left behind — duplicating the credit the placeholder
    caption now carries (e.g. "Foto: …" shown twice). Drop that standalone credit on any slide
    where its text already appears in a same-slide placeholder caption. Operates on the
    published decks in the assemble dir, never the committed sources, so the teaching build
    (images restored, no placeholders) and teach:img restore-comments are untouched. Scoped to
    leaf <section>s and exact-substring matches, so a kept image's credit is never removed."""
    decks = pathlib.Path(assemble_dir) / "decks"
    if not decks.is_dir():
        return
    sec_re = re.compile(r'<section\b|</section>')
    stand_re = re.compile(r'[ \t]*<(div|p)\s+class="src"[^>]*>.*?</\1>\n?', re.S)
    cap_re = re.compile(r'<figcaption>(.*?)</figcaption>', re.S)
    strip_tags = lambda s: re.sub(r'<[^>]+>', '', s)
    def _in_comment(s, pos):
        o = s.rfind('<!--', 0, pos)
        return o != -1 and o > s.rfind('-->', 0, pos)
    n_decks = n_creds = 0
    for deck_html in sorted(decks.glob("*.html")):
        html = deck_html.read_text(encoding="utf-8")
        if "img-omitted" not in html:
            continue
        stack, leaves = [], []
        for m in sec_re.finditer(html):          # leaf <section>s (no nested <section>)
            if m.group(0) != "</section>":
                if stack:
                    stack[-1][1] = True
                stack.append([m.start(), False])
            elif stack:
                start, has_child = stack.pop()
                if not has_child:
                    leaves.append((start, m.end()))
        removed = 0
        for start, end in sorted(leaves, reverse=True):   # back-to-front keeps indices valid
            sec = html[start:end]
            if "img-omitted" not in sec:
                continue
            capblob = " ".join(strip_tags(c).strip().lower() for c in cap_re.findall(sec))
            if not capblob:
                continue
            def _drop(mm, _cb=capblob, _sec=sec):
                if _in_comment(_sec, mm.start()):         # never touch a teach:img restore-comment
                    return mm.group(0)
                txt = strip_tags(mm.group(0)).strip().lower()
                key = re.sub(r'^(foto|kilde|source|chart|logo|photo|figur|faksimile|bokomslag)[:\s]*', '', txt)[:30]
                return "" if key and key in _cb else mm.group(0)
            new_sec, k = stand_re.subn(_drop, sec)
            if new_sec != sec:
                removed += sec.count('class="src"') - new_sec.count('class="src"')
                html = html[:start] + new_sec + html[end:]
        if removed:
            deck_html.write_text(html, encoding="utf-8")
            n_decks += 1
            n_creds += removed
    print(f"  · dedup slide credits ← removed {n_creds} duplicate standalone credit(s) across {n_decks} deck(s)")


# Book cover for the installed app's reading view. A full-screen 2:3 illustration at
# the top of book.html with the title overlaid in a scrimmed box over its calm lower
# band; you scroll past it into the text. App-only (gated on html.pwa-app) — the desktop
# web view is unchanged. A wide desktop hero can be layered on later via a <picture>
# landscape source; until then desktop simply shows no cover.
# Two cover crops of the same art, served per viewport: a shorter 3:4 for wide screens
# (short monitors → a 2:3 would letterbox) and the full 2:3 for a tall phone.
BOOK_COVER_SRC = ROOT / "build" / "pwa" / "book-cover.jpg"              # 3:4 — wide screens
BOOK_COVER_PHONE_SRC = ROOT / "build" / "pwa" / "book-cover-phone.jpg"  # 2:3 — phones
BOOK_COVER_TITLE = "Rettsøkonomi"
BOOK_COVER_SUB = "Henrik Sigstad"
_BOOK_COVER_MARKER = "<!-- pwa-book-cover -->"
# Short labels for the wide-cover chapter TOC only (keyed by book anchor) so 20 chapters
# fit two columns without scrolling. Falls back to the full book title when unlisted.
# The book's own chapter titles are unchanged.
BOOK_COVER_TOC_SHORT = {
    "ki-eksamen": "KI til eksamen",
    "nka": "Velferd og NKA",
    "marked": "Tilbud og etterspørsel",
    "omdomme": "Omdømme",
    "straffbart": "Når er noe straffbart?",
    "sivilprosess-insentiver": "Sivilprosess",
    "forretninger-uten-kontrakter": "Uten kontrakter",
}
# The book's parts (the `*` headings in book/book.org) and the chapters under each, used
# to group the cover-page Innhold. KEEP IN SYNC with book.org's part structure.
BOOK_COVER_PARTS = [
    ("Om kurset og boka", [1, 2, 3]),
    ("Grunnlag",          [4, 5, 6, 7, 8, 9, 10]),
    ("Strafferett",       [11, 12, 13]),
    ("Kontraktsrett",     [14, 15, 16]),
    ("Sivilprosess",      [17, 18, 19]),
    ("Oppsummering",      [20]),
]
_BOOK_COVER_BREAK = 641   # px: < → portrait cover; ≥ → wide landing with chapter TOC

# Plain-string CSS (literal braces). Portrait: a full-screen cover page, centred title
# over the calm lower band. Wide (≥break): a full-screen landing — the landscape art on
# the right, a left panel (title + chapter TOC) over a left scrim. Shown on book.html in
# both the installed app and the web view; you scroll past (or click a chapter) to read.
_BOOK_COVER_CSS = """
.pwa-book-cover{position:relative;width:100%;height:100svh;min-height:460px;
  overflow:hidden;margin:0 0 10px;background:#0e3b6d}
.bc-toc-panel{display:none}
.bc-figure{position:relative;width:100%;height:100%}
/* container-type lets the title/subtitle size in cqw (% of the cover image's own
   width), so the cover looks identical on a small and a large screen. */
.bc-figure-inner{position:relative;width:100%;height:100%;container-type:inline-size}
.bc-figure-inner img{position:absolute;inset:0;width:100%;height:100%;
  object-fit:cover;object-position:50% 26%;z-index:0}
.pwa-cover-box{position:absolute;left:0;right:0;z-index:2;
  bottom:calc(84px + env(safe-area-inset-bottom));padding:20px 22px 26px;
  text-align:center;color:#fff;background:linear-gradient(to top,
  rgba(10,22,45,.68),rgba(10,22,45,.3) 62%,rgba(10,22,45,0))}
.pwa-cover-title{font-family:"Iowan Old Style","Palatino Linotype",Palatino,
  "Book Antiqua",Georgia,"Times New Roman",serif;
  font-size:13cqw;font-weight:700;line-height:1.04;letter-spacing:-.005em;
  text-shadow:0 2px 18px rgba(0,0,0,.5)}
.pwa-cover-sub{font-size:3.7cqw;font-weight:600;text-transform:uppercase;
  letter-spacing:.13em;opacity:.92;margin-top:1.4cqw;text-shadow:0 1px 10px rgba(0,0,0,.5)}
.bc-toc-head{font-family:"Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif}
@media (min-width:%BREAK%px){
  /* Split landing: chapter TOC on a solid blue panel (left), the WHOLE portrait cover
     on the right with its title overlaid at the lower end (as in the app). The right
     region is sized to the portrait's 2:3 ratio, so the full illustration shows — the
     top of the scales isn't cropped. */
  .pwa-book-cover{display:flex;align-items:stretch;min-height:0}
  /* TOC panel on the RIGHT (reads better); the portrait cover is the first child, so it
     sits on the left. */
  .bc-toc-panel{display:flex;flex-direction:column;justify-content:safe center;
    flex:0 0 clamp(300px,42%,560px);overflow-y:auto;
    font-size:var(--toc-fs,1.06rem);
    padding:1.5em clamp(22px,2.4vw,44px);color:#fff;
    background:linear-gradient(160deg,#1a5fa6,#0e3b6d)}
  /* All TOC text is sized in em off --toc-fs; a script (fit() in _BOOK_COVER_JS)
     shrinks --toc-fs until the whole Innhold fits the panel, so every chapter shows
     without scrolling on any screen size. */
  /* INNHOLD sits as the first item inside the column flow, so column 2 starts at the
     same height (and the two columns balance to 13/14 rather than 12/14). */
  .bc-toc-head{font-size:1.18em;font-weight:700;
    text-transform:uppercase;letter-spacing:.12em;opacity:.8;margin:0 0 .6em;
    break-after:avoid;break-inside:avoid}
  /* Show the WHOLE portrait (its own 2:3), full height so it fits the screen; the title
     sits OVER the art's calm lower band (where it's designed to go) — not cropped.
     Centred → blue side bands remain where the column is wider than the portrait. */
  .bc-figure{flex:1 1 auto;display:flex;align-items:center;justify-content:center;
    background:#0e3b6d;padding:0}
  /* 3:4 wide crop + matching aspect → object-fit:cover shows the WHOLE image, no crop. */
  .bc-figure-inner{width:auto;height:100%;aspect-ratio:3 / 4;max-width:100%}
  .pwa-cover-box{bottom:8%;padding:14px 22px 16px;
    background:linear-gradient(to top,rgba(10,22,45,.55),rgba(10,22,45,.2) 50%,rgba(10,22,45,0))}
  .pwa-cover-toc{columns:2;column-gap:28px}
  .bc-part{break-inside:avoid}
  .bc-part-head{font-size:.76em;font-weight:700;text-transform:uppercase;
    letter-spacing:.09em;color:#9fc0e8;margin:.82em 0 .2em}
  .bc-part:first-child .bc-part-head{margin-top:0}
  .pwa-cover-toc a{display:block;break-inside:avoid;color:#e7eefb;text-decoration:none;
    font-size:.9em;line-height:1.2;padding:.3em 2px;
    border-bottom:1px solid rgba(255,255,255,.12);
    white-space:nowrap;overflow:hidden;text-overflow:ellipsis;
    transition:color .12s,padding-left .12s}
  .pwa-cover-toc a:hover{color:#fff;padding-left:5px;border-color:rgba(255,255,255,.4)}
  .pwa-cover-toc .bc-n{opacity:.55;margin-right:8px;font-variant-numeric:tabular-nums}
  /* The "Lysbilder" jump sits above the chapter list, set apart in white/bold. */
  .bc-slides-link{display:block;break-inside:avoid;color:#fff;font-weight:700;
    text-decoration:none;padding:clamp(3px,0.75vh,6px) 2px;margin-bottom:clamp(5px,1.1vh,12px);
    border-bottom:1px solid rgba(255,255,255,.35);transition:padding-left .12s}
  .bc-slides-link:hover{padding-left:5px}
}
""".replace("%BREAK%", str(_BOOK_COVER_BREAK))


def _book_cover_toc_html():
    """Chapter list for the wide landing, grouped by the book's parts (a part header
    above its chapters), each chapter linking its #anchor. Draft chapters skipped."""
    try:
        idx = studentsite.chapter_index(CFG)
    except Exception:
        return ""
    drafts = set((getattr(CFG, "_drafts", None)) or [])
    esc = studentsite.esc
    groups = []
    for part_label, nums in BOOK_COVER_PARTS:
        links = []
        for num in nums:
            info = idx.get(str(num)) or {}
            anchor, title = info.get("anchor"), info.get("title")
            if not anchor or not title or anchor in drafts:
                continue
            label = BOOK_COVER_TOC_SHORT.get(anchor, title)
            links.append(f'<a href="#{esc(anchor)}">'
                         f'<span class="bc-n">{esc(str(num))}</span>{esc(label)}</a>')
        if links:
            groups.append(f'<div class="bc-part"><div class="bc-part-head">'
                          f'{esc(part_label)}</div>{"".join(links)}</div>')
    return "".join(groups)


# Hide the book toolkit's floating "Innhold/Contents" pill (.mobile-toc-toggle) while the
# cover fills the screen — the landing already has its own TOC — and reveal it once the
# reader scrolls into the book.
_BOOK_COVER_JS = (
    "(function(){var c=document.querySelector('.pwa-book-cover');if(!c)return;"
    "function sync(){var past=c.getBoundingClientRect().bottom<window.innerHeight*0.5;"
    "document.documentElement.classList.toggle('bc-cover-active',!past);}"
    "window.addEventListener('scroll',sync,{passive:true});"
    "window.addEventListener('resize',sync);sync();"
    # Auto-fit the Innhold TOC: shrink its font (--toc-fs) until it no longer overflows
    # the panel, so every chapter shows without scrolling at any screen size.
    "var p=document.querySelector('.bc-toc-panel');"
    "function fit(){if(!p||!window.matchMedia('(min-width:641px)').matches){"
    "if(p)p.style.removeProperty('--toc-fs');return;}"
    "var fs=1.06,g=0;p.style.setProperty('--toc-fs',fs+'rem');"
    "while(p.scrollHeight>p.clientHeight+1&&fs>0.58&&g++<24){fs-=0.03;"
    "p.style.setProperty('--toc-fs',fs+'rem');}}"
    "window.addEventListener('resize',fit);window.addEventListener('load',fit);fit();"
    "})();"
)


def _book_cover_block():
    esc = studentsite.esc
    toc = _book_cover_toc_html()
    # Open-access: a "Lysbilder" entry at the top of the cover Innhold, jumping to the
    # in-book slide list (#lecture-slides) folded in after the byline.
    slides_link = ('<a class="bc-slides-link" href="#lecture-slides">Lysbilder</a>'
                   if PUBLIC else "")
    toc_panel = (
        '  <div class="bc-toc-panel">\n'
        '    <nav class="pwa-cover-toc" aria-label="Innhold">'
        '<div class="bc-toc-head">Innhold</div>'
        f'{slides_link}{toc}</nav>\n'
        '  </div>\n'
    ) if toc else ""
    return (
        _BOOK_COVER_MARKER + "\n"
        f'<div class="pwa-book-cover" role="img" aria-label="{esc(BOOK_COVER_TITLE)}">\n'
        '  <div class="bc-figure"><div class="bc-figure-inner">\n'
        '    <picture>'
        '<source media="(min-width:641px)" srcset="book-cover.jpg">'
        '<img class="bc-portrait" src="book-cover-phone.jpg" alt=""></picture>\n'
        '    <div class="pwa-cover-box">\n'
        f'      <div class="pwa-cover-title">{esc(BOOK_COVER_TITLE)}</div>\n'
        f'      <div class="pwa-cover-sub">{esc(BOOK_COVER_SUB)}</div>\n'
        '    </div>\n'
        '  </div></div>\n'
        f'{toc_panel}'
        f'</div>\n<style>{_BOOK_COVER_CSS}\n'
        # Hide the floating Contents pill only on the WIDE cover (it has its own TOC panel).
        f'@media (min-width:{_BOOK_COVER_BREAK}px){{'
        'html.bc-cover-active .mobile-toc-toggle{display:none!important}}\n'
        # The toolkit's floating mobile "Back" pill is superseded, so hide it everywhere it
        # could appear (it only exists on book.html): in web view the browser's own back
        # serves, and in the installed app the bottom tab bar's Back does. Rely on those.
        '.mobile-back-button{display:none!important}</style>'
        f'\n<script>{_BOOK_COVER_JS}</script>'
    )


def _inject_book_cover(assemble_dir):
    """Drop the book-cover hero into book.html: a full-screen portrait cover on phones,
    a wide landscape landing with a chapter TOC on wide screens. Idempotent via the cover
    marker; no-ops if the portrait image or book.html is missing (wide image optional)."""
    site = pathlib.Path(assemble_dir)
    book = site / "book.html"
    if not BOOK_COVER_SRC.is_file():
        print(f"  · WARN book cover source missing: {BOOK_COVER_SRC}")
        return
    if not book.is_file():
        return
    import shutil
    shutil.copyfile(BOOK_COVER_SRC, site / "book-cover.jpg")               # 3:4 wide
    if BOOK_COVER_PHONE_SRC.is_file():
        shutil.copyfile(BOOK_COVER_PHONE_SRC, site / "book-cover-phone.jpg")  # 2:3 phone
    txt = book.read_text(encoding="utf-8")
    if _BOOK_COVER_MARKER in txt:
        return
    m = re.search(r"<body[^>]*>", txt, flags=re.IGNORECASE)
    if not m:
        print("  · WARN book cover: no <body> in book.html")
        return
    i = m.end()
    book.write_text(txt[:i] + "\n" + _book_cover_block() + "\n" + txt[i:], encoding="utf-8")
    print("  · book.html ← cover hero (portrait + wide landing w/ chapter TOC)")


def _brand_site(site_dir, b):
    """Inject the institutional course code into the assembled site, in place — the inverse of
    the open-access default. Runs only when build/branding.local.json is present
    (a branded teaching build). The book title stays "Rettsøkonomi"; only the code
    is added, never a retitle."""
    code = b["code"]; code_spaced = b["code_spaced"]
    reps = [
        (f'<title>{PUBLIC_TITLE}</title>', f'<title>{code_spaced} \u00b7 {PUBLIC_TITLE}</title>'),
        ('pwa-cover-sub">', f'pwa-cover-sub">{code} \u00b7 '),
        ('class="course-code">', f'class="course-code">{code_spaced} \u00b7 '),
    ]
    chip = re.compile(r'(class="course">)([^<]*)(</)')
    def _chip(m):
        inner = m.group(2)
        return m.group(1) + (f'{code} \u00b7 {inner}' if inner else code) + m.group(3)
    n = 0
    files = (list(pathlib.Path(site_dir).rglob("*.html")) +
             list(pathlib.Path(site_dir).rglob("*.svg")))
    for q in files:
        t = q.read_text(encoding="utf-8"); o = t
        t = chip.sub(_chip, t)
        for a, bb in reps:
            t = t.replace(a, bb)
        if t != o:
            q.write_text(t, encoding="utf-8"); n += 1
    print(f"  \u00b7 branded {n} file(s) with institutional course code {code}")


def _tidy_open_access(site_dir):
    """Strip the empty-code separators the shared landing template leaves when the
    course code is blank (the open-access default); a branded build re-injects after."""
    idx = pathlib.Path(site_dir) / "index.html"
    if not idx.exists():
        return
    t = idx.read_text(encoding="utf-8"); o = t
    for a, b in (('<title> \u00b7 ', '<title>'),
                 ('class="course-code"> \u00b7 ', 'class="course-code">'),
                 ('<span> \u2014 ', '<span>')):
        t = t.replace(a, b)
    if t != o:
        idx.write_text(t, encoding="utf-8")


def _drop_dev_notes(site_dir):
    """Open-access: internal deck-authoring notes (deck-authoring.md)
    get copied wholesale into decks/; they are not course material and must not ship."""
    dev = 0
    deck_dir = pathlib.Path(site_dir) / "decks"
    if deck_dir.is_dir():
        for q in deck_dir.glob("*.md"):
            q.unlink(); dev += 1
    if dev:
        print(f"  \u00b7 dropped {dev} internal dev-note(s) (not course material)")


def _hide_assignment_decks(site_dir):
    """Open-access: the øving (assignment) decks + their transcripts/PDFs/reading
    dirs are not part of the student-facing book — the live øvinger are delivered on
    Canvas. Their .html sources stay in the repo (slides/reveal/); this only drops
    them from the published site. ELE's assignment decks are the `oving*` family
    (oving1…oving10 + each _solution). They are not in the slides table, so nothing
    links to them; this removes the direct-URL copies too."""
    import shutil
    site = pathlib.Path(site_dir)
    removed = 0
    for pat in ("decks/oving*", "reading/oving*", "decks/assets/oving*"):  # reading/<stem>/ are dirs
        for p in site.glob(pat):
            if p.is_dir():
                shutil.rmtree(p)
                removed += 1
            elif p.is_file():
                p.unlink()
                removed += 1
    print(f"  · hid {removed} øving-deck file(s)/dir(s) from the open-access site")


# Decks presented in class that are course LOGISTICS, not substantive lecture
# content: the course-app walkthrough, the class-rep vote, the mid-term and end-of-
# course evaluations, and the Gemini-Notebook feedback demo. They ride along in a
# session's `slides_extra` (so they stay in the run book), but they do NOT belong in
# the book's "Lysbilder" index or get a per-deck reading page. Keyed by deck stem.
_NON_LECTURE_DECKS = {
    "app",                 # Kursappen — course-app walkthrough
    "klasserepresentant",  # Valg av klasserepresentant
    "evaluering",          # Midtveisevaluering
    "kursevaluering",      # Kursevaluering
    "mna_feedback_demo",   # Tilbakemelding fra Gemini Notebook (demo)
}


def _extra_deck_reading_pages(assemble_dir):
    """The shared builder renders one reading/<stem>.html per session's PRIMARY deck
    (`sess['slides']`). A substantive lecture deck shown only as a `slides_extra`
    (e.g. nka — nytte-kostnadsanalyse, presented alongside the narkotika lecture)
    therefore gets no reading page, and so no transcript button in the in-book list.
    Fill that gap: render a reading page for each deployed slides_extra deck that has
    a slides PDF and transcript coverage, skipping the non-lecture/logistics decks.
    Runs for both builds (the teaching run book's transcript chip also needs the
    page to exist). Idempotent; render_deck_reading_page no-ops without coverage."""
    import studentsite
    site = pathlib.Path(assemble_dir)
    course = studentsite.load_course(CFG)
    primary = {pathlib.Path(s["slides"]).stem
               for s in course.get("sessions", []) if s.get("slides")}
    made, seen = [], set()
    for sess in course.get("sessions", []):
        for e in sess.get("slides_extra", []):
            href = e.get("href")
            if not href:
                continue
            stem = pathlib.Path(href).stem
            # Skip primaries (already rendered), logistics decks, and the øving
            # (assignment) decks — those are Canvas-delivered, not lecture content,
            # and _hide_assignment_decks drops them from the public site anyway
            # (same oving* convention).
            if (stem in seen or stem in primary or stem in _NON_LECTURE_DECKS
                    or stem.startswith("oving") or stem not in CFG.deck_pdfs):
                continue
            seen.add(stem)
            # Only decks actually deployed (the Canvas-only øving decks are not) and
            # with transcript coverage get a page.
            if not (site / "decks" / f"{stem}.html").is_file():
                continue
            if not studentsite.deck_has_transcript(CFG, stem):
                continue
            if studentsite.render_deck_reading_page(CFG, site, stem):
                made.append(stem)
    print(f"  · reading/ ← (slides_extra) {', '.join(made) if made else '(none)'}")


def _inject_slides_into_book(assemble_dir):
    """Open-access: fold the lecture-slide list into the book's front matter (right
    after the author byline, before the first part) and remove the separate slides.html
    page. A multi-column index on a computer (every deck on one screen), one column on a
    phone. Built from the source of truth (docs/course.json via
    studentsite._session_decks), not by scraping a slides.html page — the vendored
    builder no longer emits one. A deck is listed only if its .html is actually deployed
    under decks/, which keeps date-gated solution decks out of the list automatically.
    Idempotent; no-ops if the byline anchor is missing."""
    import html as _html
    import studentsite
    site = pathlib.Path(assemble_dir)
    book = site / "book.html"
    if not book.is_file():
        return
    heading = "Lysbilder"
    course = studentsite.load_course(CFG)
    items, seen = [], set()
    for sess in course.get("sessions", []):
        for label, href in studentsite._session_decks(CFG, course, sess):
            stem = pathlib.Path(href).stem
            if (href in seen or stem in _NON_LECTURE_DECKS
                    or not (site / href).is_file()):
                continue
            seen.add(href)
            rd = site / "reading" / f"{stem}.html"
            txh = (f' <a class="bks-tx" href="reading/{stem}.html" title="Transkript" '
                   f'aria-label="Transkript">\U0001F4DD</a>') if rd.is_file() else ""
            items.append(
                f'    <li><a href="{_html.escape(href)}">{_html.escape(label)}</a>{txh}</li>')
    if not items:
        print("  · WARN slides-in-book: no deployed decks found; lecture-slides list skipped")
        return
    block = (
        '<nav id="lecture-slides" class="book-slides" aria-label="Forelesningslysbilder">\n'
        f"  <h2>{_html.escape(heading)}</h2>\n"
        '  <ul class="book-slides-list">\n' + "\n".join(items) + "\n  </ul>\n"
        "</nav>\n"
        "<style>\n"
        ".book-slides{margin:1.8em 0 2.4em}\n"
        ".book-slides>h2{margin:0 0 .5em}\n"
        # columns:<width> auto-fits as many ~15em columns as the screen allows — 2–3 on a
        # computer so every deck shows without scrolling, 1 on a phone.
        ".book-slides-list{list-style:none;padding:0;margin:0;columns:15em;column-gap:2.4em}\n"
        # Flex row per item: the title grows, the transcript button is pushed to the
        # column's right edge so the 📝 icons line up vertically down each column.
        ".book-slides-list li{break-inside:avoid;margin:.1em 0;padding:.15em 0;line-height:1.3;"
        "display:flex;align-items:baseline;gap:.6em}\n"
        ".book-slides-list li>:first-child{flex:1 1 auto;min-width:0}\n"
        ".book-slides .bks-tx{flex:0 0 auto;margin-left:auto;text-decoration:none;opacity:.55;"
        "font-size:.9em}\n"
        ".book-slides .bks-tx:hover{opacity:1}\n"
        "</style>\n"
    )
    txt = book.read_text(encoding="utf-8")
    if 'class="book-slides"' in txt:
        return
    m = re.search(r'(<p class="book-author">.*?</p>\s*</div>)', txt, re.S)
    if not m:
        print("  · WARN slides-in-book: book-author anchor not found; kept slides.html")
        return
    i = m.end()
    book.write_text(txt[:i] + "\n" + block + txt[i:], encoding="utf-8")
    sp = site / "slides.html"
    if sp.is_file():
        sp.unlink()
    print(f"  · book.html ← in-book Forelesningslysbilder ({len(items)} decks)")


_DROPPED_LINK = re.compile(
    r'<a\b[^>]*\bhref="[^"]*'
    r'(?:exams(?:\.html|/[^"]*)|syllabus\.html|ovinger\.html|problem-sets\.html|runbook\.html'
    r'|slides\.html)'
    r'"[^>]*>(.*?)</a>', re.S)


def _neutralize_dropped_links(site_dir):
    """Open-access: a couple of lecture decks (ki_eksamen, oppsummering) hand-link to
    the practice-exam pages, which the open-access build no longer publishes. Unwrap
    those anchors — keep the visible text, drop the dead href — so no slide carries a
    404. The deck SOURCE is untouched, so the teaching build (which still has the
    exams page) keeps the working links."""
    site = pathlib.Path(site_dir)
    n = 0
    for p in site.rglob("*.html"):
        t = p.read_text(encoding="utf-8")
        t2, k = _DROPPED_LINK.subn(lambda m: m.group(1), t)
        if k:
            p.write_text(t2, encoding="utf-8")
            n += k
    print(f"  · neutralized {n} dead link(s) to dropped pages (open-access build)")


def _drop_empty_ai_section(site_dir):
    """Remove the empty "KI-studieverktøy" panel from the roadmap index when there
    are no ai_tools. studentsite still renders the heading + the "listes her"
    placeholder for an empty ai_tools list, so strip the panel here. Runs for BOTH
    builds; no-op when the panel is populated (the current case — the Gemini Notebook
    bundle ships, so ai_tools is non-empty) or already gone."""
    import re
    idx = pathlib.Path(site_dir) / "index.html"
    if not idx.exists():
        return
    t = idx.read_text(encoding="utf-8")
    m = re.search(r'\s*<section id="ai"[^>]*>.*?</section>', t, re.S)
    if m and "Studieverktøy listes her" in m.group(0):
        idx.write_text(t[:m.start()] + t[m.end():], encoding="utf-8")
        print("  · dropped empty KI-studieverktøy panel (no ai_tools)")


def _pwa_start_at_book(site_dir):
    """Open-access PWA fix. The shared studentsite render already collapses the public
    landing to a book.html redirect and omits the hub/Canvas pages when the public
    toggles are set (cfg.landing="book_toc" + show_exams/show_syllabus/show_assignments/
    show_runbook False) — so no index rewrite or page deletes are needed here any more.
    This only points the installed-app start straight at the book and precaches it, so an
    installed/offline launch opens book.html directly instead of bouncing through the index
    redirect (the SW is network-first, falling back to ./index.html, which would then send
    it to book.html). The shared renderer does not touch the PWA manifest/SW, so this stays
    per-course."""
    site = pathlib.Path(site_dir)
    man = site / "manifest.json"
    if man.exists():
        mt = man.read_text(encoding="utf-8")
        if '"start_url": "./"' in mt:
            man.write_text(mt.replace('"start_url": "./"', '"start_url": "book.html"', 1),
                           encoding="utf-8")
    sw = site / "sw.js"
    if sw.exists():
        st = sw.read_text(encoding="utf-8")
        if "'./book.html'" not in st and "'./index.html'," in st:
            sw.write_text(st.replace("'./index.html',", "'./index.html', './book.html',", 1),
                          encoding="utf-8")
    print("  · PWA start_url → book.html (+ precached) for the open-access build")


def _fix_book_broken_links(site_dir):
    """Repair the two output-relative FILE links the book makes to sibling site
    resources. org's HTML exporter existence-checks file links at export time and,
    under `org-export-with-broken-links` = 'mark, replaces the whole link (text
    included) with a literal "[BROKEN LINK: <path>]" when the target isn't present
    in the source tree during export — which CI's strict org does for these, and a
    laxer local org may not (so this is a no-op locally). The targets are correct
    relative to book.html at the DEPLOYED site root; we just restore the intended
    <a href> + its original link text. No host hard-coded, so it is right in both
    the public and branded builds. No-op when a marker is absent (e.g. local org
    already resolved the link). This is only for genuine site-relative FILE links —
    intra-book [[#custom-id]] cross-refs are handled at the source (the book's
    exam-questions filter), not here.
    """
    book = pathlib.Path(site_dir) / "book.html"
    if not book.exists():
        return
    t = book.read_text(encoding="utf-8")
    repl = {
        # ch03: [[./notebooklm/][siden med Gemini Notebook-kildefiler]]
        "[BROKEN LINK: chapters/notebooklm/]":
            '<a href="notebooklm/">siden med Gemini Notebook-kildefiler</a>',
        # ch01: [[./][kursnettsiden]] — the course site root (index → book.html)
        "[BROKEN LINK: chapters/]":
            '<a href="./">kursnettsiden</a>',
    }
    fixed = 0
    for marker, link in repl.items():
        c = t.count(marker)
        if c:
            t = t.replace(marker, link); fixed += c
    if fixed:
        book.write_text(t, encoding="utf-8")
        print(f"  · repaired {fixed} output-relative book file-link(s)")


# AI/LLM crawlers we explicitly welcome (the materials are CC BY 4.0). A bare
# "User-agent: * / Allow: /" already permits them; naming them is an explicit,
# legible signal for the bots that look for their own user-agent token.
_AI_CRAWLERS = [
    "GPTBot", "ChatGPT-User", "OAI-SearchBot",                 # OpenAI
    "ClaudeBot", "Claude-Web", "Claude-User", "anthropic-ai",  # Anthropic
    "Google-Extended",                                         # Google AI (Gemini)
    "Applebot-Extended",                                       # Apple Intelligence
    "PerplexityBot", "Perplexity-User",                        # Perplexity
    "CCBot",                                                   # Common Crawl (training corpora)
    "Bytespider", "Amazonbot", "cohere-ai", "Meta-ExternalAgent",
    "DuckAssistBot", "YouBot", "Diffbot", "Timpibot",
]


def _enable_indexing(site):
    """Open-access (PUBLIC) build only: make the site crawlable and AI-readable.
    The vendored shared builder (studentsite.py) writes a Disallow:/ robots.txt and
    noindex,nofollow meta for the UNLISTED teaching site; the open-access site wants
    the opposite. Kept here in build_site.py (per-repo, NOT vendored) so a toolkit
    re-sync can never silently re-hide the public site. Flips every noindex meta to
    index,follow and writes robots.txt (allow all + explicit AI welcome + sitemap),
    sitemap.xml and llms.txt (llmstxt.org). NB: for a github.io PROJECT site crawlers
    read robots *rules* from the DOMAIN root, so the per-page meta is the lever that
    actually turns indexing on; this robots.txt is the local, explicit signal."""
    import re as _re
    import xml.sax.saxutils as _x
    site = pathlib.Path(site)

    meta = _re.compile(r'<meta\s+name="robots"\s+content="[^"]*"\s*/?>', _re.I)
    flipped = 0
    for h in site.rglob("*.html"):
        t = h.read_text(encoding="utf-8")
        if "noindex" in t.lower():
            t2 = meta.sub('<meta name="robots" content="index, follow">', t)
            if t2 != t:
                h.write_text(t2, encoding="utf-8")
                flipped += 1

    locs = []
    for h in sorted(site.rglob("*.html")):
        rel = h.relative_to(site).as_posix()
        if rel == "404.html":
            continue
        locs.append(f"{SITE_URL}/" if rel == "index.html" else f"{SITE_URL}/{rel}")
    (site / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{_x.escape(u)}</loc></url>\n" for u in locs)
        + "</urlset>\n", encoding="utf-8")

    robots = ["# Open-access course materials (CC BY 4.0) — crawling and AI use welcome.",
              "User-agent: *", "Allow: /", ""]
    for ua in _AI_CRAWLERS:
        robots += [f"User-agent: {ua}", "Allow: /", ""]
    robots += [f"Sitemap: {SITE_URL}/sitemap.xml", ""]
    (site / "robots.txt").write_text("\n".join(robots), encoding="utf-8")

    (site / "llms.txt").write_text(
        f"# {PUBLIC_TITLE}\n\n"
        f"> {SITE_DESC} Open-access, licensed CC BY 4.0 — free to read, quote and use "
        f"(including for AI training) with attribution.\n\n"
        f"## Content\n"
        f"- [{BOOK_LABEL}]({SITE_URL}/book.html): the full course textbook (single-page HTML).\n\n"
        f"## About\n"
        f"- Site: {SITE_URL}/\n"
        f"- License: CC BY 4.0\n", encoding="utf-8")

    # Structured data (schema.org JSON-LD): lets search engines and AI agents
    # identify the artifact as a freely-licensed higher-ed textbook, not just
    # index its prose. Injected into the book page and the landing redirect.
    import json as _json
    _CCBY = "https://creativecommons.org/licenses/by/4.0/"
    _AUTHOR = {"@type": "Person", "name": "Henrik Sigstad"}
    book_ld = _json.dumps({
        "@context": "https://schema.org",
        "@type": ["Book", "LearningResource"],
        "name": PUBLIC_TITLE,
        "url": f"{SITE_URL}/book.html",
        "description": SITE_DESC,
        "inLanguage": CFG.lang,
        "learningResourceType": "textbook",
        "educationalLevel": "higher education",
        "isAccessibleForFree": True,
        "creativeWorkStatus": "Published",
        "license": _CCBY,
        "author": _AUTHOR,
    }, ensure_ascii=False, indent=2)
    site_ld = _json.dumps({
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": PUBLIC_TITLE,
        "url": f"{SITE_URL}/",
        "inLanguage": CFG.lang,
        "license": _CCBY,
        "author": _AUTHOR,
    }, ensure_ascii=False, indent=2)
    jsonld = 0
    for _name, _ld in (("book.html", book_ld), ("index.html", site_ld)):
        _p = site / _name
        if not _p.exists():
            continue
        _t = _p.read_text(encoding="utf-8")
        if "application/ld+json" in _t or "</head>" not in _t:
            continue
        _p.write_text(_t.replace(
            "</head>",
            f'<script type="application/ld+json">\n{_ld}\n</script>\n</head>', 1),
            encoding="utf-8")
        jsonld += 1

    print(f"  · open-access: indexable (robots allow + AI welcome, sitemap {len(locs)} urls, "
          f"llms.txt, {jsonld} json-ld, {flipped} pages -> index,follow)")


if __name__ == "__main__":
    studentsite.main(CFG)

    # Post-assemble: parse --assemble ourselves (studentsite.main consumes but does
    # not expose it) and drop the deck PDFs into the freshly built site.
    import argparse
    _ap = argparse.ArgumentParser(add_help=False)
    _ap.add_argument("--assemble")
    _known, _ = _ap.parse_known_args()
    if _known.assemble:
        _publish_deck_pdfs(_known.assemble)

        # Give poll-less decks (øving solutions, KI decks) a phone back button.
        _inject_deck_chrome(_known.assemble)

        # Drop standalone credit lines that duplicate an image-omitted placeholder caption.
        _dedup_slide_credits(_known.assemble)

        # PWA prototype: make the assembled site installable to a phone home
        # screen (shared injector, Norwegian strings). Additive and
        # one revert away from gone. Exam tab targets the roadmap's #exam section
        # (Rettsøkonomi has no separate exams page yet).
        import pwa_inject  # noqa: E402  (vendored sibling)

        pwa_inject.inject(
            _known.assemble,
            name=PUBLIC_TITLE if PUBLIC else f"{BRANDING['code']} · Rettsøkonomi",
            short=PUBLIC_SHORT if PUBLIC else BRANDING['code'],
            app_title=PUBLIC_TITLE if PUBLIC else BRANDING['code'],
            cache_prefix="rettsok",
            description=("Åpen lærebok, forelesningslysbilder og transkripsjoner."
                         if PUBLIC else
                         "Forelesningsplan, kursbok, eksamensøvinger og eksamen."),
            # Teaching build: five tabs (Plan · Lysbilder · Øvinger · Kursbok · Eksamen).
            # Open-access build: a single-entry book site — the lecture slides are folded
            # into the book's front matter (see _inject_slides_into_book), so the only tab
            # is the book itself (deck/transcript pages use it to get back).
            tabs=([
                ("book", "Kursbok", "book.html"),
            ] if PUBLIC else [
                ("home", "Plan", "index.html"),
                ("slides", "Lysbilder", "slides.html"),
                ("oving", "Øvinger", "ovinger.html"),
                ("book", "Kursbok", "book.html"),
                ("exam", "Eksamen", "exams.html"),
            ]),
            book_bar={"home": "Hjem" if PUBLIC else "Plan",
                      "toc": "Innhold", "back": "Tilbake"},
            aria_tabs="Kursseksjoner",
            aria_reading="Lesekontroller",
            nudge_html=("Installer kurset: trykk Del-ikonet "
                        "<b>\\u2191\\uFE0E</b> og velg <b>Legg til på Hjem-skjerm</b>."),
            shortcuts=([
                ("Kursbok", "./book.html"),
            ] if PUBLIC else [
                ("Kursbok", "./book.html"),
                ("Eksamen", "./exams.html"),
            ]),
            # Usage analytics (privacy-friendly, cookieless GoatCounter). Register
            # the free site https://rettsok.goatcounter.com (or edit this code), else
            # the beacon 404s harmlessly and no data is collected. book.html also
            # reports which chapters are read. Set to None to turn tracking off.
            goatcounter=(BRANDING.get("goatcounter", "rettsok") if BRANDING else "rettsok"),
        )

        # App-only book cover hero (runs after the PWA shell is in book.html).
        _inject_book_cover(_known.assemble)

        # Repair the book's two output-relative file links (CI's strict org stamps
        # "[BROKEN LINK: …]" on them at export time). Both builds.
        _fix_book_broken_links(_known.assemble)

        # Drop the empty KI-studieverktøy panel if ai_tools is empty — both builds.
        # (No-op now: the Gemini Notebook bundle ships, so ai_tools is populated.)
        _drop_empty_ai_section(_known.assemble)

        # Reading pages for substantive lecture decks that ride as slides_extra (nka):
        # the shared loop only covers each session's primary deck. Both builds; must
        # run before _inject_slides_into_book so the in-book 📝 transcript button shows.
        _extra_deck_reading_pages(_known.assemble)

        # Open-access: strip the displayed institutional course code (runs last, after every
        # injection). Runs for the open-access default; a branded build re-injects the code.
        if PUBLIC:
            _drop_dev_notes(_known.assemble)
            _hide_assignment_decks(_known.assemble)
            _neutralize_dropped_links(_known.assemble)
            # Fold the lecture-slide list into the book's front matter LAST: it lists
            # only decks still deployed under decks/, so the øving decks hidden just
            # above (delivered on Canvas) stay out of the in-book list.
            _inject_slides_into_book(_known.assemble)

        _tidy_open_access(_known.assemble)
        # Open-access: the shared studentsite render already collapses the landing to a
        # book.html redirect and omits the hub/Canvas pages (cfg.landing="book_toc" +
        # show_* False). Only the PWA start_url needs pointing at the book here.
        if PUBLIC:
            _pwa_start_at_book(_known.assemble)
            _enable_indexing(_known.assemble)
        if BRANDING:
            _brand_site(_known.assemble, BRANDING)
