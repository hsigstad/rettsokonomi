#!/usr/bin/env python3
"""
Add mobile back button to HTML file.

This script injects a floating back button that appears only on mobile devices,
allowing users to navigate back after clicking internal links.

Usage: python3 add_back_button.py input.html output.html
"""

import sys
import re

# HTML and JavaScript to inject
BACK_BUTTON_HTML = '''
<!-- Mobile back button -->
<button class="mobile-back-button" aria-label="Go back" title="Go back">
  <svg width="16" height="16" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg">
    <path d="M10 12L6 8L10 4" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
  </svg>
  Back
</button>

<script>
(function() {
  var backBtn = document.querySelector('.mobile-back-button');
  if (!backBtn) return;

  // Track navigation within the page
  var navigationStack = [];
  var isInternalNav = false;

  // Listen for hash changes (internal anchor navigation)
  window.addEventListener('hashchange', function() {
    if (!isInternalNav) {
      // User clicked a link, save current position
      navigationStack.push(window.location.hash);
    }
    isInternalNav = false;
    updateButtonState();
  });

  // Handle back button click
  backBtn.addEventListener('click', function() {
    if (navigationStack.length > 0) {
      isInternalNav = true;
      navigationStack.pop();
      window.history.back();
    }
  });

  function updateButtonState() {
    // Enable if there's navigation history or browser history
    backBtn.disabled = navigationStack.length === 0 && window.history.length <= 1;
  }

  // Initial state
  updateButtonState();

  // Also update on popstate (browser back/forward)
  window.addEventListener('popstate', function() {
    if (navigationStack.length > 0) {
      navigationStack.pop();
    }
    updateButtonState();
  });
})();
</script>
'''


def add_back_button(html_content: str) -> str:
    """Insert the back button HTML before the closing </body> tag."""
    # Find the closing body tag and insert before it
    pattern = r'(</body>)'
    replacement = BACK_BUTTON_HTML + r'\n\1'

    result = re.sub(pattern, replacement, html_content, count=1, flags=re.IGNORECASE)

    return result


def main():
    if len(sys.argv) < 3:
        print("Usage: python3 add_back_button.py input.html output.html")
        sys.exit(1)

    input_file = sys.argv[1]
    output_file = sys.argv[2]

    # Read input
    with open(input_file, 'r', encoding='utf-8') as f:
        html_content = f.read()

    # Check if already processed
    if 'mobile-back-button' in html_content:
        print("Back button already present, skipping.")
        # Still write output in case input != output
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
        return

    # Add back button
    result = add_back_button(html_content)

    # Write output
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(result)

    print("Back button added successfully.")


if __name__ == '__main__':
    main()
