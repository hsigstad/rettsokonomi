#!/usr/bin/env python3
"""
build/build_notebooklm.py — assemble the student-facing NotebookLM source files
for Rettsøkonomi.

Writes a self-contained folder of INDIVIDUAL source files (plus one "download
all" zip and an index.html) that students upload to their own NotebookLM. It is
meant to be run into the assembled site, e.g.

    python3 build/build_site.py --assemble _site
    python3 build/build_notebooklm.py --out _site/notebooklm

so the files ship at <site>/notebooklm/ and nothing generated is committed. The
course book (book_course.pdf) is regenerated from book/book.org on every build,
so it never drifts from the published HTML book. It ships as a PDF, not markdown,
because NotebookLM's citation "View source" scrolls reliably in a PDF (anchored
by page) but fails on a long markdown/text source — see the book block in main().

Why individual files (not just a zip): NotebookLM does NOT overwrite a source
that already exists with the same name. After the first upload, a student who
wants the latest lecture should download only the NEW file(s) since last time,
not re-upload a whole zip (which would duplicate everything). So every source is
offered as its own stably-named file; the zip is only a convenience for the very
first setup.

Current contents are the STATIC materials that exist before teaching starts: the
course book and guide files. Per-DECK lecture materials
are GENERATED here at build time (§5): for each deck (topic) with any transcript,
an annotated PDF (deck slides + the transcript merged across every recording that
taught it) is built from the deck's committed slides PDF; decks with slides but no
transcript yet ship the bare slides PDF. The per-recording transcript .md files
and the slides PDFs live in ai/notebooklm/published/ as the committed INPUTS; the
generated annotated PDFs are never committed. The copyright physical textbook is
never included.
"""
import argparse
import datetime as _dt
import hashlib
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import html
import json
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent

# The per-deck annotated-PDF renderer. Folded into every deck/øving signature so a
# change to the renderer rebuilds the (otherwise-cached) PDFs it produces, without
# needing a manual cache-key bump.
ANNOTATE_SRC = ROOT / "ai" / "notebooklm" / "scripts" / "annotate_slides.py"

# Org blocks that are internal authoring scaffolding, not student-facing content.
# They render visibly in the WIP HTML book but must not reach the NotebookLM
# markdown book. Stripped from the expanded org before pandoc.
STRIP_BLOCKS = ("planbox",)


def _content_sig(inputs):
    """Order-independent content hash of source files/dirs. Uses file CONTENTS,
    never mtime — `git checkout` resets mtimes in CI, so an mtime-based check would
    see everything as changed on every run and never skip anything."""
    items = []
    for p in inputs:
        pp = pathlib.Path(p)
        if pp.is_dir():
            for f in sorted(pp.rglob("*")):
                if f.is_file():
                    items.append((str(f), f.read_bytes()))
        elif pp.is_file():
            items.append((str(pp), pp.read_bytes()))
        else:
            items.append((str(pp), b"<missing>"))
    h = hashlib.sha256()
    for name, data in sorted(items):
        h.update(name.encode())
        h.update(b"\0")
        h.update(hashlib.sha256(data).digest())
    return h.hexdigest()


# How many of the most-recently-updated files to flag as "new" (green) on the index
# page, so students see at a glance which sources changed since they last synced
# their NotebookLM (which never overwrites a same-named source).
GREEN_LATEST = 10


def _git_last_date(paths):
    """Most recent git commit date (YYYY-MM-DD) touching any of `paths` — i.e. when
    an output's SOURCE material last actually changed. This is what the index's
    "Updated" column shows, so students can tell which NotebookLM sources to
    re-download. Derived from git (not file mtime, which `git checkout` resets in
    CI, nor the output bytes, which the PDFs scramble every build). Requires full
    history — CI checks out with fetch-depth: 0. Returns "" if git is unavailable
    or the paths are untracked, so the caller can fall back to the build date."""
    rels = []
    for p in paths:
        try:
            rels.append(str(pathlib.Path(p).resolve().relative_to(ROOT)))
        except ValueError:
            rels.append(str(p))
    try:
        res = subprocess.run(
            ["git", "-C", str(ROOT), "log", "-1", "--format=%cs", "--", *rels],
            capture_output=True, text=True, check=True)
        return res.stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return ""


class _Incr:
    """Incremental-build manifest: skip regenerating an expensive output when the
    content hash of its source inputs (+ this script's own hash as a salt) matches
    the last build AND the output file still exists (restored from the warm CI
    cache). Guards only the expensive outputs (book PDF, per-øving combined PDFs,
    annotated decks); cheap markdown copies are left to regenerate every run.
    Set NBLM_NO_INCREMENTAL=1 for a clean, full rebuild. (Ported from the English course.)"""

    def __init__(self, out):
        self.enabled = os.environ.get("NBLM_NO_INCREMENTAL") != "1"
        self.mpath = pathlib.Path(out) / ".build_manifest.json"
        self.salt = _content_sig([pathlib.Path(__file__)])  # script change → rebuild all
        try:
            self.old = json.loads(self.mpath.read_text()) if self.enabled else {}
        except Exception:
            self.old = {}
        self.new = {}

    def fresh(self, output, inputs, extra=""):
        """True if `output` exists and its inputs are unchanged since last build.
        Records this run's signature either way — call for EVERY guarded output, or
        commit() will prune it as stale."""
        out = pathlib.Path(output)
        sig = "|".join((_content_sig(inputs), self.salt,
                        hashlib.sha256(extra.encode()).hexdigest()))
        self.new[out.name] = sig
        return self.enabled and out.is_file() and self.old.get(out.name) == sig

    def commit(self, produced_names):
        """Prune outputs no longer produced (so a removed deck/øving doesn't linger
        in the warm cache) and write the manifest."""
        keep = set(produced_names) | {self.mpath.name, "index.html",
                                      "notebooklm_sources.zip"}
        for f in self.mpath.parent.iterdir():
            if f.is_file() and f.name not in keep:
                f.unlink()
                print(f"  · pruned stale {f.name}")
        self.mpath.write_text(json.dumps(self.new, indent=0))


