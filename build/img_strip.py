#!/usr/bin/env python3
"""Strip genuinely-third-party (copyrighted) images from a PUBLIC course repo,
replacing each <img> with a captioned placeholder, and move the pixel file into
the paired *-private repo. restore() reverses it for a teaching build.

Freely-licensed (Commons/PD/CC/GODL), AI (ai-images.json) and own-graphic images
are left untouched: the strip list is exactly the non-free entries of
slides/reveal/assets/third-party-images.json.

Reversibility: the placeholder embeds the exact original markup in an HTML comment
(<!--teach:img ...-->), so restore is lossless and needs no sidecar.
"""
import json, re, sys, shutil, argparse
from pathlib import Path

FREE = re.compile(r'Wikimedia Commons|commons\.wikimedia\.org|Creative Commons|'
                  r'creativecommons\.org|CC ?BY|CC0|public domain|offentlig eiendom|'
                  r'Unsplash|GODL|free-licens|attribution-only', re.I)

def is_free(src): return bool(FREE.search(src or ""))

def load_ledger(repo):
    p = repo/"slides/reveal/assets/third-party-images.json"
    return p, json.loads(p.read_text(encoding="utf-8"))

def nonfree_items(ledger):
    return {f: v for f, v in ledger["images"].items()
            if not is_free(" ".join((v.get("source",""), v.get("url",""), v.get("note",""))))}

def caption(lang, src, url):
    lead = "Bilde utelatt i åpen versjon" if lang=="no" else "Image omitted in the open version"
    cred = (f'<a href="{url}">{src}</a>' if url else src) if src else ""
    return f"{lead} · {cred}" if cred else lead

IMG_RE = lambda f: re.compile(
    r'[ \t]*<img\b[^>]*\bsrc="assets/' + re.escape(f) + r'"[^>]*>'
    r'(?:\s*\n[ \t]*<p class="src">.*?</p>)?', re.S)

ANY_IMG = re.compile(r'[ \t]*<img\b[^>]*\bsrc="assets/([^"]+)"[^>]*>'
                     r'(?:\s*\n[ \t]*<p class="src">.*?</p>)?', re.S)

def _in_comment(html, pos):
    """True if POS falls inside an HTML comment (e.g. a <!--teach:img ...--> block),
    so the <img> preserved inside a placeholder's restore-comment is never re-stripped."""
    o = html.rfind('<!--', 0, pos)
    return o != -1 and o > html.rfind('-->', 0, pos)

def strip(repo, lang, only=None, apply=True):
    lp, ledger = load_ledger(repo)
    items = nonfree_items(ledger)
    if only: items = {k:v for k,v in items.items() if k==only}
    privdir = repo.parent / (PRIV[repo.name]) / "slides-assets"
    report, counts = [], {}
    # Deck-driven and exhaustive: strip EVERY live <img src="assets/NONFREE"> in EVERY
    # deck and EVERY occurrence — not just the first match in the decks the ledger
    # happens to list (the old per-entry/first-match/skip-if-any-teach:img logic left
    # second occurrences and ledger-unlisted decks as raw 404 <img> tags).
    for dp in sorted((repo/"slides/reveal").glob("*.html")):
        html = dp.read_text(encoding="utf-8")
        out, last, changed = [], 0, False
        for m in ANY_IMG.finditer(html):
            f = m.group(1)
            if f not in items or _in_comment(html, m.start()):
                continue
            v = items[f]
            orig = m.group(0).strip()
            alt = (re.search(r'\balt="([^"]*)"', orig) or [None,""])[1]
            cap = caption(lang, v.get("source",""), v.get("url",""))
            indent = re.match(r'[ \t]*', m.group(0)).group(0)
            ph = (f'{indent}<figure class="img-omitted" data-file="{f}" aria-label="{alt}">'
                  f'<figcaption>{cap}</figcaption>'
                  f'<!--teach:img {orig} --></figure>')
            out.append(html[last:m.start()]); out.append(ph); last = m.end()
            changed = True
            report.append((dp.stem, f)); counts[f] = counts.get(f,0)+1
        if changed and apply:
            out.append(html[last:])
            dp.write_text("".join(out), encoding="utf-8")
    moved = sorted(counts.items())
    missing = [f for f in items if f not in counts]  # never present as a live <img>
    if apply:
        inject_style(repo)
        write_gitignore(repo)
    return moved, missing, report, privdir

PRIV = {"rettsokonomi":"ELE3786-private", "economic-analysis-of-law":"MST0035-private"}

