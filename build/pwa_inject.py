#!/usr/bin/env python3
"""
PWA prototype injector for the student site.

Self-contained prototype layered on top of the shared studentsite builder — it
deliberately does NOT touch the vendored `studentsite.py`. Runs as a
post-`--assemble` step from build_site.py and turns the assembled `_site/` into
an installable, app-shelled PWA. One revert away from gone.

What it adds
------------
* Installability: manifest.json, service worker, icons, iOS launch/splash images.
* App shell (ONLY when launched standalone from the home screen — the browser
  experience is untouched, gated on `html.pwa-app`):
    - a fixed bottom tab bar (Roadmap · Textbook · Exam · Syllabus),
    - a brand-navy fill behind the translucent iOS status bar,
    - safe-area (notch / home-indicator) insets,
    - suppressed web tells (tap highlight, long-press callout on chrome,
      overscroll bounce, text auto-resize),
    - press feedback on cards/chips/tabs.
* Cross-document View Transitions (Chromium; Safari degrades to instant nav).
* Manifest `shortcuts` (long-press the icon → Textbook / Exam / Syllabus).
* iOS "Add to Home Screen" nudge (iOS never prompts on its own).

Design constraints
------------------
* All URLs are RELATIVE so the site works under its Pages sub-path.
  The root manifest's own "./" start_url/scope always resolves to the course
  root regardless of which page links it; per-page links use a computed prefix.
* HTML is network-first (never serve stale, date-gated slide/solution state);
  static assets are stale-while-revalidate (instant + offline, self-healing).
* Reveal.js decks under decks/ are skipped — full-screen presentations that the
  app chrome would only get in the way of.
"""
from __future__ import annotations

import json
import pathlib
import re
import shutil

# iPhone portrait devices covered by iOS launch images: (logical W, logical H, dpr).
# Defined HERE (the PIL-free runtime module) so CI can import pwa_inject without
# Pillow; gen_assets.py imports this list to render the matching PNGs. Keep the two
# in sync via this single source of truth.
SPLASH_DEVICES = [
    (430, 932, 3),  # 15/16 Pro Max, 14 Pro Max
    (393, 852, 3),  # 15/16, 15/16 Pro, 14 Pro
    (428, 926, 3),  # 13/12 Pro Max
    (390, 844, 3),  # 13/12, 13/12 Pro
    (375, 812, 3),  # X, XS, 11 Pro
    (414, 896, 3),  # XS Max, 11 Pro Max
    (414, 896, 2),  # XR, 11
    (375, 667, 2),  # SE(2/3), 8
    (360, 780, 3),  # 13/12 mini
]


def splash_name(w, h, dpr):
    return f"splash-{w}x{h}@{dpr}x.png"


HEAD_MARKER = "<!-- pwa-prototype:head -->"
BODY_MARKER = "<!-- pwa-prototype:shell -->"

BRAND = "#12508f"
BRAND_DARK = "#15171c"
BG = "#f4f4f2"

# Bottom-bar tabs: (key, label, relative-to-root href, inline SVG glyph).
_SVG = {
    "home": '<path d="M3 10.5 12 4l9 6.5"/><path d="M5.5 9.5V20h13V9.5"/>',
    "book": '<path d="M5 4.5h10a2 2 0 0 1 2 2V20H7a2 2 0 0 0-2 2z"/><path d="M17 6.5V20"/>',
    "exam": '<path d="M6.5 3.5h8l4 4V20.5h-12z"/><path d="M14 3.5v4.5h4.5"/><path d="M9 13.5l2 2 3.5-3.8"/>',
    "syllabus": '<path d="M5 6h11M5 12h11M5 18h7"/><circle cx="3" cy="6" r="1"/><circle cx="3" cy="12" r="1"/><circle cx="3" cy="18" r="1"/>',
    "toc": '<path d="M5 6h11M5 12h11M5 18h11"/><circle cx="3" cy="6" r="1"/><circle cx="3" cy="12" r="1"/><circle cx="3" cy="18" r="1"/>',
    "back": '<path d="M14.5 5l-7 7 7 7"/>',
}
TABS = [
    ("home", "Roadmap", "index.html"),
    ("book", "Textbook", "book.html"),
    ("exam", "Exam", "exams.html"),
    ("syllabus", "Syllabus", "syllabus.html"),
]

