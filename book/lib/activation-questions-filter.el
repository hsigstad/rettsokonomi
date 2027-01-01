;;; activation-questions-filter.el --- Export filter for activation question blocks

(require 'ox)
(require 'ox-html)

(defun activation-parse-raw-block (element)
  "Parse raw content from special block ELEMENT.
Returns the raw org-mode text including #+QUESTION:, #+OPTION:, etc."
  (let ((begin (org-element-property :begin element))
        (end (org-element-property :end element)))
    (when (and begin end)
      (save-excursion
        (goto-char begin)
        ;; Skip the #+begin_activationquestion line
        (forward-line 1)
        (let ((content-start (point)))
          ;; Find the #+end_activationquestion line
          (goto-char end)
          (re-search-backward "^#\\+end" nil t)
          (buffer-substring-no-properties content-start (point)))))))

(defun activation-parse-attributes (attr-string)
  "Parse activation question attributes from ATTR-STRING.
Returns a plist with :id and :type keys."
  (when (and attr-string (stringp attr-string))
    (let ((id nil)
          (type "radio"))
      (when (string-match ":data-activation-id +\\([^ ]+\\)" attr-string)
        (setq id (match-string 1 attr-string)))
      (when (string-match ":data-activation-type +\\([^ ]+\\)" attr-string)
        (setq type (match-string 1 attr-string)))
      (list :id id :type type))))

(defun activation-transcode-special-block (special-block contents info)
  "Custom transcoder for special blocks, handling activationquestion type."
  (if (string= (org-element-property :type special-block) "activationquestion")
      (let* ((attrs-list (org-element-property :attr_html special-block))
             (attrs-string (when attrs-list (car attrs-list)))
             (parsed-attrs (activation-parse-attributes attrs-string))
             (id (plist-get parsed-attrs :id))
             (type (or (plist-get parsed-attrs :type) "radio"))
             (raw-content (activation-parse-raw-block special-block)))


        (if (and id raw-content)
            ;; Parse and generate HTML
            (let ((question "")
                  (options '())
                  (correct-exp "")
                  (incorrect-exp ""))

              (with-temp-buffer
                (insert raw-content)
                (goto-char (point-min))

                (while (not (eobp))
                  (cond
                   ((looking-at "^#\\+QUESTION:[[:space:]]*\\(.*\\)$")
                    (setq question (match-string 1))
                    (forward-line 1))

                   ((looking-at "^#\\+OPTION:[[:space:]]+\\([a-z]\\)\\(.*\\)$")
                    (let* ((val (match-string 1))
                           (rest (match-string 2))
                           (correct (string-match ":correct" rest)))
                      (forward-line 1)
                      (let ((txt ""))
                        (while (and (not (eobp))
                                   (not (looking-at "^#\\+")))
                          (setq txt (concat txt (buffer-substring (point) (line-end-position)) " "))
                          (forward-line 1))
                        (push (list val (string-trim txt) correct) options))))

                   ((looking-at "^#\\+CORRECT_EXPLANATION:")
                    (forward-line 1)
                    (let ((txt ""))
                      (while (and (not (eobp))
                                 (not (looking-at "^#\\+")))
                        (setq txt (concat txt (buffer-substring (point) (line-end-position)) " "))
                        (forward-line 1))
                      (setq correct-exp (string-trim txt))))

                   ((looking-at "^#\\+INCORRECT_EXPLANATION:")
                    (forward-line 1)
                    (let ((txt ""))
                      (while (and (not (eobp))
                                 (not (looking-at "^#\\+")))
                        (setq txt (concat txt (buffer-substring (point) (line-end-position)) " "))
                        (forward-line 1))
                      (setq incorrect-exp (string-trim txt))))

                   (t (forward-line 1)))))

              (let* ((options-ordered (nreverse options))  ; Reverse once and store
                     (input-type (if (string= type "checkbox") "checkbox" "radio"))
                     (input-name (concat id "-answer"))
                     (correct-opts (seq-filter (lambda (opt) (nth 2 opt)) options-ordered))
                     (correct-val (if (string= type "checkbox")
                                     (concat "[" (mapconcat (lambda (o) (concat "'" (car o) "'"))
                                                           correct-opts ", ") "]")
                                   (concat "'" (car (car correct-opts)) "'")))
                     (esc-correct (replace-regexp-in-string "'" "\\\\'" correct-exp))
                     (esc-incorrect (replace-regexp-in-string "'" "\\\\'" incorrect-exp)))

                (concat
                 "<div class=\"activation-question\" id=\"activation-q-" id "\">\n"
                 "  <div class=\"question-header\"><h4>🎯 Activation Question</h4>\n"
                 "    <p class=\"question-subtitle\">Test your understanding before proceeding</p></div>\n"
                 "  <div class=\"question-content\"><p class=\"question-text\">" question "</p>\n"
                 "    <div class=\"answer-options\">\n"
                 (mapconcat
                  (lambda (opt)
                    (concat "      <label class=\"option-label\">\n"
                            "        <input type=\"" input-type "\" name=\"" input-name "\" value=\"" (nth 0 opt) "\">\n"
                            "        <span class=\"option-text\">" (upcase (nth 0 opt)) ". " (nth 1 opt) "</span>\n"
                            "      </label>\n"))
                  options-ordered "")
                 "    </div>\n"
                 "    <button class=\"check-answer-btn\" onclick=\"checkAnswer('" id "')\">Check Answer</button>\n"
                 "  </div>\n"
                 "  <div class=\"question-feedback\" id=\"feedback-" id "\" style=\"display: none;\">\n"
                 "    <div class=\"feedback-icon-wrapper\">\n"
                 "      <span class=\"feedback-icon\" id=\"icon-" id "\"></span>\n"
                 "      <span class=\"feedback-title\" id=\"title-" id "\"></span>\n"
                 "    </div>\n"
                 "    <p class=\"feedback-explanation\" id=\"explanation-" id "\"></p>\n"
                 "    <div class=\"feedback-buttons\">\n"
                 "      <button class=\"retry-btn\" id=\"retry-" id "\" onclick=\"retryQuestion('" id "')\" style=\"display: none;\">Try Again</button>\n"
                 "      <button class=\"continue-btn\" id=\"continue-" id "\" onclick=\"closeActivationQuestion('" id "')\" style=\"display: none;\">Continue</button>\n"
                 "    </div>\n"
                 "  </div>\n"
                 "</div>\n\n"
                 "<script>\n"
                 "if (typeof activationQuestions === 'undefined') { var activationQuestions = {}; }\n"
                 "activationQuestions['" id "'] = { type: '" type "', correct: " correct-val ",\n"
                 "  correctExplanation: '" esc-correct "', incorrectExplanation: '" esc-incorrect "' };\n"
                 "</script>\n\n"
                 "<div class=\"locked-content\" id=\"locked-after-" id "\" data-requires=\"" id "\">\n")))

          ;; No ID or raw content, use default
          (org-html-special-block special-block contents info)))

    ;; Not activationquestion, use default
    (org-html-special-block special-block contents info)))

(defun activation-close-locked-divs (text backend info)
  "Close locked-content divs at chapter boundaries."
  (when (org-export-derived-backend-p backend 'html)
    (with-temp-buffer
      (insert text)
      (goto-char (point-min))
      (let ((open-pos nil)
            (search-start (point-min)))
        ;; Find all locked-content opens and chapter starts, process sequentially
        (while (progn (goto-char search-start)
                      (re-search-forward "<div class=\"locked-content\"\\|<div id=\"outline-container-[^\"]+\" class=\"outline-[23]\"" nil t))
          (let* ((matched (match-string 0))
                 (match-start (match-beginning 0))
                 (match-end (match-end 0))
                 (is-locked (string-prefix-p "<div class=\"locked" matched)))
            (if is-locked
                ;; Found locked-content open
                (progn
                  (when open-pos
                    ;; Close previous one before this new one
                    (goto-char match-start)
                    (insert "</div>\n\n")
                    (setq match-end (+ match-end 9))) ; adjust for insertion
                  (setq open-pos t)
                  (setq search-start match-end))
              ;; Found chapter/part start
              (progn
                (when open-pos
                  ;; Close the open locked-content before chapter
                  (goto-char match-start)
                  (insert "</div>\n\n")
                  (setq match-end (+ match-end 9))
                  (setq open-pos nil))
                (setq search-start match-end)))))
        ;; Close any remaining open at end
        (when open-pos
          (goto-char (point-max))
          (insert "\n</div>")))
      (buffer-string))))

;; Define derived backend with custom special-block transcoder
(org-export-define-derived-backend 'activation-html 'html
  :translate-alist '((special-block . activation-transcode-special-block)))

(add-to-list 'org-export-filter-final-output-functions 'activation-close-locked-divs)

(provide 'activation-questions-filter)
;;; activation-questions-filter.el ends here