def strip_org_blocks(text, names=STRIP_BLOCKS):
    """Remove #+begin_<name> … #+end_<name> blocks (case-insensitive)."""
    for name in names:
        text = re.sub(
            rf"(?ims)^[ \t]*#\+begin_{name}\b.*?^[ \t]*#\+end_{name}[ \t]*$\n?",
            "", text)
    return text


def clean_markdown(text):
    """Strip pandoc/org artifacts that leak into the converted markdown and show
    as literal clutter in NotebookLM. Removes: heading attribute blocks
    (``## H {#a .unnumbered html_container_class="…"}`` → ``## H``); fenced-div
    markers (``::: examplebox`` … ``:::``), preserving a div's ``data-title`` as a
    bold line; and leaked org keyword lines (``#+PROPERTY:``, ``#+ATTR_HTML:``,
    ``#+CAPTION:``, …). Content inside the divs is kept — only the scaffolding
    markers go."""
    # Heading attribute blocks: "### Heading {…}" -> "### Heading"
    text = re.sub(r"(?m)^(#{1,6} .*?)\s*\{[^}\n]*\}\s*$", r"\1", text)
    # Fenced div openers carrying a title -> keep the title as a bold line.
    text = re.sub(r'(?m)^:::+\s*\{[^}\n]*data-title="([^"]*)"[^}\n]*\}\s*$',
                  r"**\1**", text)
    # Any remaining fenced-div marker line (opener ":::: name" or bare close).
    text = re.sub(r"(?m)^:::+.*$", "", text)
    # Leaked org keyword/property lines (#+PROPERTY:, #+ATTR_*, #+CAPTION: …).
    text = re.sub(r"(?m)^#\+[A-Za-z].*$\n?", "", text)
    # Collapse the blank runs the deletions leave behind.
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip() + "\n"


def clean_md_file(path):
    """Apply clean_markdown to a file in place."""
    p = pathlib.Path(path)
    p.write_text(clean_markdown(p.read_text(encoding="utf-8")), encoding="utf-8")


def run(cmd):
    """Run a command, returning True on success (never raises)."""
    try:
        subprocess.run(cmd, check=True, capture_output=True)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        print(f"  · WARN command failed ({' '.join(map(str, cmd))}): {e}")
        return False


def org_to_md(src, dst, expand_includes=False, strip_blocks=False):
    """Convert an org file to markdown via pandoc. Optionally expand #+INCLUDE
    directives with Emacs first, and strip authoring-only blocks (planbox).
    Returns True on success."""
    src = pathlib.Path(src)
    if not src.exists():
        print(f"  · WARN missing org source: {src}")
        return False
    org_in = src
    tmp = None
    if expand_includes:
        tmp = pathlib.Path(tempfile.mkstemp(suffix=".org")[1])
        ok = run([
            "emacs", "--batch",
            "--eval", "(require 'org)",
            "--eval", "(require 'ox)",
            "--eval", f'(find-file "{src}")',
            "--eval", "(org-export-expand-include-keyword nil)",
            "--eval", f'(write-file "{tmp}")',
        ])
        if not ok or not tmp.exists() or tmp.stat().st_size == 0:
            print(f"  · WARN could not expand includes for {src.name}")
            return False
        org_in = tmp
    if strip_blocks:
        # Rewrite the (expanded) org with scaffolding blocks removed, then pandoc.
        if tmp is None:
            tmp = pathlib.Path(tempfile.mkstemp(suffix=".org")[1])
        tmp.write_text(strip_org_blocks(pathlib.Path(org_in).read_text(
            encoding="utf-8")), encoding="utf-8")
        org_in = tmp
    ok = run(["pandoc", str(org_in), "-f", "org", "-t", "markdown",
              "--wrap=none", "-o", str(dst)])
    if tmp:
        tmp.unlink(missing_ok=True)
    if ok:
        clean_md_file(dst)
        print(f"  · {dst.name} ← {src.relative_to(ROOT)}")
    return ok


# --- HTML → PDF via headless Chromium (replaces the pandoc+xelatex path, so the
#     build needs no texlive). The course book is rendered straight from its HTML
#     (figures + MathJax preserved); markdown sources (øving text) go through
#     pandoc -t html5 --standalone --mathjax first. ---

# Chrome binaries to try, best first (CI's ubuntu-latest has google-chrome-stable).
_CHROME_BINS = ("google-chrome", "google-chrome-stable", "chromium",
                "chromium-browser", "chrome")

# Print CSS: hide the interactive site chrome from the printed book. The real work
# of un-hiding collapsed content is the expand-JS below (CSS alone can't win — the
# collapse rules are !important / inline display:none). .planbox is authoring
# scaffolding that must never reach the NotebookLM book (the old md path stripped
# the org block; here we hide it in print, belt-and-braces even though no planbox
# div currently exists in the HTML).
_BOOK_PRINT_CSS = (
    "<style>@media print{.mobile-back-button,.book-nav,.toc-settings,"
    ".toc-settings-header,.retry-btn,.continue-btn,.feedback-buttons,.box-chevron,"
    ".box-arrow,.exam-question-arrow,.exam-subbox-arrow,.planbox"
    "{display:none !important}}</style>"
)

