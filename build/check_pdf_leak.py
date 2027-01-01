#!/usr/bin/env python3
"""check_pdf_leak.py — fail if a committed PDF embeds a stripped third-party image.

The public decks have their non-free third-party images stripped to placeholders,
but the NotebookLM slide PDFs under ai/notebooklm/published/ are rendered *from*
the decks and committed as binary inputs. If one is ever regenerated from a
RESTORED (real-image) deck, the copyrighted pixels come back inside the PDF —
invisible to img_strip (it rewrites HTML <img>, not PDFs) and to
check_public_safe.py's image layer (a PDF is not an image file). This guard closes
that gap: it extracts every image from each committed PDF and perceptually hashes
it against the paired private repo's slides-assets/ (the authoritative
"must-not-ship" set), flagging any near-identical match.

A private pixel is treated as free / legitimately public — and so is NOT a
must-not-ship reference — when its basename is ALSO a tracked public image, OR when
it is byte-identical (md5) to any tracked public image (the same free file filed
under two names, e.g. a PD logo reused across decks).

Best-effort: if Pillow/numpy/pdfimages or the private repo are unavailable, it
prints a skip note and exits 0 (so CI without the private repo does not break).
It is meant to run in the PRE-PUSH hook, where both repos and the tools are present.

Exit 0 = clean or skipped; 1 = a stripped third-party pixel is embedded in a PDF.
"""
from __future__ import annotations

import hashlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PRIV = {"rettsokonomi": "ELE3786-private",
        "economic-analysis-of-law": "MST0035-private"}
PDF_GLOB = "ai/notebooklm/published/*.pdf"
RASTER = (".png", ".jpg", ".jpeg", ".webp")
MAX_DIST = 5  # Hamming distance on the 64-bit dHash: <= this means near-identical


def _skip(msg: str) -> int:
    print(f"check_pdf_leak: SKIPPED — {msg}")
    return 0


def main() -> int:
    if not shutil.which("pdfimages"):
        return _skip("pdfimages (poppler-utils) not found")
    try:
        from PIL import Image
        import numpy as np
    except Exception:
        return _skip("Pillow/numpy not installed")

    privdir = ROOT.parent / PRIV.get(ROOT.name, "") / "slides-assets"
    if not privdir.is_dir():
        return _skip(f"private archive not found at {privdir}")

    def dhash(img) -> tuple:
        g = img.convert("L").resize((9, 8), Image.BILINEAR)
        a = np.asarray(g, dtype=np.int16)
        return tuple((a[:, 1:] > a[:, :-1]).flatten())

    def ham(a, b) -> int:
        return sum(x != y for x, y in zip(a, b))

    # public-tracked images are free/legitimate even if mirrored in private —
    # matched by basename, and also by byte-identity (same free file, two names)
    pub_files = subprocess.run(
        ["git", "ls-files", "slides/reveal/assets"], cwd=ROOT,
        capture_output=True, text=True).stdout.split()
    pub = {Path(x).name for x in pub_files}

    def md5(p) -> str:
        return hashlib.md5(Path(p).read_bytes()).hexdigest()

    pub_md5 = set()
    for x in pub_files:
        p = ROOT / x
        if p.suffix.lower() in RASTER and p.is_file():
            try:
                pub_md5.add(md5(p))
            except Exception:
                pass

    refs: dict[str, tuple] = {}
    for f in privdir.rglob("*"):
        if f.suffix.lower() in RASTER and f.name not in pub:
            try:
                if md5(f) in pub_md5:  # byte-identical to a free public image
                    continue
                refs[f.name] = dhash(Image.open(f))
            except Exception:
                pass
    if not refs:
        return _skip("no must-not-ship reference pixels")

    pdfs = subprocess.run(["git", "ls-files", PDF_GLOB], cwd=ROOT,
                          capture_output=True, text=True).stdout.split()
    tmp = Path(tempfile.mkdtemp())
    leaks: list[tuple[str, str, int]] = []
    for pdf in pdfs:
        d = tmp / Path(pdf).stem
        d.mkdir(exist_ok=True)
        subprocess.run(["pdfimages", "-png", str(ROOT / pdf), str(d / "i")],
                       capture_output=True)
        for img in d.glob("*.png"):
            try:
                h = dhash(Image.open(img))
            except Exception:
                continue
            for name, rh in refs.items():
                if ham(h, rh) <= MAX_DIST:
                    leaks.append((pdf, name, ham(h, rh)))
                    break
    shutil.rmtree(tmp, ignore_errors=True)

    if not leaks:
        print(f"check_pdf_leak: OK ({len(pdfs)} PDFs scanned, {len(refs)} reference pixels)")
        return 0
    print("check_pdf_leak: REFUSING — a stripped third-party image is embedded in a PDF:\n",
          file=sys.stderr)
    for pdf, name, dist in leaks:
        print(f"  ✗ {pdf}  embeds ~ {name}  (dHash dist {dist})", file=sys.stderr)
    print("\nRe-render the PDF from the STRIPPED deck "
          "(teach/build/slides_to_pdf.py on the public tree, no img_strip restore),"
          "\nthen re-run. If the image is actually free/own, register it publicly.",
          file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
