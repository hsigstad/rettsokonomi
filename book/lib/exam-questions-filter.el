;;; exam-questions-filter.el --- Export filter for exam question blocks

(require 'ox)
(require 'ox-html)

(defvar exam-question-counter 0
  "Counter for automatic numbering of exam questions within a chapter.")

(defvar exam-question-label "Question"
  "Word prefixed to exam-question numbers, e.g. \"Question 11.2\". A course may
set this in book-config.el (e.g. \"Oppgave\" for Norwegian).")

(defvar exam-goodanswer-label "What a Good Answer Should Contain"
  "Header of the guidance sub-box. Override per course in book-config.el.")

(defvar exam-solution-label "Example solution"
  "Header of the worked-solution sub-box. Override per course in book-config.el.")

(defvar exam-solution-gate nil
  "When non-nil, gate exam-question solutions by date: an examquestion's
good-answer and example-solution blocks are omitted from the exported HTML until
its `#+PROPERTY: release YYYY-MM-DD' date has passed (relative to `exam-as-of').
Gated solutions are genuinely absent from the file, not merely hidden. Questions
without a release date are always shown. Set in book-config.el.")

(defvar exam-as-of nil
  "Build \"as-of\" date as YYYY-MM-DD for solution gating; nil means today.
Set from the build script (e.g. an --as-of flag) to preview a future release.")

(defvar exam-solution-pending-label "Solution released after it is covered in class."
  "Note shown in place of a gated (not-yet-released) solution. A trailing
\" (DATE)\" is appended automatically when a release date is known.")

(defun exam-today ()
  "The gating reference date as YYYY-MM-DD (`exam-as-of' or today)."
  (or exam-as-of (format-time-string "%Y-%m-%d")))

(defun exam-extract-property (content name)
  "Return the value of `#+PROPERTY: NAME <value>' in CONTENT, or nil."
  (when content
    (with-temp-buffer
      (insert content)
      (goto-char (point-min))
      (when (re-search-forward
             (concat "^#\\+PROPERTY:[ \t]*" (regexp-quote name) "[ \t]+\\([^ \t\n]+\\)")
             nil t)
        (match-string 1)))))

(defun exam-solution-released-p (release-date)
  "Non-nil if a solution with RELEASE-DATE (YYYY-MM-DD string, or nil) is released.
Always released when gating is off or no release date is set; otherwise released
once RELEASE-DATE is on or before `exam-today'."
  (or (not exam-solution-gate)
      (null release-date)
      (not (string< (exam-today) release-date))))

(defvar exam-chapter-number-map nil
  "Per-book map from question-ID prefix to chapter number, as an alist of
\(PREFIX-REGEXP . CHAPTER-NUMBER-STRING).  A book supplies its own map in its
book-config.el (loaded before this filter); for example:

  (setq exam-chapter-number-map
        '((\"^criminal-law\" . \"11\")
          (\"^tort-law\"     . \"12\") ...))

When nil (or no prefix matches) exam questions fall back to sequential
numbering.  This is the ONLY course coupling in the exam filter.")

(defun exam-chapter-number-for-id (id)
  "Return the chapter-number string for question ID via `exam-chapter-number-map',
or nil if no prefix matches."
  (catch 'found
    (dolist (pair exam-chapter-number-map)
      (when (string-match (car pair) id)
        (throw 'found (cdr pair))))
    nil))

(defun exam-reset-counter ()
  "Reset the exam question counter (call at start of each chapter export)."
  (setq exam-question-counter 0))

(defun exam-parse-raw-block (element)
  "Parse raw content from special block ELEMENT.
Returns the raw org-mode text."
  (let ((begin (org-element-property :begin element))
        (end (org-element-property :end element)))
    (when (and begin end)
      (save-excursion
        (goto-char begin)
        ;; Skip to just past the #+begin_examquestion line. Search rather than
        ;; `forward-line 1': when the block carries an affiliated keyword such as
        ;; `#+ATTR_HTML:', org-element's :begin points at that keyword, not at the
        ;; #+begin line, so a blind forward-line would leave #+begin_examquestion
        ;; inside the content and leak it into the exported question text.
        (re-search-forward "^#\\+begin_examquestion" end t)
        (forward-line 1)
        (let ((content-start (point)))
          ;; Find the #+end_examquestion line
          (goto-char end)
          (re-search-backward "^#\\+end" nil t)
          (buffer-substring-no-properties content-start (point)))))))

(defun exam-parse-attributes (attr-string)
  "Parse exam question attributes from ATTR-STRING.
Returns a plist with :id key."
  (when (and attr-string (stringp attr-string))
    (let ((id nil))
      (when (string-match ":data-question-id +\\([^ ]+\\)" attr-string)
        (setq id (match-string 1 attr-string)))
      (list :id id))))

(defun exam-parse-nested-block (content block-name)
  "Extract content from nested block BLOCK-NAME within CONTENT string."
  (let ((start-pattern (concat "^#\\+begin_" block-name))
        (end-pattern (concat "^#\\+end_" block-name)))
    (with-temp-buffer
      (insert content)
      (goto-char (point-min))
      (when (re-search-forward start-pattern nil t)
        (forward-line 1)
        (let ((block-start (point)))
          (when (re-search-forward end-pattern nil t)
            (beginning-of-line)
            (buffer-substring-no-properties block-start (point))))))))

(defun exam-extract-title (content)
  "Extract the #+EXAM_TITLE: line from CONTENT.
Uses #+EXAM_TITLE: (not #+TITLE:) so the block's title does not leak into the
exported document's <title> element."
  (with-temp-buffer
    (insert content)
    (goto-char (point-min))
    (when (re-search-forward "^#\\+EXAM_TITLE:[[:space:]]*\\(.*\\)$" nil t)
      (match-string 1))))

(defun exam-split-title (title)
  "Split TITLE into a cons (BASE . SOURCE) on a trailing parenthetical.
E.g. \"Skatteunndragelse (Eksamensøving 2)\" → (\"Skatteunndragelse\" . \"Eksamensøving 2\").
SOURCE is nil when TITLE has no trailing \" (…)\". The source label is rendered
as a separate right-aligned tag, so the parentheses are dropped."
  (if (and title (string-match "\\`\\(.*?\\)[ \t]*(\\([^()]+\\))[ \t]*\\'" title))
      (cons (string-trim (match-string 1 title)) (match-string 2 title))
    (cons title nil)))

(defun exam-extract-question-text (content)
  "Extract question text (everything before nested blocks or after TITLE)."
  (with-temp-buffer
    (insert content)
    (goto-char (point-min))

    ;; Skip EXAM_TITLE line if present
    (when (re-search-forward "^#\\+EXAM_TITLE:" nil t)
      (forward-line 1))

    (let ((start (point)))
      ;; Find first nested block
      (if (re-search-forward "^#\\+begin_\\(goodanswer\\|examplesolution\\)" nil t)
          (progn
            (beginning-of-line)
            (string-trim (buffer-substring-no-properties start (point))))
        ;; No nested blocks, take everything
        (string-trim (buffer-substring-no-properties start (point-max)))))))

(defun exam-resolve-customid-links (s)
  "Rewrite [[#custom-id][desc]] links in S to literal HTML anchors.
The examquestion sub-blocks below are rendered with `org-export-string-as',
which parses each fragment in isolation — so the book's CUSTOM_ID registry is
NOT in scope and any [[#foo]] cross-reference would export as a broken link.
Converting them to @@html:<a href=\"#foo\">@@desc@@html:</a>@@ (which org passes
through verbatim) yields a working anchor on the single-page book, where the
#foo targets exist. Non-CUSTOM_ID links and bare [[#foo]] (no description) are
left untouched."
  (if (not s) s
    (replace-regexp-in-string
     "\\[\\[#\\([A-Za-z0-9_-]+\\)\\]\\[\\([^]]+\\)\\]\\]"
     "@@html:<a href=\"#\\1\">@@\\2@@html:</a>@@"
     s t)))

(defun exam-transcode-special-block (special-block contents info)
  "Custom transcoder for special blocks, handling examquestion type.
Falls back to activation-transcode-special-block if available, or org-html-special-block."
  (if (string= (org-element-property :type special-block) "examquestion")
      (let* ((attrs-list (org-element-property :attr_html special-block))
             (attrs-string (when attrs-list (car attrs-list)))
             (parsed-attrs (exam-parse-attributes attrs-string))
             (id (plist-get parsed-attrs :id))
             (raw-content (exam-parse-raw-block special-block)))

        (if (and id raw-content)
            (let* ((title (exam-extract-title raw-content))
                   (title-split (exam-split-title title))
                   (title-base (car title-split))
                   (title-source (cdr title-split))
                   (question-text (exam-extract-question-text raw-content))
                   (good-answer (exam-parse-nested-block raw-content "goodanswer"))
                   (example-solution (exam-parse-nested-block raw-content "examplesolution"))
                   ;; Date-gating: hide solution + guidance until the release date.
                   (release-date (exam-extract-property raw-content "release"))
                   (released (exam-solution-released-p release-date))
                   ;; Extract chapter and question numbers from ID.
                   ;; The prefix->number map is per-book (see exam-chapter-number-map).
                   (chapter-num (exam-chapter-number-for-id id))
                   (question-num-match (string-match "-eq\\([0-9]+\\)" id))
                   (question-num-str (when question-num-match
                                      (match-string 1 id)))
                   (numbered-title (if (and chapter-num question-num-str)
                                      (concat exam-question-label " " chapter-num "." question-num-str
                                              (when title-base (concat ": " title-base)))
                                    ;; Fallback to old numbering if pattern doesn't match
                                    (let ((fallback-num (setq exam-question-counter (1+ exam-question-counter))))
                                      (concat exam-question-label " " (number-to-string fallback-num)
                                              (when title-base (concat ": " title-base)))))))

              ;; Convert org content to HTML for nested blocks. When a solution
              ;; is not yet released, it is NOT rendered — so it never enters the
              ;; exported file (not merely hidden with CSS/JS).
              (let ((good-html (when (and released good-answer)
                               (org-export-string-as (exam-resolve-customid-links good-answer) 'html t)))
                    (solution-html (when (and released example-solution)
                                    (org-export-string-as (exam-resolve-customid-links example-solution) 'html t)))
                    (question-html (org-export-string-as (exam-resolve-customid-links question-text) 'html t)))

                (concat
                 "<div class=\"exam-question\" id=\"exam-q-" id "\">\n"
                 "  <div class=\"exam-question-header\" onclick=\"toggleExamQuestion('" id "')\">\n"
                 "    <span class=\"exam-question-arrow\">▶</span>\n"
                 "    <span class=\"exam-question-title\">" numbered-title "</span>\n"
                 (when title-source
                   (concat "    <span class=\"exam-question-source\">" title-source "</span>\n"))
                 "  </div>\n"
                 "  <div class=\"exam-question-content\" id=\"content-" id "\" style=\"display: none;\">\n"
                 "    <div class=\"exam-question-text\">\n"
                 question-html
                 "    </div>\n"

                 ;; Solution not yet released → a small note in place of the boxes.
                 (when (and (not released) (or good-answer example-solution))
                   (concat
                    "    <div class=\"exam-solution-pending\">" exam-solution-pending-label
                    (when release-date (concat " (" release-date ")")) "</div>\n"))

                 ;; Good answer box
                 (when good-html
                   (concat
                    "    <div class=\"exam-subbox good-answer\">\n"
                    "      <div class=\"exam-subbox-header\" onclick=\"confirmShowGoodAnswer('good-" id "')\">\n"
                    "        <span class=\"exam-subbox-arrow\">▶</span>\n"
                    "        <span class=\"exam-subbox-title\">" exam-goodanswer-label "</span>\n"
                    "      </div>\n"
                    "      <div class=\"exam-subbox-content\" id=\"good-" id "\" style=\"display: none;\">\n"
                    good-html
                    "      </div>\n"
                    "    </div>\n"))

                 ;; Example solution box with confirmation gate
                 (when solution-html
                   (concat
                    "    <div class=\"exam-subbox example-solution\">\n"
                    "      <div class=\"exam-subbox-header\" onclick=\"confirmShowSolution('solution-" id "')\">\n"
                    "        <span class=\"exam-subbox-arrow\">▶</span>\n"
                    "        <span class=\"exam-subbox-title\">" exam-solution-label "</span>\n"
                    "      </div>\n"
                    "      <div class=\"exam-subbox-content\" id=\"solution-" id "\" style=\"display: none;\">\n"
                    solution-html
                    "      </div>\n"
                    "    </div>\n"))

                 "  </div>\n"
                 "</div>\n")))

          ;; No ID or content, use default
          (if (fboundp 'activation-transcode-special-block)
              (activation-transcode-special-block special-block contents info)
            (org-html-special-block special-block contents info))))

    ;; Not examquestion, try activation question handler or use default
    (if (fboundp 'activation-transcode-special-block)
        (activation-transcode-special-block special-block contents info)
      (org-html-special-block special-block contents info))))

;; Define derived backend extending activation-html (or html if activation not loaded)
(org-export-define-derived-backend 'exam-html 'html
  :translate-alist '((special-block . exam-transcode-special-block)))

(provide 'exam-questions-filter)
;;; exam-questions-filter.el ends here