# Expand-JS: force every collapsible box/exam block open BEFORE Chromium prints,
# else their content is silently dropped. Runs on `load` (after the book's own
# box-building script). Inline !important outranks any author stylesheet regardless
# of specificity; adding the book's own `box-expanded` class covers the max-height
# clip. (Mirrors the English course's verified approach; ELE shares the same box system.)
_BOOK_EXPAND_JS = (
    "<script>window.addEventListener('load',function(){"
    "document.querySelectorAll('.box-content').forEach(function(c){"
    "if(c.parentElement)c.parentElement.classList.add('box-expanded');"
    "c.style.setProperty('display','block','important');"
    "c.style.setProperty('max-height','none','important');"
    "c.style.setProperty('overflow','visible','important');});"
    "document.querySelectorAll('.exam-question-content,.exam-subbox-content,"
    ".question-feedback').forEach(function(c){"
    "c.style.setProperty('display','block','important');"
    "c.style.setProperty('max-height','none','important');});"
    "});</script>"
)


def _find_chrome():
    for b in _CHROME_BINS:
        p = shutil.which(b)
        if p:
            return p
    return None


def html_to_pdf(html_src, dst, expand_boxes=False):
    """Render an HTML file to PDF with headless Chromium. When expand_boxes is set,
    inject the print-CSS + expand-JS so collapsed pedagogical/exam boxes are opened
    before printing. The temp HTML is written as a SIBLING of html_src so relative
    assets (style.css, images) and inline resources resolve identically. Returns
    True only if a non-trivial PDF was produced (never raises)."""
    chrome = _find_chrome()
    if not chrome:
        print("  · WARN no Chrome/Chromium found — cannot render HTML→PDF")
        return False
    html_src = pathlib.Path(html_src)
    if not html_src.is_file():
        print(f"  · WARN missing HTML source: {html_src}")
        return False
    text = html_src.read_text(encoding="utf-8")
    inject = _BOOK_PRINT_CSS + (_BOOK_EXPAND_JS if expand_boxes else "")
    if "</head>" in text:
        text = text.replace("</head>", inject + "</head>", 1)
    else:
        text = inject + text
    fd, tmp_name = tempfile.mkstemp(suffix=".html", dir=str(html_src.parent))
    os.close(fd)
    tmp = pathlib.Path(tmp_name)
    tmp.write_text(text, encoding="utf-8")
    user_data = pathlib.Path(tempfile.mkdtemp())
    dst = pathlib.Path(dst)
    try:
        # --virtual-time-budget caps (not waits) how long the page may run before
        # capture, letting CDN MathJax typeset finish; --no-pdf-header-footer drops
        # the date/URL/page-number furniture. Chrome's exit code is unreliable
        # (harmless dbus/GCM stderr), so success = a non-trivial PDF on disk.
        run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu",
             f"--user-data-dir={user_data}", "--no-pdf-header-footer",
             "--virtual-time-budget=90000",
             "--run-all-compositor-stages-before-draw",
             f"--print-to-pdf={dst}", tmp.resolve().as_uri()])
    finally:
        tmp.unlink(missing_ok=True)
        shutil.rmtree(user_data, ignore_errors=True)
    ok = dst.is_file() and dst.stat().st_size > 2000
    if ok:
        print(f"  · {dst.name} ← {html_src.name} (Chromium PDF)")
    else:
        print(f"  · WARN Chromium produced no usable PDF for {html_src.name}")
    return ok


def md_to_pdf(md_src, dst, title=None):
    """Render markdown → PDF with NO texlive: pandoc builds a standalone HTML page
    (MathJax for any math), then headless Chromium prints it. Images are dropped
    first (NotebookLM extracts a PDF as text — images don't pass through, and a
    missing figure file would only clutter the render). Returns True on success."""
    md_src = pathlib.Path(md_src)
    text = md_src.read_text(encoding="utf-8")
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", text)   # ![alt](src) -> alt
    clean = pathlib.Path(tempfile.mkstemp(suffix=".md")[1])
    clean.write_text(text, encoding="utf-8")
    html_tmp = pathlib.Path(tempfile.mkstemp(suffix=".html")[1])
    args = ["pandoc", str(clean), "-f", "markdown", "-t", "html5", "--standalone",
            "--mathjax", "--toc", "-o", str(html_tmp)]
    if title:
        args += ["--metadata", f"title={title}"]
    ok = run(args)
    clean.unlink(missing_ok=True)
    if ok:
        ok = html_to_pdf(html_tmp, dst, expand_boxes=False)
    html_tmp.unlink(missing_ok=True)
    return ok


def concat_pdfs(parts, dst):
    """Concatenate the PDF files in `parts` (in order) into `dst` via pymupdf.
    Non-existent parts are skipped. Returns True if `dst` was written. On a concat
    error, falls back to copying the first part alone so the source still ships."""
    parts = [pathlib.Path(p) for p in parts if p and pathlib.Path(p).is_file()]
    if not parts:
        return False
    if len(parts) == 1:
        shutil.copy(parts[0], dst)
        return True
    try:
        import pymupdf
        doc = pymupdf.open()
        for p in parts:
            with pymupdf.open(str(p)) as src:
                doc.insert_pdf(src)
        doc.save(str(dst), deflate=True, garbage=4)
        doc.close()
        return True
    except Exception as e:
        print(f"  · WARN pdf concat failed ({dst.name}): {e}; shipping first part only")
        try:
            shutil.copy(parts[0], dst)
            return True
        except Exception:
            return False


