;;; tooltip-filter.el --- Export filter to add tooltips to foundation concept links

;; This filter modifies already-exported links to add tooltip markup
;; for foundation concept links that have definitions in glossary-data.el.
;;
;; For HTML export: adds class="foundation-term" and data-definition attribute
;; For LaTeX export: wraps links in \pdftooltip command

(require 'ox)
(require 'glossary-data)

(defun foundation-normalize-to-id (text)
  "Normalize TEXT to custom-id format: lowercase, spaces to hyphens.
For example, 'Moral Hazard' becomes 'moral-hazard'."
  (replace-regexp-in-string
   "[^a-z0-9-]" ""
   (replace-regexp-in-string
    "[ ]+" "-"
    (downcase text))))

(defun foundation-link-filter-html (text backend info)
  "Add tooltip data to HTML links pointing to foundation concepts.

TEXT is the transcoded link (already in HTML format).
BACKEND is the export backend.
INFO is the plist containing export state information.

Returns modified HTML if the link points to a foundation concept with a definition.
Looks up definition by normalized link text first, then falls back to href custom-id.
This allows different tooltips for links like [[#same-section][term A]] vs [[#same-section][term B]]."
  (when (org-export-derived-backend-p backend 'html)
    (if (string-match "\\(<a href=\"#\\([a-z-]+\\)\"\\([^>]*\\)>\\([^<]+\\)</a>\\)\\(.*\\)" text)
        (let* ((full-link (match-string 1 text))
               (custom-id (match-string 2 text))
               (other-attrs (match-string 3 text))
               (link-text (match-string 4 text))
               (trailing (match-string 5 text))
               ;; Normalize link text to id format for lookup
               (normalized-text (foundation-normalize-to-id link-text))
               ;; Try link-text-based lookup first, then fall back to custom-id
               (definition (or (cadr (assoc normalized-text glossary-definitions))
                              (cadr (assoc custom-id glossary-definitions)))))
          (if definition
              (let ((escaped-def (replace-regexp-in-string "\"" "&quot;" definition)))
                (concat
                 (format "<a href=\"#%s\"%s class=\"foundation-term\" data-definition=\"%s\" aria-label=\"%s. %s\" tabindex=\"0\">%s</a>"
                         custom-id
                         other-attrs
                         escaped-def
                         link-text
                         escaped-def
                         link-text)
                 trailing))
            ;; No definition found, return original
            text))
      ;; Doesn't match expected pattern, return original
      text)))

(defun foundation-link-filter-latex (text backend info)
  "Wrap LaTeX hyperref links to foundation concepts with \\pdftooltip.

TEXT is the transcoded link (already in LaTeX format).
BACKEND is the export backend.
INFO is the plist containing export state information.

Like the HTML filter, looks up by normalized link text first, then custom-id."
  (when (org-export-derived-backend-p backend 'latex)
    (if (string-match "\\(\\\\hyperref\\[\\([^]]+\\)\\]{\\([^}]+\\)}\\)\\(.*\\)" text)
        (let* ((full-link (match-string 1 text))
               (label (match-string 2 text))
               (link-text (match-string 3 text))
               (trailing (match-string 4 text))
               ;; Extract custom-id from label (usually sec:custom-id or org...)
               (custom-id (if (string-match "sec:\\([a-z-]+\\)" label)
                             (match-string 1 label)
                           nil))
               ;; Normalize link text for lookup
               (normalized-text (foundation-normalize-to-id link-text))
               ;; Try link-text-based lookup first, then fall back to custom-id
               (definition (or (cadr (assoc normalized-text glossary-definitions))
                              (when custom-id
                                (cadr (assoc custom-id glossary-definitions))))))
          (if definition
              (let ((escaped-def (replace-regexp-in-string
                                 "[\\\\{}%&$#_~^]" "\\\\\\&" definition)))
                (concat (format "\\pdftooltip{%s}{%s}" full-link escaped-def) trailing))
            ;; No definition found, return original
            text))
      ;; Doesn't match expected pattern, return original
      text)))

(defun foundation-link-filter-combined (text backend info)
  "Combined filter that handles both HTML and LaTeX export.

TEXT is the transcoded content.
BACKEND is the export backend.
INFO is the export plist."
  (cond
   ((org-export-derived-backend-p backend 'html)
    (foundation-link-filter-html text backend info))
   ((org-export-derived-backend-p backend 'latex)
    (foundation-link-filter-latex text backend info))
   (t text)))

;; Register the combined filter
(add-to-list 'org-export-filter-link-functions 'foundation-link-filter-combined)

(provide 'tooltip-filter)

;;; tooltip-filter.el ends here