STYLE = ('<style id="img-omitted-style">\n'
".reveal .img-omitted{display:flex;flex-direction:column;align-items:center;justify-content:center;"
"min-height:300px;width:620px;max-width:90%;margin:0 auto;border:2px dashed var(--line,#e3e5ea);"
"border-radius:16px;background:var(--card,#f6f7f9);}\n"
".reveal .img-omitted::before{content:\"\";width:48px;height:48px;margin-bottom:14px;opacity:.5;"
"background:no-repeat center/contain url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' "
"viewBox='0 0 24 24' fill='none' stroke='%235c6070' stroke-width='1.5'%3E%3Crect x='3' y='4' width='18' "
"height='16' rx='2'/%3E%3Ccircle cx='8.5' cy='9.5' r='1.7'/%3E%3Cpath d='M21 15l-5-5L5 20'/%3E%3C/svg%3E\");}\n"
".reveal .img-omitted figcaption{color:var(--muted,#5c6070);font-size:.58em;padding:0 1.4em;"
"text-align:center;line-height:1.5;}\n"
".reveal .img-omitted a{color:var(--accent,#12508f);}\n"
"</style>\n")

def write_gitignore(repo):
    """Ignore the stripped (now private) pixels in assets/, so a local `restore`
    can copy them back for teaching without any risk of re-committing them public."""
    _, led = load_ledger(repo); nf = sorted(nonfree_items(led))
    hdr = ("# Auto-generated by build/img_strip.py — DO NOT edit by hand.\n"
           "# These copyrighted third-party images were stripped from the public repo;\n"
           "# the real pixels live in the paired *-private repo (slides-assets/).\n"
           "# Ignored here so `img_strip.py . restore` can copy them back for the teaching\n"
           "# build without risk of re-committing them. See docs/image_strip_workflow.md.\n")
    (repo/"slides/reveal/assets/.gitignore").write_text(hdr+"\n".join(nf)+"\n", encoding="utf-8")
    return len(nf)

def inject_style(repo):
    n=0
    for dp in (repo/"slides/reveal").glob("*.html"):
        h=dp.read_text(encoding="utf-8")
        if "img-omitted" in h and "img-omitted-style" not in h and "</head>" in h:
            dp.write_text(h.replace("</head>", STYLE+"</head>", 1), encoding="utf-8"); n+=1
    return n

def remove_style(repo):
    rx=re.compile(r'<style id="img-omitted-style">.*?</style>\n?', re.S); n=0
    for dp in (repo/"slides/reveal").glob("*.html"):
        h=dp.read_text(encoding="utf-8"); new,k=rx.subn("",h)
        if k: dp.write_text(new,encoding="utf-8"); n+=1
    return n

PH_RE = re.compile(r'[ \t]*<figure class="img-omitted"[^>]*>'
                   r'<figcaption>.*?</figcaption>'
                   r'<!--teach:img (.*?) --></figure>', re.S)

def restore(repo):
    # 1) copy pixels back from the paired *-private repo
    privdir = repo.parent / PRIV[repo.name] / "slides-assets"
    assets = repo/"slides/reveal/assets"
    copied = 0
    if privdir.exists():
        for src in privdir.rglob("*"):
            if not src.is_file(): continue
            dst = assets / src.relative_to(privdir)   # preserve subdirs (e.g. ch14/)
            if not dst.exists():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst); copied += 1
    # 2) swap placeholders -> exact original markup
    n = 0
    for dp in (repo/"slides/reveal").glob("*.html"):
        html = dp.read_text(encoding="utf-8")
        new, k = PH_RE.subn(lambda m: re.match(r'[ \t]*', m.group(0)).group(0)+m.group(1), html)
        if k:
            dp.write_text(new, encoding="utf-8"); n+=k
    remove_style(repo)
    return n, copied

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("repo"); ap.add_argument("mode", choices=["strip","restore","list","files","style","gitignore"])
    ap.add_argument("--lang", default="no"); ap.add_argument("--only")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    repo = Path(a.repo).resolve()
    if a.mode=="list":
        _, led = load_ledger(repo); nf = nonfree_items(led)
        print(f"{len(nf)} non-free (strip) / {len(led['images'])-len(nf)} free (keep)")
    elif a.mode=="files":
        _, led = load_ledger(repo); print("\n".join(nonfree_items(led)))
    elif a.mode=="style":
        print("style injected into", inject_style(repo), "deck(s)")
    elif a.mode=="gitignore":
        print("wrote assets/.gitignore with", write_gitignore(repo), "stripped filenames")
    elif a.mode=="strip":
        moved, missing, rep, pv = strip(repo, a.lang, a.only, apply=not a.dry)
        print(f"stripped {len(rep)} <img> across decks; {len(moved)} files; "
              f"{len(missing)} not-as-img (left in place): {missing[:8]}")
        print("priv pixel dir:", pv)
    elif a.mode=="restore":
        n, copied = restore(repo)
        print(f"restored {n} placeholders; copied {copied} pixels from private")
