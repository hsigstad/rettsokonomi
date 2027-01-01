#!/usr/bin/env python3
"""Build an annotated slides PDF = each slide (flattened image) + its aligned
transcript underneath, one section per slide.

The slide is embedded as a FLATTENED IMAGE (a rasterized pixmap, not vector),
so NotebookLM shows the slide picture but can NOT re-extract its text. The only
selectable text on each page is that slide's transcript, so a single annotated
PDF replaces both the slides PDF and the transcript .md as a NotebookLM source
without duplicating the slide text.

Usage: annotate_slides.py <slides.pdf> <transcript.md> <out.pdf> [--part 1] [--dpi 130]

Transcript md sections are '## Lysbilde N[-M] — Title' (Rettsøkonomi, Norwegian) or
'## Slide N[-M] - Title' (the English course, English); parse_md accepts BOTH keywords so
the same file drives both courses.

The core is exposed as build(slides_pdf, transcript_md, out_pdf, part, dpi) so
`build/build_notebooklm.py` imports and calls it directly; main() just parses argv.
"""
import re, sys
import pymupdf  # fitz

PAGE_W, PAGE_H = 595.0, 842.0      # A4 portrait, points
M = 42.0                            # margin
HEAD_FS, LABEL_FS, BODY_FS = 13, 10.5, 10.5
LEADING = 14.0
FONT = "helv"

def parse_md(path, part=1):
    """Parse one Del of a transcript md.

    Returns (sections, last) where:
      * sections = {first_slide_number: (header_title, body_text)}
      * last     = the highest slide/PDF-page number the Del reaches, counting a
                   range '## Lysbilde N–M' through M (so covered-slides-only
                   rendering can extend to the last page of a range).

    The slide number N is the deck's own PDF page number (the md is authored so
    Lysbilde N == page N of that Del's slides PDF). A ranged block 'N–M' is keyed
    to page N (its text lands on the first page of the range); pages N+1..M in the
    range have no text of their own.

    Accepts both '## Lysbilde N — Title' (Rettsøkonomi) and '## Slide N - Title'
    (the English course) section headers — case-insensitive on the keyword — so a single
    generator serves both courses. Also tolerates deeper heading levels
    (e.g. '### Slide N') used when a deck spans multiple lecture dates.
    """
    text = open(path, encoding="utf-8").read()
    # keep only the requested Del if the doc is split into '# Del N'
    dels = re.split(r'(?m)^# Del \d+.*$', text)
    if len(dels) > part:
        text = dels[part]
    out = {}
    last = 0
    # split on '## Lysbilde ...' or '## Slide ...' (keyword case-insensitive)
    chunks = re.split(r'(?mi)^#{2,}\s+(?:Lysbilde|Slide)\s+', text)
    for ch in chunks[1:]:
        line, _, body = ch.partition("\n")
        # 'N' or a range 'N–M' (en-dash/hyphen). The title separator is an em-dash
        # or ' - ', so a bare 'N — Title' does NOT match the range branch (the
        # char after the separator is a letter, not a digit).
        m = re.match(r'([0-9]+)\s*[–\-]\s*([0-9]+)', line.strip())
        if m:
            n, end = int(m.group(1)), int(m.group(2))
        else:
            m = re.match(r'([0-9]+)', line.strip())
            if not m:
                continue
            n = end = int(m.group(1))
        # Title after an em-dash (ELE) or a ' - ' hyphen (MST); unused in the
        # rendered PDF (the slide image already shows the title) but kept for
        # completeness / possible future headers.
        if "—" in line:
            title = line.split("—", 1)[1].strip()
        elif " - " in line:
            title = line.split(" - ", 1)[1].strip()
        else:
            title = line.strip()
        # strip markers/markup we don't want in the PDF text
        body = _clean_body(body)
        out[n] = (title, body)
        last = max(last, end)
    return out, last

def _clean_body(body):
    """Strip markers/markup we don't want in the PDF text: keep the label inside a
    `[Gruppearbeid]`-style marker (drop the backticks), and drop **bold** markers."""
    body = re.sub(r'`\[[^\]]+\]`', lambda x: x.group(0).strip('`'), body)
    body = body.replace("**", "").strip()
    return body

def sanitize(s):
    """Base-14 Helvetica (Latin-1) can't encode em/en dashes -> render as '·'.
    Replace with a plain hyphen so both the visual and the extracted text are clean."""
    return s.replace("—", "-").replace("–", "-").replace("‑", "-")

def wrap(text, width, fs):
    """Greedy word-wrap to a pixel width; returns list of lines. Blank lines kept."""
    lines = []
    for para in text.split("\n"):
        para = para.rstrip()
        if not para:
            lines.append("")
            continue
        words, cur = para.split(), ""
        for w in words:
            trial = (cur + " " + w).strip()
            if pymupdf.get_text_length(trial, fontname=FONT, fontsize=fs) <= width:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
    return lines