# All course-facing strings live here so a second course (e.g. a Norwegian one)
# can pass overrides — the injector logic is shared, only the words differ.
DEFAULTS = dict(
    brand=BRAND, brand_dark=BRAND_DARK, bg=BG,
    cache_prefix="coursesite",
    description="Course roadmap, textbook, problem sets and past exams.",
    tabs=TABS,
    book_bar={"home": "Roadmap", "toc": "Contents", "back": "Back"},
    aria_tabs="Course sections",
    aria_reading="Reading controls",
    # Inner HTML of the iOS install nudge (↑ = the Share glyph).
    nudge_html=("Install this course: tap the Share icon "
                "<b>\\u2191\\uFE0E</b> then <b>Add to Home Screen</b>."),
    shortcuts=[("Textbook", "./book.html"),
               ("Past exams", "./index.html#exam"),
               ("Syllabus", "./syllabus.html")],
    # Privacy-friendly usage analytics (GoatCounter). None = OFF (nothing injected).
    # Set per course to a GoatCounter site code ("your-slug") or a full /count URL.
    # When set: every page sends a pageview, and book.html additionally reports
    # a per-section pageview (path "/<course>/book/<slug>") as each chapter
    # scrolls into reading position, so the dashboard shows which chapters are read.
    goatcounter=None,
)


def _settings(**over):
    from types import SimpleNamespace
    s = dict(DEFAULTS)
    s.update({k: v for k, v in over.items() if v is not None})
    return SimpleNamespace(**s)


