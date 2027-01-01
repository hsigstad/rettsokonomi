#!/usr/bin/env python3
"""
Add tooltips to technical terms in the HTML book.

Supports terms with:
- Both Norwegian translation and English definition
- Only Norwegian translation
- Only English definition

First occurrence per chapter: shows inline Norwegian (if available) + tooltip
Subsequent occurrences: tooltip only

Usage:
    python add_tooltips.py input.html output.html
    python add_tooltips.py input.html  (overwrites input)
"""

import os
import json
import re
import sys
from pathlib import Path


def load_terms(terms_file: Path) -> list[dict]:
    """Load terms database from JSON file."""
    with open(terms_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return data['terms']


def build_tooltip_content(norwegian: str | None, definition: str | None) -> str:
    """Build tooltip content from available fields.

    Format: "Norwegian. Definition..." or just one if the other is missing.
    """
    if norwegian and definition:
        # Capitalize Norwegian term for display
        norwegian_cap = norwegian[0].upper() + norwegian[1:] if norwegian else ""
        return f"{norwegian_cap}. {definition}"
    elif norwegian:
        return norwegian[0].upper() + norwegian[1:]
    elif definition:
        return definition
    return ""


def create_tooltip_span(term_text: str, norwegian: str | None, definition: str | None, anchor: str | None = None) -> str:
    """Create HTML span with tooltip for a term.

    Only adds tooltip - inline Norwegian translations are hardcoded in org source.
    If anchor is provided, adds data-anchor for "Read more" link to foundation chapter.
    """
    if not norwegian and not definition:
        # No tooltip content, return unchanged
        return term_text

    # Build attributes
    attrs = 'class="term-with-tooltip"'

    if norwegian:
        # Capitalize and escape
        norwegian_cap = norwegian[0].upper() + norwegian[1:]
        norwegian_cap = norwegian_cap.replace('"', '&quot;')
        attrs += f' data-norwegian="{norwegian_cap}"'

    if definition:
        definition_escaped = definition.replace('"', '&quot;')
        attrs += f' data-definition="{definition_escaped}"'

    if anchor:
        attrs += f' data-anchor="{anchor}"'

    return f'<span {attrs}>{term_text}</span>'


def find_chapter_boundaries(html: str) -> list[tuple[int, int]]:
    """Find start/end positions of each chapter in the HTML."""
    # Chapters are marked with <div id="outline-container-..." class="outline-2">
    chapter_pattern = re.compile(r'<div[^>]*class="outline-2"[^>]*>', re.IGNORECASE)

    matches = list(chapter_pattern.finditer(html))

    if not matches:
        # No chapter divisions found, treat whole document as one chapter
        return [(0, len(html))]

    boundaries = []
    for i, match in enumerate(matches):
        start = match.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(html)
        boundaries.append((start, end))

    return boundaries


def is_inside_tag_or_processed(html: str, pos: int) -> bool:
    """Check if position is inside an HTML tag, LaTeX math, or already processed."""
    before = html[:pos]

    # Check if inside a tag (between < and >)
    last_open = before.rfind('<')
    last_close = before.rfind('>')
    if last_open > last_close:
        return True

    # Check if inside a tooltip span by finding last tooltip open and its close
    last_tooltip_open = before.rfind('<span class="term-with-tooltip"')
    if last_tooltip_open >= 0:
        # Find the closing </span> after the tooltip open
        after_open = before[last_tooltip_open:]
        # Count span opens and closes after the tooltip open
        span_opens = after_open.count('<span')
        span_closes = after_open.count('</span>')
        if span_opens > span_closes:
            return True

    # Check if inside LaTeX display math \[ ... \]
    # Find the last \[ and last \] before this position
    last_display_open = before.rfind('\\[')
    last_display_close = before.rfind('\\]')
    if last_display_open >= 0 and last_display_open > last_display_close:
        return True

    # Check if inside LaTeX inline math \( ... \)
    last_inline_open = before.rfind('\\(')
    last_inline_close = before.rfind('\\)')
    if last_inline_open >= 0 and last_inline_open > last_inline_close:
        return True

    return False


def process_chapter(chapter_html: str, terms: list[dict]) -> str:
    """Process a single chapter, adding tooltips to all term occurrences."""

    for term in terms:
        english = term['english']
        norwegian = term.get('norwegian')
        definition = term.get('definition')
        anchor = term.get('anchor')

        # Skip if no tooltip content
        if not norwegian and not definition:
            continue

        # Create pattern that matches the term with word boundaries
        # Case insensitive, but preserve original case in output
        pattern = re.compile(
            r'(?<![a-zA-Z-])(' + re.escape(english) + r')(?![a-zA-Z-])',
            re.IGNORECASE
        )

        # Find all matches and process from end to start (to preserve positions)
        matches = list(pattern.finditer(chapter_html))

        # Process from end to start to preserve string positions
        for match in reversed(matches):
            # Skip if inside tag or already processed
            if is_inside_tag_or_processed(chapter_html, match.start()):
                continue

            original_text = match.group(1)
            replacement = create_tooltip_span(original_text, norwegian, definition, anchor)

            chapter_html = chapter_html[:match.start()] + replacement + chapter_html[match.end():]

    return chapter_html


def process_html(html: str, terms: list[dict]) -> str:
    """Process HTML and add tooltips for all terms."""

    # Sort terms by length (longest first) to handle overlapping terms
    terms_sorted = sorted(terms, key=lambda t: len(t['english']), reverse=True)

    # Find chapter boundaries
    chapters = find_chapter_boundaries(html)
    print(f"Found {len(chapters)} chapters")

    # Process each chapter separately to track first occurrences
    result_parts = []
    last_end = 0

    for i, (chapter_start, chapter_end) in enumerate(chapters):
        # Add content before this chapter
        result_parts.append(html[last_end:chapter_start])

        # Process this chapter
        chapter_html = html[chapter_start:chapter_end]
        chapter_html = process_chapter(chapter_html, terms_sorted)
        result_parts.append(chapter_html)

        last_end = chapter_end

    # Add any remaining content after last chapter
    result_parts.append(html[last_end:])

    return ''.join(result_parts)


def add_tooltip_css(html: str) -> str:
    """Add CSS for the tooltip classes if not already present."""

    css = '''
/* Term tooltips (Norwegian translations and definitions) */
.term-with-tooltip {
  position: relative;
  cursor: help;
}

.tooltip-bubble {
  position: absolute;
  left: 50%;
  bottom: calc(100% + 8px);
  transform: translateX(-50%);
  z-index: 1000;
  width: max-content;
  max-width: 350px;
  padding: 0.75rem 1rem;
  background: rgba(27, 27, 27, 0.95);
  color: #ffffff;
  font-family: var(--sans, system-ui, sans-serif);
  font-size: 0.88rem;
  line-height: 1.45;
  border-radius: 6px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
  opacity: 0;
  visibility: hidden;
  transition: opacity 0.15s ease 0.1s, visibility 0.15s ease 0.1s;
}

.tooltip-arrow {
  position: absolute;
  left: 50%;
  bottom: calc(100% + 2px);
  transform: translateX(-50%);
  border: 6px solid transparent;
  border-top-color: rgba(27, 27, 27, 0.95);
  opacity: 0;
  visibility: hidden;
  transition: opacity 0.15s ease 0.1s, visibility 0.15s ease 0.1s;
}

.tooltip-readmore {
  display: block;
  margin-top: 0.5rem;
  padding-top: 0.4rem;
  border-top: 1px solid rgba(255,255,255,0.2);
  color: rgba(255,255,255,0.7);
  font-size: 0.82rem;
}

.tooltip-readmore a {
  color: #8cb4ff;
  text-decoration: none;
}

.tooltip-readmore a:hover {
  color: #b8d4ff;
  text-decoration: underline;
}

/* Desktop: show on hover (term or tooltip) */
@media (min-width: 769px) {
  .term-with-tooltip:hover .tooltip-bubble,
  .term-with-tooltip:hover .tooltip-arrow,
  .term-with-tooltip .tooltip-bubble:hover,
  .term-with-tooltip:has(.tooltip-bubble:hover) .tooltip-arrow {
    opacity: 1;
    visibility: visible;
    pointer-events: auto;
  }

  /* Invisible bridge to prevent gap issues */
  .tooltip-bubble::after {
    content: "";
    position: absolute;
    left: 0;
    right: 0;
    bottom: -10px;
    height: 10px;
  }
}

/* Mobile: show on tap */
.term-with-tooltip.tooltip-active .tooltip-bubble,
.term-with-tooltip.tooltip-active .tooltip-arrow {
  opacity: 1;
  visibility: visible;
  pointer-events: auto;
}

.norwegian-term {
  font-style: italic;
  color: var(--muted, #666);
}

/* Responsive positioning on small screens */
@media (max-width: 600px) {
  .tooltip-bubble {
    left: 0;
    transform: none;
    max-width: calc(100vw - 2rem);
  }
  .tooltip-arrow {
    left: 2rem;
    transform: none;
  }
}
'''

    # Check if CSS already exists
    if '.tooltip-bubble {' in html:
        return html

    # Insert CSS before </style> or </head>
    if '</style>' in html:
        html = html.replace('</style>', css + '\n</style>', 1)
    elif '</head>' in html:
        html = html.replace('</head>', f'<style>{css}</style>\n</head>', 1)

    return html


def add_mobile_js(html: str) -> str:
    """Add JavaScript for tooltip support with clickable 'Read more' links."""

    js = '''
<script>
// Tooltip support with "Read more" links
document.addEventListener('DOMContentLoaded', function() {
  // Use relative links (same document) - anchors should exist in current book
  const BOOK_URL = '';

  document.querySelectorAll('.term-with-tooltip').forEach(function(el) {
    const norwegian = el.getAttribute('data-norwegian');
    const definition = el.getAttribute('data-definition');
    const anchor = el.getAttribute('data-anchor');

    if (!norwegian && !definition) return;

    // Create tooltip element
    const tooltip = document.createElement('div');
    tooltip.className = 'tooltip-bubble';

    // Add Norwegian term in italics (if present)
    if (norwegian) {
      const norwSpan = document.createElement('em');
      norwSpan.className = 'tooltip-norwegian';
      norwSpan.textContent = norwegian;
      tooltip.appendChild(norwSpan);

      if (definition) {
        tooltip.appendChild(document.createTextNode('. '));
      }
    }

    // Add definition (if present)
    if (definition) {
      const defSpan = document.createElement('span');
      defSpan.textContent = definition;
      tooltip.appendChild(defSpan);
    }

    // Add "Read more" link if anchor exists
    if (anchor) {
      const targetEl = document.getElementById(anchor);
      if (targetEl) {
        // Find the heading text (could be the element itself or nearby heading)
        let sectionTitle = '';
        const heading = targetEl.closest('h2, h3, h4') || targetEl.querySelector('h2, h3, h4') || targetEl;
        if (heading) {
          // Get text content, stripping any nested elements like fold arrows
          sectionTitle = heading.textContent.trim().replace(/^[▸▾▶▼]\s*/, '');
        }

        const linkWrapper = document.createElement('div');
        linkWrapper.className = 'tooltip-readmore';
        linkWrapper.appendChild(document.createTextNode('See '));

        const link = document.createElement('a');
        link.href = BOOK_URL + '#' + anchor;
        link.textContent = sectionTitle ? sectionTitle + ' →' : 'more →';
        linkWrapper.appendChild(link);
        tooltip.appendChild(linkWrapper);
      }
    }

    // Add arrow
    const arrow = document.createElement('div');
    arrow.className = 'tooltip-arrow';

    el.appendChild(tooltip);
    el.appendChild(arrow);
  });

  // Mobile: toggle on tap
  document.addEventListener('click', function(e) {
    const term = e.target.closest('.term-with-tooltip');
    const isReadMore = e.target.closest('.tooltip-readmore');

    // Let "Read more" links work normally
    if (isReadMore) return;

    if (term) {
      e.preventDefault();
      const wasActive = term.classList.contains('tooltip-active');

      // Close all tooltips
      document.querySelectorAll('.term-with-tooltip.tooltip-active').forEach(function(el) {
        el.classList.remove('tooltip-active');
      });

      // Toggle this one (unless it was already active)
      if (!wasActive) {
        term.classList.add('tooltip-active');
      }
    } else {
      // Clicked outside - close all
      document.querySelectorAll('.term-with-tooltip.tooltip-active').forEach(function(el) {
        el.classList.remove('tooltip-active');
      });
    }
  });
});
</script>
'''

    # Check if JS already exists
    if "BOOK_URL = 'https://hsigstad" in html:
        return html

    # Insert before </body>
    if '</body>' in html:
        html = html.replace('</body>', js + '\n</body>', 1)

    return html


def main():
    if len(sys.argv) < 2:
        print("Usage: python add_tooltips.py input.html [output.html]")
        print("       If output.html is omitted, overwrites input.html")
        sys.exit(1)

    input_file = Path(sys.argv[1])
    output_file = Path(sys.argv[2]) if len(sys.argv) > 2 else input_file

    # Locate the glossary (course content). Precedence:
    #   1. explicit 3rd CLI arg (the build script passes the course's file)
    #   2. TERMS_GLOSSARY env var
    #   3. terms_glossary.json next to the input HTML (course book dir)
    #   4. terms_glossary.json next to this script (legacy in-course layout)
    # This keeps the shared toolkit content-free: each course supplies its own
    # Norwegian term data.
    script_dir = Path(__file__).parent
    if len(sys.argv) > 3:
        terms_file = Path(sys.argv[3])
    elif os.environ.get('TERMS_GLOSSARY'):
        terms_file = Path(os.environ['TERMS_GLOSSARY'])
    elif (input_file.parent / 'terms_glossary.json').exists():
        terms_file = input_file.parent / 'terms_glossary.json'
    else:
        terms_file = script_dir / 'terms_glossary.json'

    if not terms_file.exists():
        print(f"Error: Terms file not found: {terms_file}")
        sys.exit(1)

    if not input_file.exists():
        print(f"Error: Input file not found: {input_file}")
        sys.exit(1)

    print(f"Loading terms from {terms_file}")
    terms = load_terms(terms_file)
    print(f"Loaded {len(terms)} terms")

    print(f"Processing {input_file}")
    html = input_file.read_text(encoding='utf-8')
    original_size = len(html)

    # Add tooltips for terms
    html = process_html(html, terms)

    # Add CSS and JS for tooltips
    html = add_tooltip_css(html)
    html = add_mobile_js(html)

    print(f"Writing to {output_file}")
    output_file.write_text(html, encoding='utf-8')

    new_size = len(html)
    print(f"Done! Size: {original_size:,} -> {new_size:,} bytes (+{new_size - original_size:,})")


if __name__ == '__main__':
    main()