def _render_page(out, src, i, body, dpi):
    """Append one page to `out`: slide `i` of the open source doc `src` as a
    flattened image + `body` transcript (or the blank note). `body` is plain text.

    No header: the slide image already shows the title, and slide numbers are
    unstable across deliveries. Page = slide image + transcript only."""
    body = sanitize(body or "")
    text_w = PAGE_W - 2 * M
    top = M
    sh = text_w * 9.0 / 16.0
    slide_rect = pymupdf.Rect(M, top, M + text_w, top + sh)

    page = out.new_page(width=PAGE_W, height=PAGE_H)
    page.draw_rect(slide_rect, color=(0.8, 0.8, 0.8), width=0.6)
    # Embed the slide as a flattened IMAGE (not vector): NotebookLM then shows the
    # slide picture but does NOT re-extract its text, so the only selectable text on
    # the page is the transcript. No duplicated slide text.
    pix = src[i].get_pixmap(dpi=dpi)
    page.insert_image(slide_rect, pixmap=pix)

    y = slide_rect.y1 + 24
    lines = wrap(body if body else "(ingen egen tale registrert for dette lysbildet)",
                 text_w, BODY_FS)
    for ln in lines:
        if y > PAGE_H - M:  # continuation page
            page = out.new_page(width=PAGE_W, height=PAGE_H)
            page.insert_text((M, M + 12), "(fortsettelse)", fontname=FONT,
                             fontsize=LABEL_FS, color=(0.6, 0.6, 0.6))
            y = M + 12 + LEADING + 6
        page.insert_text((M, y), ln, fontname=FONT, fontsize=BODY_FS, color=(0, 0, 0))
        y += LEADING


def _render_del(out, slides_path, sections, last, dpi):
    """Append this Del's pages to the open output document `out`.

    Renders pages 1..last of the deck at `slides_path` (covered-slides-only: last
    is the highest page the Del reached, from parse_md). Each page = the slide as a
    flattened image + its transcript (or the blank note when a page inside 1..last
    has no text of its own — e.g. the trailing pages of a range, or a skipped
    slide). Pages after `last` are omitted entirely.
    """
    src = pymupdf.open(slides_path)
    n_pages = min(last, src.page_count) if last else 0
    for i in range(n_pages):
        n = i + 1
        body = sections[n][1] if n in sections else ""
        _render_page(out, src, i, body, dpi)
    src.close()
    return n_pages


def build_from_texts(slides_path, texts, out_path, dpi=130):
    """Render EVERY page of `slides_path` into an annotated PDF: each page is the
    slide (flattened image) + its transcript. This is the per-DECK entry point —
    unlike build()/build_multi() (which stop at the last covered slide), it renders
    the WHOLE deck so slides not yet taught still appear (with the blank note).

    `texts[i]` is the narration for page i+1 (raw markdown; `**` and `[…]` markers
    are stripped here). None/'' → the blank note. Returns the total page count."""
    out = pymupdf.open()
    src = pymupdf.open(slides_path)
    for i in range(src.page_count):
        body = texts[i] if (texts and i < len(texts) and texts[i]) else ""
        _render_page(out, src, i, _clean_body(body) if body else "", dpi)
    src.close()
    out.save(out_path, deflate=True, garbage=4)
    print(f"wrote {out_path}: {out.page_count} pages (all slides)")
    return out.page_count


def build_multi(decks, md_path, out_path, dpi=130):
    """Render a multi-deck annotated PDF. `decks` is an ORDERED list of slide-PDF
    paths, one per Del the recording touched (Del 1 → decks[0], Del 2 → decks[1],
    …). Each Del renders pages 1..last of its own deck (covered-slides-only), then
    all Dels' pages are concatenated into one out PDF. Returns the total page count.
    """
    out = pymupdf.open()
    for idx, deck in enumerate(decks):
        sections, last = parse_md(md_path, part=idx + 1)
        n = _render_del(out, str(deck), sections, last, dpi)
        print(f"  Del {idx + 1}: {n} page(s) 1..{last} from {deck}")
    out.save(out_path, deflate=True, garbage=4)
    print(f"wrote {out_path}: {out.page_count} pages ({len(decks)} deck(s))")
    return out.page_count


def build(slides_path, md_path, out_path, part=1, dpi=130):
    """Single-deck back-compat wrapper: render one Del (`part`, default 1) of the
    md against one slides PDF, covered-slides-only. For an md with no '# Del', the
    whole document is treated as Del 1. Returns the page count.

    One page per slide up to the last page the Del reached: the slide as a
    flattened image at the top, that slide's transcript below.
    """
    out = pymupdf.open()
    sections, last = parse_md(md_path, part)
    _render_del(out, slides_path, sections, last, dpi)
    out.save(out_path, deflate=True, garbage=4)
    print(f"wrote {out_path}: {out.page_count} pages (1..{last})")
    return out.page_count


def main():
    import argparse
    ap = argparse.ArgumentParser(description="Build an annotated slides PDF.")
    # Single-deck form: annotate_slides.py <slides.pdf> <md> <out> [--part N]
    # Multi-deck form:  annotate_slides.py --decks a.pdf,b.pdf <md> <out>
    ap.add_argument("pos", nargs="*", help="single-deck: <slides> <md> <out>; "
                                           "with --decks: <md> <out>")
    ap.add_argument("--decks", help="ordered, comma-separated slide PDFs (Del 1,Del 2,…)")
    ap.add_argument("--part", type=int, default=1, help="single-deck: which Del to render")
    ap.add_argument("--dpi", type=int, default=130)
    args = ap.parse_args()

    if args.decks:
        decks = [d for d in args.decks.split(",") if d]
        md_path, out_path = args.pos[0], args.pos[1]
        build_multi(decks, md_path, out_path, dpi=args.dpi)
    else:
        slides_path, md_path, out_path = args.pos[0], args.pos[1], args.pos[2]
        build(slides_path, md_path, out_path, part=args.part, dpi=args.dpi)

if __name__ == "__main__":
    main()
