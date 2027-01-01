#!/bin/bash
# Export the Rettsøkonomi book (org-mode) to a single self-contained HTML file.
#
#   ./export_to_html.sh            # builds ../book/book-html.html
#
# Uses the shared book toolkit vendored into ../book/lib/ (filters, style.css,
# wrapper includes) + this course's glossary-data.el, book-config.el and
# build/terms_glossary.json. Publish/deploy targets are intentionally omitted
# here — add them (or a deploy_site.sh) once the book is ready to go live.
set -e

# Options:
#   --gate            Build the STUDENT version: date-gate exam solutions so a
#                     solution is absent until its #+PROPERTY: release date has
#                     passed. Without it (default) every solution is shown — the
#                     instructor/local + cockpit view.
#   --as-of DATE      With --gate, pin the reference date (default = today) to
#                     preview what students will see on DATE.
GATE=""
ASOF=""
while [ $# -gt 0 ]; do
  case "$1" in
    --gate) GATE=1 ;;
    --as-of) ASOF="${2:-}"; shift ;;
  esac
  shift
done

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BOOK_DIR="$(cd "$SCRIPT_DIR/../book" && pwd)"
INPUT_ORG="$BOOK_DIR/book-html.org"
INPUT_BASE="book-html"
HTML_FILE="$INPUT_BASE.html"

GREEN='\033[0;32m'; BLUE='\033[0;34m'; YELLOW='\033[1;33m'; NC='\033[0m'
cd "$BOOK_DIR"

# 1. Assemble the served stylesheet: shared base + optional course widget CSS.
if [ -f "lib/style.css" ]; then
    cat lib/style.css $( [ -f style-widget.css ] && echo style-widget.css ) > style.css
fi

# 1a. Gate: lint the active øving solutions before they are single-sourced, so a
#     malformed solution (missing goodanswer/examplesolution block, heading or
#     nested block inside, MST-notation drift) aborts the build instead of
#     shipping a broken/stale book. See build/lint_solutions.py.
python3 "$SCRIPT_DIR/lint_solutions.py" --fail-on error || {
    echo "lint_solutions gate failed — fix the solution(s) above before building"; exit 1; }

# 1b. Single-source exam questions from the øvinger: generate the heading-free
#     fragments that each chapter's `#+PROPERTY: oving …` block INCLUDEs.
python3 "$SCRIPT_DIR/inject_oving.py" || { echo "inject_oving failed"; exit 1; }

# 2. Org -> HTML via the shared derived-backend filters (in lib/).
printf "${BLUE}Exporting org -> HTML...${NC}\n"
emacs --batch \
    --load="$SCRIPT_DIR/export-init.el" \
    --load="$BOOK_DIR/glossary-data.el" \
    --load="$BOOK_DIR/lib/tooltip-filter.el" \
    --load="$BOOK_DIR/lib/activation-questions-filter.el" \
    --load="$BOOK_DIR/lib/exam-questions-filter.el" \
    --load="$BOOK_DIR/book-config.el" \
    --eval "(when (> (length \"$GATE\") 0) (setq exam-solution-gate t))" \
    --eval "(when (> (length \"$ASOF\") 0) (setq exam-as-of \"$ASOF\"))" \
    --visit="$INPUT_ORG" \
    --eval "(org-export-to-file 'exam-html \"$HTML_FILE\")"
[ -f "$HTML_FILE" ] || { echo "HTML not produced"; exit 1; }
printf "${GREEN}✓ HTML export successful${NC}\n"

# 3. Post-process: term tooltips (course glossary) + mobile back button.
python3 "$SCRIPT_DIR/add_tooltips.py" "$HTML_FILE" "$HTML_FILE" "$SCRIPT_DIR/terms_glossary.json" 2>&1 \
    | grep -v "^Loading\|^Loaded\|^Processing\|^Found\|^Writing" || true
python3 "$SCRIPT_DIR/add_back_button.py" "$HTML_FILE" "$HTML_FILE" >/dev/null 2>&1 || true

printf "${GREEN}✓ Book built:${NC} $BOOK_DIR/$HTML_FILE\n"
printf "  Preview: cd %s && python3 -m http.server 8000  ->  http://localhost:8000/%s\n" "$BOOK_DIR" "$HTML_FILE"
