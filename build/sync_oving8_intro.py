#!/usr/bin/env python3
"""Bake the case-intro slides from oving8.html into oving8_solution.html.

The solution deck must start with the exact same case walkthrough as the
question deck (Panama Papers → Spørsmål), minus the live poll and the hint
slide. We do this by *inlining* the sections (not a runtime fetch) so the
slides are physically present and render in every context — the main site,
the StatiCrypt-encrypted instructor cockpit, the PWA, and file://.

Single source: edit the case slides in oving8.html, then re-run this script.
Idempotent — the baked block sits between the markers below and is replaced
on each run.

    python3 build/sync_oving8_intro.py
"""
import re, sys, pathlib

HERE = pathlib.Path(__file__).resolve().parent
REVEAL = HERE.parent / "slides" / "reveal"
Q = REVEAL / "oving8.html"
S = REVEAL / "oving8_solution.html"

BEGIN = "    <!-- BEGIN case-intro (auto-synced from oving8.html via build/sync_oving8_intro.py — do not edit here) -->"
END = "    <!-- END case-intro -->"

# ---- 1. extract case sections from the question deck ----
qsrc = Q.read_text(encoding="utf-8")
m = re.search(r'<div class="slides">(.*)</div>', qsrc, re.DOTALL)
qbody = m.group(1)
picked = []
for sec in re.findall(r'    <section\b.*?</section>', qbody, re.DOTALL):
    if 'class="cover"' in sec:
        continue
    if 'pollmount' in sec:
        continue
    h2 = re.search(r'<h2>(.*?)</h2>', sec, re.DOTALL)
    t = (h2.group(1) if h2 else '').strip()
    if re.match(r'\s*Hint', t, re.I):
        continue
    picked.append(sec)
    if re.search(r'Spørsmål', t, re.I):
        break
if not picked or 'Spørsmål' not in (picked[-1] if picked else ''):
    sys.exit("ABORT: did not find case sections through «Spørsmål» in oving8.html")
block = BEGIN + "\n\n" + "\n\n".join(picked) + "\n\n" + END

# ---- 2. splice into the solution deck ----
ssrc = S.read_text(encoding="utf-8")

# remove any runtime-fetch injection script → restore plain init
plain_init = (
    '<script>\n'
    '  Reveal.initialize({ hash: true, center: true, controls: false, progress: true,\n'
    '    slideNumber: false, width: 1280, height: 720, margin: 0.07,\n'
    "    transition: 'none', backgroundTransition: 'none' });\n"
    '  Transcript.deck();\n'
    '</script>'
)
ssrc, n_script = re.subn(
    r'<script>\s*\n\(async function \(\).*?\}\)\(\);\s*\n</script>',
    plain_init, ssrc, flags=re.DOTALL)

# insert/replace the baked block right after the cover section
if BEGIN in ssrc and END in ssrc:
    ssrc = re.sub(re.escape(BEGIN) + r'.*?' + re.escape(END), block, ssrc, flags=re.DOTALL)
    where = "replaced existing baked block"
else:
    # drop the old "Case-opptakten …" placeholder comment if present
    ssrc = re.sub(r'    <!-- Case-opptakten.*?Ikke dupliser den her\. -->\n\n', '', ssrc, flags=re.DOTALL)
    cover_end = ssrc.index('</section>', ssrc.index('class="cover"')) + len('</section>')
    ssrc = ssrc[:cover_end] + "\n\n" + block + ssrc[cover_end:]
    where = "inserted new baked block after cover"

S.write_text(ssrc, encoding="utf-8")
print(f"OK — baked {len(picked)} case slides ({where}); removed {n_script} runtime-fetch script(s).")
for sec in picked:
    h2 = re.search(r'<h2>(.*?)</h2>', sec, re.DOTALL)
    print("   -", (h2.group(1).strip() if h2 else '(no h2)'))