def _manifest(name, short, S):
    return {
        "name": name,
        "short_name": short,
        "description": S.description,
        "start_url": "./",
        "scope": "./",
        "display": "standalone",
        "orientation": "portrait",
        "theme_color": S.brand,
        "background_color": S.bg,
        "icons": [
            {"src": "./icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
            {"src": "./icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
            {"src": "./icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
        "shortcuts": [{"name": n, "url": u} for (n, u) in S.shortcuts],
    }


_SW_JS = """/* course PWA prototype service worker */
const CACHE = '__CACHE__';
const SHELL = ['./', './index.html', './manifest.json',
               './icon-192.png', './icon-512.png'];

self.addEventListener('install', (e) => {
  self.skipWaiting();
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL).catch(() => {})));
});

self.addEventListener('activate', (e) => {
  e.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)));
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;

  const isHTML = req.mode === 'navigate' ||
                 (req.headers.get('accept') || '').includes('text/html');

  if (isHTML) {
    e.respondWith((async () => {
      try {
        const r = await fetch(req);
        const c = await caches.open(CACHE);
        c.put(req, r.clone());
        return r;
      } catch (err) {
        const cached = await caches.match(req);
        return cached || (await caches.match('./index.html')) ||
               new Response('Offline', {status: 503, headers: {'Content-Type': 'text/plain'}});
      }
    })());
  } else {
    e.respondWith((async () => {
      const c = await caches.open(CACHE);
      const cached = await c.match(req);
      const fetching = fetch(req).then((r) => {
        if (r && r.status === 200) c.put(req, r.clone());
        return r;
      }).catch(() => null);
      return cached || (await fetching) || new Response('', {status: 504});
    })());
  }
});
"""

# App-shell CSS. Everything is scoped to `html.pwa-app`, added by JS only when the
# page is running as an installed standalone app — so the browser view is untouched.
_APP_CSS = """
@view-transition { navigation: auto; }
html.pwa-app { -webkit-tap-highlight-color: transparent; }
html.pwa-app, html.pwa-app body { overscroll-behavior-y: none; -webkit-text-size-adjust: 100%; }
html.pwa-app body {
  padding-top: env(safe-area-inset-top);
  padding-bottom: calc(60px + env(safe-area-inset-bottom));
}
.pwa-statusfill, .pwa-tabbar { display: none; }
html.pwa-app .pwa-statusfill {
  display: block; position: fixed; top: 0; left: 0; right: 0;
  height: env(safe-area-inset-top); background: __BRAND__; z-index: 1000;
}
html.pwa-app .pwa-tabbar {
  display: flex; position: fixed; left: 0; right: 0; bottom: 0; z-index: 1000;
  padding-bottom: env(safe-area-inset-bottom);
  background: color-mix(in srgb, var(--card, #fff) 88%, transparent);
  -webkit-backdrop-filter: saturate(180%) blur(20px);
  backdrop-filter: saturate(180%) blur(20px);
  border-top: 1px solid var(--line, #e3e5ea);
}
html.pwa-app .pwa-tab {
  flex: 1; display: flex; flex-direction: column; align-items: center;
  justify-content: center; gap: 3px; padding: 7px 4px 5px;
  font-size: 11px; font-weight: 600; letter-spacing: .01em; text-decoration: none;
  color: var(--muted, #5c6070); -webkit-touch-callout: none;
  transition: transform .12s ease, opacity .12s ease, color .12s ease;
}
html.pwa-app .pwa-tab svg { width: 25px; height: 25px; fill: none;
  stroke: currentColor; stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round; }
html.pwa-app .pwa-tab.active { color: var(--accent, #12508f); }
html.pwa-app .pwa-tab:active { transform: scale(.88); opacity: .65; }
html.pwa-app .ql:active, html.pwa-app .chip:active, html.pwa-app .session:active {
  transform: scale(.985); opacity: .9;
}
/* Roadmap app view: drop the marketing header + quick links (redundant with the
   tab bar) so it opens straight on the lectures, and land on the current week. */
html.pwa-app .hero,
html.pwa-app .quicklinks,
html.pwa-app #roadmap,
html.pwa-app .section-sub,
html.pwa-app .accentbar { display: none; }
html.pwa-app .session.pwa-current {
  border-radius: 10px;
  box-shadow: inset 3px 0 0 var(--accent2, #0f9d78);
  background: color-mix(in srgb, var(--accent2, #0f9d78) 9%, transparent);
}
/* Book reading view: the tab bar carries Contents/Back, so hide the book's own
   floating pills (which the bar would otherwise overlap) and let the tab bar's
   buttons proxy to them. Pad the TOC drawer so its tail clears the bar. */
html.pwa-app button.pwa-tab { background: none; border: 0; font: inherit; }
html.pwa-app .pwa-tab.pwa-tab-off { opacity: .3; pointer-events: none; }
html.pwa-app .mobile-toc-toggle,
html.pwa-app .mobile-back-button { display: none !important; }
html.pwa-app .book-nav { padding-bottom: calc(64px + env(safe-area-inset-bottom)); }
/* Demo mode (?app): frame the app as a centered phone on a desktop backdrop, so
   it "looks like a phone" for lecturing without the browser's device toolbar.
   Only applies to demo — a real installed app fills the actual phone screen. */
html.pwa-demo { background: #b7bcc6; }
html.pwa-demo body {
  max-width: 430px; margin: 0 auto; min-height: 100vh;
  box-shadow: 0 0 0 1px var(--line, #e3e5ea), 0 24px 70px rgba(0,0,0,.32);
}
html.pwa-demo .pwa-tabbar,
html.pwa-demo .pwa-statusfill {
  left: 50%; right: auto; transform: translateX(-50%); width: 430px; max-width: 100vw;
}
"""


def _sw_js(S):
    return _SW_JS.replace("__CACHE__", f"{S.cache_prefix}-shell-v2")


def _app_css(S):
    return _APP_CSS.replace("__BRAND__", S.brand)


def _prefix_for(html_path, site_dir):
    depth = len(html_path.relative_to(site_dir).parts) - 1
    return "." if depth == 0 else "/".join([".."] * depth)


def _splash_links(prefix):
    out = []
    for (w, h, dpr) in SPLASH_DEVICES:
        media = (f"(device-width: {w}px) and (device-height: {h}px) "
                 f"and (-webkit-device-pixel-ratio: {dpr}) and (orientation: portrait)")
        out.append(f'<link rel="apple-touch-startup-image" media="{media}" '
                   f'href="{prefix}/splash/{splash_name(w, h, dpr)}">')
    return "\n".join(out)


def _goatcounter_endpoint(code):
    """Map a GoatCounter site code ('your-slug') or full URL to a /count endpoint."""
    code = code.strip()
    if "://" in code:
        c = code.rstrip("/")
        return c if c.endswith("/count") else c + "/count"
    return f"https://{code}.goatcounter.com/count"


def _analytics_block(S):
    """GoatCounter beacon (every page auto-sends one pageview). Empty when off."""
    code = getattr(S, "goatcounter", None)
    if not code:
        return ""
    ep = _goatcounter_endpoint(code)
    return (f'<script data-goatcounter="{ep}" '
            'async src="//gc.zgo.at/count.js"></script>')


def _book_analytics_js():
    """Book-only: report a per-section pageview as each chapter/topic heading
    scrolls into reading position. Keyed on heading TEXT (stable across rebuilds;
    the org-generated #orgXXXX ids are not) and prefixed with the course's own
    path (…/<course>/book/<slug>) derived from the URL, so a single GoatCounter
    site can host both courses without path collisions. Dwell-gated (4s) and
    deduped per page load, so a quick scroll-past does not count as "read"."""
    return (
        "(function(){var seen={};"
        "function slug(t){return t.toLowerCase().trim()"
        ".replace(/[^a-z0-9\\s-]/g,'').replace(/\\s+/g,'-').replace(/-+/g,'-').slice(0,60);}"
        # Course path prefix: /<course>/book.html -> /<course>/book/
        "var base=location.pathname.replace(/book\\.html.*$/,'')+'book/';"
        "function fire(path,title){if(seen[path])return;seen[path]=1;var n=0;"
        "(function go(){if(window.goatcounter&&window.goatcounter.count){"
        "goatcounter.count({path:path,title:title,event:false});}"
        "else if(n++<20){setTimeout(go,500);}})();}"
        "function init(){"
        "var heads=document.querySelectorAll('.outline-2>h2,.outline-3>h3');"
        "if(!heads.length||!('IntersectionObserver' in window))return;"
        "var timers=new WeakMap();"
        "var io=new IntersectionObserver(function(es){es.forEach(function(e){var h=e.target;"
        "if(e.isIntersecting){var t=setTimeout(function(){"
        "var title=(h.textContent||'').replace(/\\s+/g,' ').trim();var s=slug(title);"
        "if(s)fire(base+s,title);},4000);timers.set(h,t);}"
        "else{var tt=timers.get(h);if(tt){clearTimeout(tt);timers.delete(h);}}});},"
        # Count only once the heading has scrolled into the top 40% of the viewport.
        "{threshold:0,rootMargin:'0px 0px -60% 0px'});"
        "[].forEach.call(heads,function(h){io.observe(h);});}"
        "if(document.readyState!=='loading')init();"
        "else document.addEventListener('DOMContentLoaded',init);})();"
    )


def _head_block(prefix, app_title, S):
    reg = ("if('serviceWorker' in navigator){window.addEventListener('load',function(){"
           f"navigator.serviceWorker.register('{prefix}/sw.js').catch(function(){{}});}});}}")
    # Detect standalone launch as early as possible → no flash of un-shelled layout.
    # `?app` on any URL flips on a demo mode (for lecturing the app in a normal tab,
    # e.g. with the browser's device toolbar): it's remembered in sessionStorage so
    # it survives navigation between pages until the tab closes.
    detect = ("(function(){var demo=false;try{"
              "if(new URLSearchParams(location.search).has('app'))sessionStorage.setItem('pwa-demo','1');"
              "demo=sessionStorage.getItem('pwa-demo')==='1';}catch(e){}"
              "var s=(window.matchMedia&&matchMedia('(display-mode: standalone)').matches)"
              "||navigator.standalone===true||demo;"
              "if(s){document.documentElement.classList.add('pwa-app');"
              "if(demo)document.documentElement.classList.add('pwa-demo');}})();")
    dkey = f"{S.cache_prefix}-a2hs-dismissed"
    nudge = (
        "(function(){var ua=navigator.userAgent||'';"
        "var isIOS=/iphone|ipad|ipod/i.test(ua)&&!/crios|fxios|edgios/i.test(ua);"
        "var standalone=('standalone' in navigator&&navigator.standalone)||"
        "(window.matchMedia&&matchMedia('(display-mode: standalone)').matches);"
        "if(!isIOS||standalone)return;"
        f"try{{if(localStorage.getItem('{dkey}'))return;}}catch(e){{}}"
        "function build(){var b=document.createElement('div');b.id='pwa-a2hs';"
        f"b.innerHTML='<span>{S.nudge_html}</span>"
        "<button aria-label=\"Dismiss\">&times;</button>';"
        "var s=b.style;s.position='fixed';s.left='12px';s.right='12px';"
        "s.bottom='calc(12px + env(safe-area-inset-bottom))';s.zIndex='2147483647';"
        "s.background='" + S.brand + "';s.color='#fff';"
        "s.font='14px/1.4 -apple-system,system-ui,sans-serif';s.padding='12px 14px';"
        "s.borderRadius='12px';s.boxShadow='0 6px 24px rgba(0,0,0,.28)';s.display='flex';"
        "s.gap='10px';s.alignItems='center';s.justifyContent='space-between';"
        "var btn=b.querySelector('button');var bs=btn.style;bs.background='transparent';"
        "bs.border='0';bs.color='#fff';bs.fontSize='22px';bs.lineHeight='1';"
        "bs.cursor='pointer';bs.padding='0 4px';"
        f"btn.addEventListener('click',function(){{try{{localStorage.setItem('{dkey}','1');}}"
        "catch(e){}b.remove();});document.body.appendChild(b);}"
        "if(document.body){build();}else{document.addEventListener('DOMContentLoaded',build);}})();"
    )
    # The NotebookLM source-files page is generated after injection (separate CI
    # step) so it has no in-app chrome — a dead end in a browserless PWA. Setting up
    # NotebookLM is a desktop/download task anyway, so break those links out to
    # Safari, where the share/download sheet works and there's a real back button.
    extlinks = (
        "(function(){if(!document.documentElement.classList.contains('pwa-app'))return;"
        "function ext(){[].forEach.call(document.querySelectorAll('a[href*=\"notebooklm\"]'),"
        "function(a){a.target='_blank';a.rel='noopener';});}"
        "if(document.readyState!=='loading')ext();"
        "else document.addEventListener('DOMContentLoaded',ext);})();"
    )
    return "\n".join([
        HEAD_MARKER,
        f"<script>{detect}</script>",
        f"<script>{extlinks}</script>",
        f'<link rel="manifest" href="{prefix}/manifest.json">',
        f'<meta name="theme-color" media="(prefers-color-scheme: light)" content="{S.brand}">',
        f'<meta name="theme-color" media="(prefers-color-scheme: dark)" content="{S.brand_dark}">',
        '<meta name="mobile-web-app-capable" content="yes">',
        '<meta name="apple-mobile-web-app-capable" content="yes">',
        '<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">',
        f'<meta name="apple-mobile-web-app-title" content="{app_title}">',
        f'<link rel="apple-touch-icon" href="{prefix}/apple-touch-icon.png">',
        f'<link rel="icon" type="image/png" sizes="32x32" href="{prefix}/favicon-32.png">',
        _splash_links(prefix),
        f"<style>{_app_css(S)}</style>",
        f"<script>{reg}</script>",
        f"<script>{nudge}</script>",
        _analytics_block(S),
        "<!-- /pwa-prototype:head -->",
    ])


def _tab_svg(key):
    # Tolerate a tab whose icon isn't in _SVG (e.g. a course-specific tab key):
    # fall back to the generic book/toc glyph rather than crashing the build.
    return f'<svg viewBox="0 0 24 24" aria-hidden="true">{_SVG.get(key, _SVG["toc"])}</svg>'


def _book_shell(prefix, S):
    """Reading-view bottom bar: Roadmap (exit) · Contents (TOC) · Back. The two
    action buttons proxy to the book's own (now-hidden) floating controls, so we
    reuse their behaviour rather than reimplementing the TOC drawer / back stack."""
    bb = S.book_bar
    bar = (
        f'<a class="pwa-tab" href="{prefix}/index.html">{_tab_svg("home")}<span>{bb["home"]}</span></a>'
        f'<button class="pwa-tab" data-act="toc" type="button">{_tab_svg("toc")}<span>{bb["toc"]}</span></button>'
        f'<button class="pwa-tab" data-act="back" type="button">{_tab_svg("back")}<span>{bb["back"]}</span></button>'
    )
    wire = (
        "(function(){if(!document.documentElement.classList.contains('pwa-app'))return;"
        "var t=document.querySelector('.pwa-tab[data-act=\"toc\"]');"
        "var k=document.querySelector('.pwa-tab[data-act=\"back\"]');"
        # Contents opens the book's existing (now-hidden) TOC drawer.
        "if(t)t.addEventListener('click',function(){var b=document.querySelector('.mobile-toc-toggle');if(b)b.click();});"
        # Back = native history: returns after a cross-ref jump, else to the referrer.
        "if(k)k.addEventListener('click',function(){history.back();});"
        # Dim Back when there is nothing to return to; re-sync as navigation happens.
        "function sync(){if(k)k.classList.toggle('pwa-tab-off',history.length<=1);}"
        "sync();window.addEventListener('hashchange',sync);window.addEventListener('popstate',sync);})();"
    )
    return "\n".join([
        BODY_MARKER,
        '<div class="pwa-statusfill" aria-hidden="true"></div>',
        f'<nav class="pwa-tabbar" aria-label="{S.aria_reading}">',
        bar,
        "</nav>",
        f"<script>{wire}</script>",
        "<!-- /pwa-prototype:shell -->",
    ])


def _shell_block(prefix, kind, S):
    if kind == "book":
        return _book_shell(prefix, S)
    tabs = []
    for key, label, href in S.tabs:
        tabs.append(
            f'<a class="pwa-tab" data-tab="{key}" href="{prefix}/{href}">'
            f'{_tab_svg(key)}<span>{label}</span></a>')
    active = (
        "(function(){var p=location.pathname,k='home';"
        "if(/book\\.html$/.test(p))k='book';"
        "else if(/syllabus\\.html$/.test(p))k='syllabus';"
        "else if(/exams\\.html$/.test(p)||/\\/exams\\//.test(p))k='exam';"
        "var t=document.querySelector('.pwa-tab[data-tab=\"'+k+'\"]');"
        "if(t)t.classList.add('active');})();"
    )
    # Roadmap only (self-guards on .session): scroll to the current week — the last
    # session dated on/before today, or the first session if the course hasn't
    # started. Skipped when a #hash targets a specific section (e.g. the Exam tab).
    roadmap = (
        "(function(){if(!document.documentElement.classList.contains('pwa-app'))return;"
        "if(location.hash)return;"
        "var ss=[].slice.call(document.querySelectorAll('.session'));if(!ss.length)return;"
        "var cc=document.querySelector('.course-code');"
        "var ym=cc&&cc.textContent.match(/(20\\d\\d)/);"
        "var yr=ym?parseInt(ym[1],10):(new Date()).getFullYear();"
        "var M={Jan:0,Feb:1,Mar:2,Apr:3,May:4,Jun:5,Jul:6,Aug:7,Sep:8,Oct:9,Nov:10,Dec:11};"
        "var t=new Date();t.setHours(0,0,0,0);var tgt=null;"
        "ss.forEach(function(s){var d=s.querySelector('.s-date');if(!d)return;"
        "var m=d.textContent.trim().match(/([A-Za-z]{3})\\s+(\\d{1,2})/);if(!m||!(m[1] in M))return;"
        "var dt=new Date(yr,M[m[1]],parseInt(m[2],10));if(dt<=t)tgt=s;});"
        "if(!tgt)tgt=ss[0];tgt.classList.add('pwa-current');"
        "function go(){var y=tgt.getBoundingClientRect().top+window.pageYOffset-90;"
        "window.scrollTo(0,Math.max(0,y));}"
        "window.addEventListener('load',go);go();})();"
    )
    return "\n".join([
        BODY_MARKER,
        '<div class="pwa-statusfill" aria-hidden="true"></div>',
        f'<nav class="pwa-tabbar" aria-label="{S.aria_tabs}">',
        "".join(tabs),
        "</nav>",
        f"<script>{active}</script>",
        f"<script>{roadmap}</script>",
        "<!-- /pwa-prototype:shell -->",
    ])


def _insert_before(txt, tag, block):
    m = re.search(tag, txt, flags=re.IGNORECASE)
    if not m:
        return txt, False
    return txt[:m.start()] + block + "\n" + txt[m.start():], True


def inject(site_dir, *, name, short, app_title, **overrides):
    """Turn an assembled site into an installable app. Course-facing strings/colours
    default to the English course's; pass overrides (tabs, book_bar, nudge_html,
    brand, cache_prefix, description, shortcuts, aria_*) for another course."""
    S = _settings(**overrides)
    site_dir = pathlib.Path(site_dir)
    if not site_dir.is_dir():
        raise SystemExit(f"pwa_inject: site dir not found: {site_dir}")
    icon_src = pathlib.Path(__file__).resolve().parent / "pwa"

    # 1. manifest + service worker at the site root.
    (site_dir / "manifest.json").write_text(
        json.dumps(_manifest(name, short, S), indent=2) + "\n", encoding="utf-8")
    (site_dir / "sw.js").write_text(_sw_js(S), encoding="utf-8")

    # 2. icons + splash images at the site root.
    icons = ["icon-192.png", "icon-512.png", "icon-maskable-512.png",
             "apple-touch-icon.png", "favicon-32.png"]
    missing = [i for i in icons if not (icon_src / i).exists()]
    if missing:
        raise SystemExit(f"pwa_inject: missing icons in {icon_src}: {missing} "
                         f"(run: python build/gen_assets.py)")
    for i in icons:
        shutil.copyfile(icon_src / i, site_dir / i)
    (site_dir / "splash").mkdir(exist_ok=True)
    for (w, h, dpr) in SPLASH_DEVICES:
        fn = splash_name(w, h, dpr)
        src = icon_src / "splash" / fn
        if not src.exists():
            raise SystemExit(f"pwa_inject: missing splash {fn} (run: python build/gen_assets.py)")
        shutil.copyfile(src, site_dir / "splash" / fn)

    # 3. inject head + app shell into every HTML page (idempotent; skip decks).
    patched = 0
    for html_path in site_dir.rglob("*.html"):
        rel = html_path.relative_to(site_dir)
        if rel.parts and rel.parts[0] == "decks":
            continue
        txt = html_path.read_text(encoding="utf-8")
        if HEAD_MARKER in txt:
            continue
        prefix = _prefix_for(html_path, site_dir)
        kind = "book" if rel.name == "book.html" else "default"
        txt, ok_head = _insert_before(txt, r"</head>", _head_block(prefix, app_title, S))
        txt, _ = _insert_before(txt, r"</body>", _shell_block(prefix, kind, S))
        if kind == "book" and getattr(S, "goatcounter", None):
            txt, _ = _insert_before(txt, r"</body>", f"<script>{_book_analytics_js()}</script>")
        if ok_head:
            html_path.write_text(txt, encoding="utf-8")
            patched += 1

    print(f"  · PWA prototype ← manifest + sw.js + {len(icons)} icons + "
          f"{len(SPLASH_DEVICES)} splash, app shell on {patched} page(s)")
