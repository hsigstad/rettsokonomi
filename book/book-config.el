;;; book-config.el --- Rettsøkonomi per-book config for the shared book toolkit

;; Map from exam-question ID prefix to chapter number, used by
;; exam-questions-filter.el to render "Oppgave 11.2" etc.
(setq exam-chapter-number-map
      '(("^straffbart"                   . "11")
        ("^avskrekking"                  . "12")
        ("^handheving"                   . "13")
        ("^hvorfor-kontrakter"           . "14")
        ("^effektive-kontrakter"         . "15")
        ("^forretninger-uten-kontrakter" . "16")
        ("^forlik"                       . "17")
        ("^sivilprosess"                 . "18")
        ("^advokatmarkedet"              . "19")))

;; Norwegian labels for the shared exam-question filter.
(setq exam-question-label   "Oppgave")
(setq exam-goodanswer-label "Hva et godt svar bør inneholde")
(setq exam-solution-label   "Eksempelløsning")

;; Date-gating of exam-question solutions.
;; The MECHANISM: a solution (good-answer + example-solution) is omitted from the
;; exported HTML until its #+PROPERTY: release YYYY-MM-DD has passed. We do NOT
;; enable it here, so the default (instructor/local + cockpit) build shows every
;; solution. The STUDENT build turns it on: `export_to_html.sh --gate` sets
;; exam-solution-gate = t and gates relative to today (or --as-of DATE).
(setq exam-solution-pending-label "Løsningsforslag publiseres etter at oppgaven er gjennomgått i forelesning")
