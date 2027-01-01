#!/usr/bin/env python3
"""check_public_safe.py — fail if anything that must stay private is tracked.

This repo is PUBLIC and is the instructor's working repo, so every `git add` is a
publish. This guard is the backstop against a tired-evening mistake. It runs in
CI, optionally as a pre-commit check, and — most importantly — as a PRE-PUSH hook:
a push is the moment content goes public, so that is the last place to stop it.
(Activate the hook in a clone with: git config core.hooksPath build/git-hooks)

Layers:

  1. A per-repo denylist of private path globs in `build/private_paths.txt`
     (one glob per line; '#' comments; a trailing '/**' means "this dir and
     everything under it"). This is where the live/upcoming exam and the future
     question bank are declared. BEFORE you start drafting the next delivery's
     exam, add its path here (and to .gitignore) and draft it in the private
     satellite repo — never in this one.

  2. An always-on GDPR check: any tracked CSV whose header names a
     student/candidate id is refused. Not configurable — can't be forgotten.

  3. An always-on image-provenance check: EVERY tracked image file in the repo
     (raster OR svg) must be catalogued in one of the provenance manifests
     (third-party-images.json / ai-images.json / own-images.json), keyed by
     filename. Third-party/AI/own are the only provenances a shipped image can
     have, so an un-catalogued image is how a copyrighted screenshot slips in.
     Two extra rules: (a) an SVG may not embed a real raster (a data:image over a
     spacer, or an external <image> URL) — real pixels belong in a registered
     PNG/JPG, SVGs stay pure vector (that is how a screenshot once hid inside an
     "SVG"); (b) generated build output under build/pwa/ (device icons/splash
     derived from the own app-icon) is exempt as non-authored. To add an image:
     classify it and register it; to ship pixels, use a PNG/JPG, not an SVG.

Run modes:
  python build/check_public_safe.py            # scan all tracked files (CI / pre-push)
  python build/check_public_safe.py --staged   # scan staged files (pre-commit)

Exit 0 = clean, 1 = found something that must not be public.
"""
from __future__ import annotations

import base64
import fnmatch
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DENYLIST = ROOT / "build" / "private_paths.txt"

STUDENT_CSV_HEADER = re.compile(r"\b(student_id|kandidat(nr|nummer)?|candidate_id)\b",
                                re.IGNORECASE)

# Layer 3: every tracked image must have a declared provenance.
ASSETS_DIR = "slides/reveal/assets/"            # where the provenance manifests live
PROVENANCE_MANIFESTS = ("third-party-images.json", "ai-images.json", "own-images.json")
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".tif", ".tiff",
             ".svg", ".ico", ".avif"}
# Generated build output (device icons/splash derived from the own app-icon) is not
# authored content, so it is exempt from provenance registration. Keep this tiny.
GENERATED_IMAGE_PREFIXES = ("build/pwa/",)
EMBED_RASTER_MIN = 1024  # an SVG data:image below this many decoded bytes is a spacer/artifact


def registered_images() -> set[str]:
    """Basenames of every image catalogued in any provenance manifest."""
    names: set[str] = set()
    for m in PROVENANCE_MANIFESTS:
        p = ROOT / ASSETS_DIR / m
        if not p.is_file():
            continue
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for key in data.get("images", {}):
            names.add(Path(key).name)
    return names


def svg_embeds_real_raster(relpath: str) -> bool:
    """True if a tracked SVG carries a meaningful embedded/external raster.

    SVGs are meant to be pure vector. Real pixels belong in a PNG/JPG (which the
    image check then requires to be registered). A data:image embed bigger than a
    spacer, or an external <image> URL, means raster pixels are hiding inside an
    'SVG' — exactly how a copyrighted screenshot slipped in once.
    """
    try:
        txt = (ROOT / relpath).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    for m in re.finditer(r"data:image/[a-z.+-]+;base64,([A-Za-z0-9+/=]+)", txt):
        try:
            if len(base64.b64decode(m.group(1))) > EMBED_RASTER_MIN:
                return True
        except Exception:
            pass
    return bool(re.search(r"<image\b[^>]*\bhref=\"https?://", txt))


def load_globs() -> list[str]:
    if not DENYLIST.is_file():
        return []
    out = []
    for line in DENYLIST.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            out.append(line)
    return out


def path_matches(path: str, globs: list[str]) -> bool:
    for g in globs:
        if g.endswith("/**"):
            if path == g[:-3] or path.startswith(g[:-2]):   # dir itself or under it
                return True
        elif fnmatch.fnmatch(path, g):
            return True
    return False


def tracked_files() -> list[str]:
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True)
    return [l for l in out.stdout.splitlines() if l]


def staged_files() -> list[str]:
    out = subprocess.run(["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"],
                         cwd=ROOT, capture_output=True, text=True)
    return [l for l in out.stdout.splitlines() if l]


def violations(paths: list[str]) -> list[tuple[str, str]]:
    globs = load_globs()
    reg = registered_images()
    found: list[tuple[str, str]] = []
    for p in paths:
        if path_matches(p, globs):
            found.append((p, "matches a private-path rule in build/private_paths.txt"))
            continue
        if p.lower().endswith(".csv"):
            try:
                head = (ROOT / p).open(encoding="utf-8", errors="replace").readline()
                if STUDENT_CSV_HEADER.search(head):
                    found.append((p, "CSV with a student/candidate id column (GDPR)"))
            except OSError:
                pass
        ext = Path(p).suffix.lower()
        if ext in IMAGE_EXT and not p.startswith(GENERATED_IMAGE_PREFIXES):
            if Path(p).name not in reg:
                found.append((p, "image not registered in any provenance manifest "
                                 "(third-party-images.json / ai-images.json / own-images.json) "
                                 "— classify (third-party/AI/own) and register it"))
            if ext == ".svg" and svg_embeds_real_raster(p):
                found.append((p, "SVG embeds a real raster image (data:image / external href) "
                                 "— put the pixels in a registered PNG/JPG; SVGs must be pure vector"))
    return found


def main() -> int:
    paths = staged_files() if "--staged" in sys.argv else tracked_files()
    bad = violations(paths)
    if not bad:
        print(f"check_public_safe: OK ({len(paths)} paths scanned)")
        return 0
    print("check_public_safe: REFUSING — these must not be in a PUBLIC repo:\n", file=sys.stderr)
    for p, why in bad:
        print(f"  ✗ {p}\n      {why}", file=sys.stderr)
    print("\nMove them to the private satellite repo, add a build/private_paths.txt"
          "\nrule, register the image's provenance, or add a .gitignore rule — then re-run.",
          file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