def load_deck_tools():
    """Import the sibling site builders used to render per-deck annotated PDFs
    (shared by the eksamensøving fold in §4c and the lecture decks in §5). Returns
    (build_site, studentsite, annotate_slides, cfg, course, deck_pdfs); every entry
    is None if the import fails, so deck rendering silently degrades rather than
    aborting the whole build."""
    sys.path.insert(0, str(ROOT / "build"))
    sys.path.insert(0, str(ROOT / "ai" / "notebooklm" / "scripts"))
    try:
        import build_site          # sibling: supplies CFG + DECK_PDF_SOURCES
        import studentsite          # shared builder: per-deck merge
        import annotate_slides      # per-deck annotated-PDF renderer
    except Exception as e:
        print(f"  · WARN per-deck materials unavailable (import failed: {e})")
        return (None, None, None, None, None, None)
    cfg = build_site.CFG
    course = studentsite.load_course(cfg)
    return (build_site, studentsite, annotate_slides, cfg, course,
            build_site.DECK_PDF_SOURCES)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "build" / "notebooklm_out"),
                    help="output folder (default build/notebooklm_out; "
                         "use _site/notebooklm when writing into the site)")
    args = ap.parse_args()

    out = pathlib.Path(args.out)
    # Incremental: do NOT wipe the output dir — the warm CI cache restores prior
    # PDFs + the manifest here, and unchanged expensive outputs are reused (see
    # _Incr). A clean rebuild only happens under NBLM_NO_INCREMENTAL=1. commit()
    # prunes outputs no longer produced, so the dir never accumulates cruft.
    if os.environ.get("NBLM_NO_INCREMENTAL") == "1" and out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)
    INCR = _Incr(out)

    # (filename, label, group) tuples actually produced, for the index + zip.
    # group is "core" (static materials), "oving" (eksamensøving oppgave +
    # løsningsforslag, released over the term) or "lecture" (per-lecture
    # transcripts/slides, added over term).
    produced = []

    # Per-file "last updated" dates for the index, from the git history of each
    # output's SOURCE file(s) — the real date the material last changed, not this
    # build's date. Falls back to today only when git can't answer.
    date_of = {}
    build_date = _dt.date.today().isoformat()

    def note(fname, label, group="core", date_sources=None):
        produced.append((fname, label, group))
        date_of[fname] = (_git_last_date(date_sources) if date_sources else "") \
            or build_date

    # Chromium is now load-bearing for EVERY NotebookLM PDF (course book + per-øving).
    # If no browser is found the build still succeeds — each PDF degrades to a
    # markdown fallback — but that silent downgrade would hide a runner misconfig,
    # so shout once, loudly, up front. (Post-deploy sanity check: the live
    # /notebooklm/book_course.pdf should be megabytes, not kilobytes.)
    if _find_chrome() is None:
        print("  · !!! WARN no Chrome/Chromium found — ALL NotebookLM PDFs will fall "
              "back to markdown. Install google-chrome-stable/chromium on the runner.")

    # 1) Course book -> a single PDF, rendered from the HTML book by headless
    #    Chromium (NO texlive). book/book-html.html is the gated STUDENT build that
    #    CI regenerates (export_to_html.sh --gate) just before this step, so figures
    #    and MathJax are preserved and release-gated solutions are already OMITTED.
    #    The collapsible pedagogical/exam boxes are force-expanded before printing
    #    (expand_boxes=True) so their content is not silently dropped.
    #
    #    Why PDF, not markdown: NotebookLM anchors a citation in a PDF by PAGE and
    #    "View source" scrolls there reliably; the same content as one long markdown
    #    source does NOT scroll (verified 2026-08-18). A single PDF is also just one
    #    source, which matters under NotebookLM's 50-source cap.
    #
    #    Fallbacks keep the book from ever going missing WITHOUT needing xelatex:
    #    render the org→md book as a standalone HTML page → PDF (also Chromium);
    #    only if even that fails do we ship the cleaned markdown.
    book_html = ROOT / "book" / "book-html.html"
    book_pdf = out / "book_course.pdf"
    # Key on the book's .org SOURCES, not the derived book-html.html — the HTML
    # carries a volatile export timestamp that would never match run-to-run.
    book_srcs = sorted((ROOT / "book").rglob("*.org"))
    if book_html.is_file() and INCR.fresh(book_pdf, book_srcs):
        note("book_course.pdf", "Kursboka (hele boka), som PDF.",
             date_sources=book_srcs)
        print("  · book_course.pdf reused (unchanged)")
    elif book_html.is_file() and html_to_pdf(book_html, book_pdf, expand_boxes=True):
        note("book_course.pdf", "Kursboka (hele boka), som PDF.",
             date_sources=book_srcs)
    else:
        tmp_book = pathlib.Path(tempfile.mkstemp(suffix=".md")[1])
        if org_to_md(ROOT / "book" / "book.org", tmp_book, expand_includes=True,
                     strip_blocks=True):
            if md_to_pdf(tmp_book, out / "book_course.pdf",
                         title="Rettsøkonomi — Kursbok for Rettsøkonomi"):
                note("book_course.pdf", "Kursboka (hele boka), som PDF.",
                     date_sources=book_srcs)
            else:
                shutil.copy(tmp_book, out / "book_course.md")
                note("book_course.md", "Kursboka (hele boka), i markdown.",
                     date_sources=book_srcs)
                print("  · WARN book PDF build failed — shipped book_course.md fallback")
        tmp_book.unlink(missing_ok=True)

    # 2) Guide files (already markdown) -> guide_<name>.md. ELE's foundations
    #    toolkit lives here too (ai/notebooklm/foundations_toolkit.md).
    guide_desc = {
        "how_to_use_notebooklm.md": "Slik bruker du Gemini Notebook i dette kurset.",
        "exam_format.md": "Eksamensformatet og hva et godt svar ser ut som.",
        "foundations_toolkit.md": "Verktøykassa: kursets analytiske rammeverk.",
        "solution_generator_guide.md": "Hvordan AI-en skal lage løsningsforslag.",
        "feedback_guide.md": "Hvordan AI-en skal gi tilbakemelding på svarene dine.",
        "notes_on_past_exams.md": "Merknader om hvordan du leser tidligere eksamener.",
    }
    for f in sorted((ROOT / "ai" / "notebooklm").glob("*.md")):
        dst = out / f"guide_{f.name}"
        shutil.copy(f, dst)
        clean_md_file(dst)
        note(dst.name, guide_desc.get(f.name, "Veiledningsfil."), date_sources=[f])
        print(f"  · {dst.name} ← ai/notebooklm/{f.name}")

    # 3) Syllabus -> markdown
    syllabus_org = ROOT / "syllabus" / "syllabus.org"
    if org_to_md(syllabus_org, out / "syllabus.md"):
        note("syllabus.md", "Emnebeskrivelsen (pensum, undervisning, eksamen).",
             date_sources=[syllabus_org])

    # 4a) Real past year-exams (org sources) -> paired markdown, à la the English course.
    #     The COMMENT solution-draft subtrees in exam.org are dropped by pandoc,
    #     so exam<YEAR>.md is the clean question set; exam<YEAR>_solution.md is the
    #     graded example solution from exam_solution.org.
    for year in ("2024", "2025"):
        yd = ROOT / "exams" / year
        if org_to_md(yd / "exam.org", out / f"exam{year}.md"):
            note(f"exam{year}.md", f"Tidligere eksamen {year} — oppgaver.",
                 date_sources=[yd / "exam.org"])
        if org_to_md(yd / "exam_solution.org", out / f"exam{year}_solution.md"):
            note(f"exam{year}_solution.md", f"Tidligere eksamen {year} — løsningsforslag.",
                 date_sources=[yd / "exam_solution.org"])

    # 4a') Øvelseseksamen (the reusable practice exam) -> paired markdown, same shape
    #      as §4a. Lives in exams/ovelseseksamen/ (year-agnostic, reused each delivery),
    #      so it is NOT caught by the year loop above and must be listed explicitly.
    oe = ROOT / "exams" / "ovelseseksamen"
    if org_to_md(oe / "ovelseseksamen.org", out / "ovelseseksamen.md"):
        note("ovelseseksamen.md", "Øvelseseksamen — oppgaver.",
             date_sources=[oe / "ovelseseksamen.org"])
    if org_to_md(oe / "ovelseseksamen_solution.org", out / "ovelseseksamen_solution.md"):
        note("ovelseseksamen_solution.md", "Øvelseseksamen — løsningsforslag.",
             date_sources=[oe / "ovelseseksamen_solution.org"])

    # 4b) Additional curated past-exam material (already markdown, public).
    #     solutions.md and eksempel_oppgaver.md are LEGACY monolithic sets that
    #     duplicate the per-exam (§4a) and per-øving (§4c) sources — with a stale,
    #     divergent øving numbering — so they inflate the source count AND give
    #     NotebookLM a second, conflicting copy of each øving. konkurs.md is the
    #     2024 "Konkurs" exam trimmed to 3 of its 4 questions — duplicating §4a's
    #     exam2024 — so it is skipped too; the solution-generator guide now cites
    #     exam2024_solution.md for the nytte-kostnadstabell / numbered-conclusion
    #     style. Skip all three; nothing else currently lives here.
    pe = ROOT / "exams" / "past_exams"
    LEGACY_SKIP = {"solutions.md", "eksempel_oppgaver.md", "konkurs.md"}
    if pe.is_dir():
        for f in sorted(pe.glob("*.md")):
            if f.name in LEGACY_SKIP:
                print(f"  · skip legacy duplicate {f.name} (superseded by §4a/§4c)")
                continue
            shutil.copy(f, out / f.name)
            clean_md_file(out / f.name)
            kind = "løsningsforslag" if "solution" in f.stem.lower() else "oppgaver/eksempler"
            note(f.name, f"Eksamensmateriale: {f.stem.replace('_solution', '')} — {kind}.",
                 date_sources=[f])
            print(f"  · {f.name} ← exams/past_exams/{f.name}")

    # 4c) Weekly eksamensøvinger (question + example solution), released together with
    #     the solution on the site. Inclusion MIRRORS studentsite._entry_sol_visible so
    #     the downloadable bundle and the site release in lockstep — keep the two gates
    #     in sync: `by_date` mode → on/after the øving's SOLUTION session date (the
    #     lecture where it is covered); `explicit` mode → the per-øving solution_released
    #     flag. Either way a released solution implies a public question, so we bundle
    #     both (question = the context the solution answers). Group "lecture" so they
    #     land in the progressive over-the-term section, like the per-deck materials.
    try:
        course_cfg = json.loads((ROOT / "docs" / "course.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        course_cfg = {}
        print(f"  · WARN eksamensøvinger skipped (course.json unreadable: {e})")
    sol_mode = (course_cfg.get("solutions") or {}).get("mode", "by_date")
    sess_by_n = {s.get("n"): s for s in course_cfg.get("sessions", [])}
    try:
        from zoneinfo import ZoneInfo
        _today = _dt.datetime.now(ZoneInfo("Europe/Oslo")).date()
    except Exception:
        _today = _dt.date.today()

    def _oving_solution_released(ov):
        if sol_mode == "explicit":
            return bool(ov.get("solution_released"))
        sess = sess_by_n.get(ov.get("solution")) or {}
        try:
            return _today >= _dt.date.fromisoformat(sess["date"])
        except (KeyError, ValueError):
            return False

    # Deck-rendering tools, shared with §5 (lecture decks). Loaded once here so the
    # øving fold below can pull each øving's annotated discussion deck.
    build_site, studentsite, annotate_slides, cfg, course, deck_pdfs = load_deck_tools()

    # One combined PDF per released øving: oppgave + løsningsforslag (as selectable
    # text) followed by the øving's annotated discussion deck(s) when a transcript
    # exists. This replaces the previous 2-markdown-files-plus-standalone-decks
    # layout — it keeps each øving a single, per-øving-citable source and holds the
    # whole set well under NotebookLM's 50-source cap. Deck stems folded in are
    # recorded in `consumed_oving_stems` so §5 does not also emit them standalone.
    consumed_oving_stems = set()
    qdir = ROOT / "assignments" / "questions"
    for ov in course_cfg.get("ovinger", []):
        slug, n = ov.get("slug"), ov.get("n")
        if not (slug and _oving_solution_released(ov)):
            continue
        base = f"oving{n}_{slug}"
        oppgave_org = qdir / f"{slug}.org"
        losning_org = qdir / f"{slug}_solution.org"
        if not (oppgave_org.is_file() or losning_org.is_file()):
            continue

        # Gather the øving's annotated discussion deck(s) to fold in — those with a
        # transcript. EVERY øving deck stem is marked consumed (so §5 never emits it
        # standalone), whether or not it has a transcript yet. We read the merged
        # transcript here once, and reuse those texts both for the incremental
        # signature and for rendering below.
        fold = []   # (stem, pdf_src, texts)
        if studentsite is not None:
            for field in ("slides", "solution_slides"):
                sl = ov.get(field)
                if not sl:
                    continue
                stem = pathlib.Path(sl).stem
                consumed_oving_stems.add(stem)
                src = deck_pdfs.get(stem)
                if not src:
                    continue
                pdf_src = ROOT / str(src)
                if not pdf_src.is_file():
                    continue
                entries, covered = studentsite.deck_merged_transcript(cfg, stem)
                if covered:
                    fold.append((stem, pdf_src, [e["text"] for e in entries]))

        oving_pdf = out / f"{base}.pdf"
        label = (f"Eksamensøving {n}: {slug} — oppgave, løsningsforslag"
                 + (" og slides (med transkript)" if fold else "") + ".")
        # Incremental signature: the oppgave/løsning .org sources + every folded
        # deck's slides PDF (+ the renderer), with the merged transcript TEXT as
        # `extra` (None→"" so coverage/transcript edits are captured without a
        # TypeError on join).
        sig_inputs = [oppgave_org, losning_org] + [pf for _, pf, _ in fold]
        if fold:
            sig_inputs.append(ANNOTATE_SRC)
        # Date sources = the content (oppgave/løsning orgs + folded deck PDFs), minus
        # the renderer — a renderer edit isn't a content change students re-download for.
        oving_date_srcs = [oppgave_org, losning_org] + [pf for _, pf, _ in fold]
        sig_extra = "\n\f\n".join(
            "\n\f\n".join(t or "" for t in texts) for _, _, texts in fold)
        if INCR.fresh(oving_pdf, sig_inputs, extra=sig_extra):
            note(f"{base}.pdf", label, group="oving", date_sources=oving_date_srcs)
            print(f"  · {base}.pdf reused (unchanged)")
            continue

        # a) oppgave + løsning -> one combined markdown -> text PDF
        tmp_q = pathlib.Path(tempfile.mkstemp(suffix=".md")[1])
        tmp_s = pathlib.Path(tempfile.mkstemp(suffix=".md")[1])
        have_q = org_to_md(oppgave_org, tmp_q)
        have_s = org_to_md(losning_org, tmp_s)
        sections = []
        if have_q:
            sections.append(f"# Eksamensøving {n}: {slug} — oppgave\n\n"
                            + tmp_q.read_text(encoding="utf-8"))
        if have_s:
            sections.append(f"# Eksamensøving {n}: {slug} — løsningsforslag\n\n"
                            + tmp_s.read_text(encoding="utf-8"))
        tmp_q.unlink(missing_ok=True)
        tmp_s.unlink(missing_ok=True)
        if not sections:
            continue
        tmp_c = pathlib.Path(tempfile.mkstemp(suffix=".md")[1])
        tmp_c.write_text("\n\n".join(sections), encoding="utf-8")

        parts = []
        text_pdf = pathlib.Path(tempfile.mkstemp(suffix=".pdf")[1])
        if md_to_pdf(tmp_c, text_pdf, title=f"Eksamensøving {n}: {slug}"):
            parts.append(text_pdf)
        else:
            md_dst = out / f"{base}.md"
            shutil.copy(tmp_c, md_dst)
            note(f"{base}.md",
                 f"Eksamensøving {n}: {slug} — oppgave + løsningsforslag.",
                 group="oving", date_sources=[oppgave_org, losning_org])
            print(f"  · {base}.md (PDF-verktøy utilgjengelig — markdown-fallback)")
            tmp_c.unlink(missing_ok=True)
            text_pdf.unlink(missing_ok=True)
            continue
        tmp_c.unlink(missing_ok=True)

        # b) render + fold in the annotated discussion deck(s) gathered above.
        for stem, pdf_src, texts in fold:
            deck_pdf = pathlib.Path(tempfile.mkstemp(suffix=".pdf")[1])
            try:
                annotate_slides.build_from_texts(
                    str(pdf_src), texts, str(deck_pdf), dpi=130)
                parts.append(deck_pdf)
                print(f"  · {base}.pdf ⊕ {stem} (annotert deck flettet inn)")
            except Exception as e:
                print(f"  · WARN deck {stem} for {base} failed: {e}")
                deck_pdf.unlink(missing_ok=True)

        # c) concatenate text + decks into one per-øving source PDF.
        if concat_pdfs(parts, oving_pdf):
            note(f"{base}.pdf", label, group="oving", date_sources=oving_date_srcs)
            print(f"  · {base}.pdf ← {len(parts)} del(er)")
        for p in parts:
            pathlib.Path(p).unlink(missing_ok=True)

    # 5) Per-DECK lecture materials, GENERATED at build time. The OUTPUT unit is
    #    the deck (topic), not the recording: for each deck with any transcript we
    #    build <deckstem>_annotated.pdf from the deck's slides PDF + the transcript
    #    merged across ALL recordings that taught it (studentsite.deck_merged_
    #    transcript). It shows every deck slide — transcript on the parts taught so
    #    far, a blank note on the rest (e.g. narkotika 1–28 filled, 29–44 blank
    #    until the topic is taught). Decks whose slides PDF exists but that have no
    #    transcript yet ship the bare <deckstem>_slides.pdf. Nothing is committed;
    #    all of it is regenerated on every build. Ordered by course sequence (deck
    #    order from course.json sessions). The deck⇄slidesPDF map and the course
    #    config are reused from the sibling build_site.py (DECK_PDF_SOURCES / CFG),
    #    loaded once by load_deck_tools() above (also used by the §4c øving fold).
    if build_site is not None:
        # deck order = first appearance of each deck in sessions. A session's
        # primary `slides` AND its `slides_extra` decks all count — a multi-deck
        # lecture (one recording spanning several decks) must turn every deck it
        # taught into a NotebookLM source, not just the primary one. Øving decks
        # already folded into a per-øving PDF in §4c are skipped here.
        ordered, seen = [], set()
        for sess in course.get("sessions", []):
            decks = [sess.get("slides")]
            decks += [ex.get("href") for ex in sess.get("slides_extra", [])]
            for sl in decks:
                if not sl:
                    continue
                stem = pathlib.Path(sl).stem
                if stem in consumed_oving_stems:
                    continue
                if stem in deck_pdfs and stem not in seen:
                    seen.add(stem)
                    ordered.append((stem, sess))
        # Kilde-etiketten er dekkets EGET navn — tittelen på første lysbilde (<h1>),
        # f.eks. "Narkotikasalg" — kort og dekk-spesifikk, ikke den brede økt-tittelen
        # eller den gamle "{tittel}/{stem}: lysbilder + transkript …"-teksten.
        # intro-dekket åpner på kurstittel-lysbildet, så det overstyres.
        DECK_LABEL_OVERRIDE = {"intro": "Introduksjon"}
        for stem, sess in ordered:
            pdf_src = ROOT / str(deck_pdfs[stem])
            if not pdf_src.is_file():
                print(f"  · WARN deck {stem}: missing slides PDF {pdf_src}")
                continue
            entries, covered = studentsite.deck_merged_transcript(cfg, stem)
            label = (DECK_LABEL_OVERRIDE.get(stem)
                     or studentsite._deck_title(cfg, stem)
                     or (sess.get("title") or stem).split(":")[0].strip())
            if covered:
                texts = [e["text"] for e in entries]
                out_pdf = out / f"{stem}_annotated.pdf"
                # Signature: the slides PDF + the renderer, with the merged
                # transcript TEXT as `extra` (captures transcript/coverage edits).
                extra = "\n\f\n".join(t or "" for t in texts)
                if INCR.fresh(out_pdf, [pdf_src, ANNOTATE_SRC], extra=extra):
                    note(f"{stem}_annotated.pdf", label, group="lecture",
                         date_sources=[pdf_src])
                    print(f"  · {stem}_annotated.pdf reused (unchanged)")
                    continue
                try:
                    n_pages = annotate_slides.build_from_texts(
                        str(pdf_src), texts, str(out_pdf), dpi=130)
                    note(f"{stem}_annotated.pdf", label, group="lecture",
                         date_sources=[pdf_src])
                    print(f"  · {stem}_annotated.pdf ← {pdf_src.name} "
                          f"({n_pages} sider, transkript flettet inn)")
                except Exception as e:
                    print(f"  · WARN annotated PDF for {stem} failed: {e}")
            else:
                slides_pdf = out / f"{stem}_slides.pdf"
                if INCR.fresh(slides_pdf, [pdf_src]):
                    print(f"  · {stem}_slides.pdf reused (unchanged)")
                else:
                    shutil.copy(pdf_src, slides_pdf)
                    print(f"  · {stem}_slides.pdf ← {pdf_src.name} (kun lysbilder)")
                note(f"{stem}_slides.pdf", label, group="lecture",
                     date_sources=[pdf_src])

    if not produced:
        print("✗ no NotebookLM sources produced (missing tools/inputs?)")
        return 1

    # Record this run's signatures and prune any outputs no longer produced (e.g. a
    # retired deck or an un-released øving) so the warm cache never ships stale files.
    INCR.commit([fname for fname, _, _ in produced])

    # 6) "Download all" zip for first-time setup
    zip_name = "notebooklm_sources.zip"
    zip_path = out / zip_name
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for fname, _, _ in produced:
            z.write(out / fname, fname)
    # GitHub hard-rejects any file > 100 MB on the gh-pages push, which fails the
    # ENTIRE site deploy (not just NotebookLM). The zip is only a first-time
    # convenience — the individual stably-named files below are the real mechanism
    # (NotebookLM de-dups by filename). If the aggregate would break the push, drop
    # it and fall back to individual downloads so the site still deploys.
    GH_MAX = 95 * 1024 * 1024
    zsize = zip_path.stat().st_size
    if zsize > GH_MAX:
        zip_path.unlink()
        zip_name = None
        print(f"  · {zip_name} SKIPPED — aggregate {zsize/1e6:.0f} MB exceeds GitHub's "
              f"100 MB limit; shipping {len(produced)} individual files only")
    else:
        print(f"  · notebooklm_sources.zip ← {len(produced)} files ({zsize/1e6:.0f} MB)")

    # 7) index.html
    # Flag the GREEN_LATEST most-recently-updated files on the index; ties broken by
    # filename so the set is deterministic.
    green = {f for f, _ in sorted(((f, date_of.get(f, build_date))
                                   for f, _, _ in produced),
                                  key=lambda kv: (kv[1], kv[0]),
                                  reverse=True)[:GREEN_LATEST]}
    (out / "index.html").write_text(
        render_index(produced, zip_name, date_of, green), encoding="utf-8")
    print(f"✓ NotebookLM-kildefiler → {out}  ({len(produced)} filer)")
    return 0


def render_index(produced, zip_name, date_of=None, green=None):
    date_of = date_of or {}
    green = green or set()

    def rows(group):
        items = [(f, label) for f, label, g in produced if g == group]
        if not items:
            return ""
        # Newest first (tie-break by filename) so recently-changed files surface.
        items.sort(key=lambda t: (date_of.get(t[0], ""), t[0]), reverse=True)
        out_rows = []
        for f, label in items:
            cls = ' class="new"' if f in green else ""
            badge = ' <span class="badge">oppdatert</span>' if f in green else ""
            out_rows.append(
                f'    <tr{cls}><td><a href="{html.escape(f)}" download>'
                f'{html.escape(f)}</a>{badge}</td>'
                f'<td class="date">{html.escape(date_of.get(f, ""))}</td>'
                f'<td>{html.escape(label)}</td></tr>'
            )
        return "\n".join(out_rows)

    def table(group):
        body = rows(group)
        if not body:
            return ""
        return ('<table>\n<thead><tr><th>Fil</th><th>Oppdatert</th>'
                '<th>Beskrivelse</th></tr></thead>\n<tbody>\n'
                f"{body}\n</tbody>\n</table>")

    core_rows = table("core")
    oving_rows = table("oving")
    oving_section = (
        f"<h2>Eksamensøvinger (oppgaver og løsningsforslag)</h2>\n{oving_rows}\n"
        if oving_rows else ""
    )
    lecture_rows = table("lecture")
    lecture_section = (
        lecture_rows
        if lecture_rows else
        "<p>Ingen ennå — hver forelesnings transkripsjon (og senere slides) legges "
        "til her gjennom semesteret. Etter en forelesning laster du bare ned den "
        "nye filen og legger den til i notatboken din.</p>"
    )
    if zip_name:
        firstrun = (
            "<h2>Førstegangsoppsett</h2>\n"
            "<p>Last ned alt og legg alle filene inn i en ny notatbok:</p>\n"
            f'<a class="zip" href="{html.escape(zip_name)}" download>⬇ Last ned alt (zip)</a>'
        )
    else:
        firstrun = (
            "<h2>Førstegangsoppsett</h2>\n"
            "<p>Last ned <strong>alle filene nedenfor</strong> og legg dem inn i en ny "
            "notatbok. (Samle-zip er utelatt fordi den ble for stor for nettsiden — "
            "last ned enkeltfilene i stedet.)</p>"
        )
    green_n = len(green)
    return f"""<!doctype html>
<html lang="no"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>Gemini Notebook-kildefiler — Rettsøkonomi</title>
<style>
  :root {{ color-scheme: light dark; }}
  body {{ font-family: system-ui, sans-serif; line-height: 1.55; max-width: 46rem;
         margin: 2rem auto; padding: 0 1.1rem; }}
  h1 {{ font-size: 1.5rem; }} h2 {{ font-size: 1.15rem; margin-top: 2rem; }}
  .zip {{ display: inline-block; margin: .6rem 0 1rem; padding: .55rem .9rem;
         border: 1px solid currentColor; border-radius: 8px; text-decoration: none;
         font-weight: 600; }}
  ul {{ padding-left: 1.2rem; }} li {{ margin: .3rem 0; }}
  .note {{ background: rgba(127,127,127,.12); border-radius: 8px; padding: .8rem 1rem; }}
  code {{ background: rgba(127,127,127,.18); padding: .05em .35em; border-radius: 5px; }}
  table {{ border-collapse: collapse; width: 100%; margin: .4rem 0 1rem; }}
  th, td {{ text-align: left; padding: .4rem .6rem; border-bottom: 1px solid rgba(127,127,127,.25);
            vertical-align: top; }}
  th {{ font-size: .8rem; text-transform: uppercase; letter-spacing: .03em; opacity: .7; }}
  td.date {{ white-space: nowrap; font-variant-numeric: tabular-nums; opacity: .8; }}
  tr.new {{ background: rgba(46,160,67,.14); }}
  tr.new td {{ border-bottom-color: rgba(46,160,67,.35); }}
  .badge {{ display: inline-block; margin-left: .4rem; padding: .02em .4em; border-radius: 6px;
            font-size: .68rem; font-weight: 700; text-transform: uppercase; letter-spacing: .03em;
            background: rgba(46,160,67,.9); color: #fff; vertical-align: middle; }}
  .legend {{ font-size: .9rem; opacity: .85; }}
  .legend .swatch {{ display: inline-block; width: .8em; height: .8em; border-radius: 3px;
            background: rgba(46,160,67,.5); vertical-align: middle; margin-right: .25em; }}
</style></head><body>
<h1>Gemini Notebook-kildefiler</h1>
<p>Dette er filene du laster opp til din egen Gemini Notebook for Rettsøkonomi. Se
<a href="../book.html#ki-eksamen">KI til eksamensforberedelse</a> i kursboka for
hvordan du setter det opp.</p>

{firstrun}

<h2>Oppdatere senere</h2>
<div class="note">
Gemini Notebook <strong>erstatter ikke</strong> en kilde som allerede har samme navn.
Etter første opplasting laster du derfor bare ned filene der <strong>Oppdatert</strong>-datoen
er nyere enn sist du synkroniserte, og legger til dem — ikke last opp hele zip-filen
på nytt, ellers får du duplikater. De
<span class="legend"><span class="swatch"></span>grønne</span> radene er de {green_n}
sist oppdaterte.
</div>

<h2>Kjernemateriale (enkeltfiler)</h2>
{core_rows}

{oving_section}
<h2>Forelesningstranskripsjoner &amp; slides</h2>
{lecture_section}
</body></html>
"""


if __name__ == "__main__":
    sys.exit(main())
