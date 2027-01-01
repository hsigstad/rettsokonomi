#!/bin/bash
# Export an exam sensorveiledning (org) to a PDF, from the SAME source that
# feeds the student-site HTML (exams/<year>/exam_solution.org). One source of
# truth; no hand-maintained .tex.
#
#   ./export_exam_pdf.sh [path/to/exam_solution.org]
#
# Default source: ../exams/2026/exam_solution.org. Output: sibling .pdf.
#
# Needs: pandoc + xelatex (both assumed present; studentsite.py already uses
# pandoc for the HTML sensorveiledning).
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="${1:-$SCRIPT_DIR/../exams/2026/exam_solution.org}"
SRC="$(cd "$(dirname "$SRC")" && pwd)/$(basename "$SRC")"
OUT="${SRC%.org}.pdf"

for bin in pandoc xelatex; do
  command -v "$bin" >/dev/null || { echo "ERROR: $bin not found"; exit 1; }
done

# Single-source the question text: copy the case intro + the four questions
# verbatim from the sibling exam.org into the sensorveiledning, so they can't
# drift. Only the question quote-blocks are touched; the model answers are not.
EXAM_SRC="$(dirname "$SRC")/exam.org"
if [ -f "$EXAM_SRC" ]; then
  python3 "$SCRIPT_DIR/sync_exam_questions.py" "$EXAM_SRC" "$SRC" || { echo "sync_exam_questions failed"; exit 1; }
fi

echo "Exporting $SRC -> $OUT"
pandoc "$SRC" \
  --from=org \
  --pdf-engine=xelatex \
  --lua-filter="$SCRIPT_DIR/exam-pdf.lua" \
  --include-in-header="$SCRIPT_DIR/exam-pdf-preamble.tex" \
  -V lang=nb \
  -V papersize=a4 \
  -V geometry:margin=2.4cm \
  -V fontsize=11pt \
  -V linkcolor=black -V urlcolor=black \
  -o "$OUT"

echo "Done: $OUT"
