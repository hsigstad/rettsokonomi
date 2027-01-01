#!/usr/bin/env bash
#
# build/deploy_site.sh — build and (optionally) deploy the Rettsøkonomi student site.
#
# Canonical sources in the repo:
#   docs/course.json     → the roadmap / landing page (Forelesningsplan)
#   slides/reveal/        → the reveal.js decks (Lysbilder)
#   assignments/*.org     → eksamensøvinger (oppgave + eksempelsvar)
#   book/book-html.html   → the textbook (built on the shared teach/book toolkit)
# build/build_site.py (thin) delegates to the shared, vendored studentsite.py.
# Deploying force-pushes the assembled site to gh-pages as a single orphan commit,
# which GitHub Pages serves. gh-pages is rewritten from scratch each deploy.
#
# Usage:
#   build/deploy_site.sh                # assemble + deploy to gh-pages (needs push access)
#   build/deploy_site.sh --build        # assemble into ./_site only; do NOT push
#   build/deploy_site.sh --preview      # write docs/index.html only (fast local preview)
#   build/deploy_site.sh --as-of DATE   # pin "today" for eksempelsvar date-gating
#   build/deploy_site.sh --help
#
# Live site (once Pages → Settings → Pages → Deploy from a branch → gh-pages):
#   https://hsigstad.github.io/rettsokonomi/
#
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$SCRIPT_DIR/.." && pwd)"
SITE="$REPO/_site"
BRANCH="gh-pages"

MODE="deploy"            # deploy | build | preview
ASOF=""
while [ $# -gt 0 ]; do
  case "$1" in
    --build)      MODE="build" ;;
    --preview)    MODE="preview" ;;
    --as-of)   ASOF="$2"; shift ;;
    --as-of=*) ASOF="${1#*=}" ;;
    -h|--help)
      awk 'NR==1{next} /^#/{sub(/^# ?/,"");print;next} {exit}' "${BASH_SOURCE[0]}"
      exit 0 ;;
    *) echo "Unknown option: $1 (try --help)" >&2; exit 2 ;;
  esac
  shift
done

ASOF_ARG=()
[ -n "$ASOF" ] && ASOF_ARG=(--as-of "$ASOF")

cd "$REPO"

if [ "$MODE" = "preview" ]; then
  python3 build/build_site.py "${ASOF_ARG[@]}"
  echo "→ open docs/index.html in a browser (deck/øving links resolve only on the full site)"
  exit 0
fi

echo "Assembling site → _site/ ..."
python3 build/build_site.py --assemble "$SITE" "${ASOF_ARG[@]}"

echo "Building NotebookLM source files → _site/notebooklm/ ..."
python3 build/build_notebooklm.py --out "$SITE/notebooklm"

# NB: downloadable deck PDFs (decks/intro.pdf, …) are published by
# build/build_site.py during --assemble above, so they land in BOTH this local
# deploy and the CI deploy (.github/workflows/pages.yml). Don't re-copy here.

if [ "$MODE" = "build" ]; then
  echo "→ built _site/ only (no deploy). Serve it with:  python3 -m http.server -d _site 8000"
  exit 0
fi

ORIGIN="$(git -C "$REPO" remote get-url origin)"
if [ -z "$ORIGIN" ]; then
  echo "✗ no 'origin' remote configured — cannot deploy." >&2
  exit 1
fi

echo "Deploying _site/ → $BRANCH  (origin: $ORIGIN)"
(
  cd "$SITE"
  rm -rf .git
  git init -q -b "$BRANCH"
  git add -A
  git -c user.name="deploy" -c user.email="deploy@localhost" \
      commit -q -m "Deploy course site from $(git -C "$REPO" rev-parse --short HEAD)"
  git push -f "$ORIGIN" "$BRANCH:$BRANCH"
  rm -rf .git
)

echo "✓ deployed. If Pages is set to serve the '$BRANCH' branch, the site updates in ~1 min:"
echo "  https://hsigstad.github.io/rettsokonomi/"
