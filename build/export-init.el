;;; export-init.el --- Custom Emacs initialization for org-mode export
;;
;; This file is loaded by export_to_html.sh and export_to_pdf.sh before
;; exporting org-mode files. It sets up the necessary packages and
;; configurations for proper export.
;;
;; INSTALLATION OF OPTIONAL FEATURES:
;;
;; To enable :ignore: tag support (allows headlines to be excluded from export
;; while keeping their content), install org-contrib:
;;
;; Method 1: Using package.el (if you have MELPA configured)
;;   M-x package-install RET org-contrib RET
;;
;; Method 2: Manual installation
;;   Download ox-extra.el from:
;;   https://git.sr.ht/~bzg/org-contrib/tree/master/item/lisp/ox-extra.el
;;   Place it somewhere in your load-path (e.g., ~/.emacs.d/lisp/)
;;   Add to your ~/.emacs or ~/.emacs.d/init.el:
;;     (add-to-list 'load-path "~/.emacs.d/lisp/")
;;
;; After installation, :ignore: tags will work automatically in exports.

;; Load org-mode
(require 'org)

;; Add org-contrib to load-path if installed via apt (emacs --batch skips site-lisp elpa)
(let ((org-contrib-dir "/usr/share/emacs/site-lisp/elpa-src/org-contrib-0.3"))
  (when (file-directory-p org-contrib-dir)
    (add-to-list 'load-path org-contrib-dir)))

;; Load ox-extra (required for :ignore: tag support)
;; This must be installed via org-contrib package
(unless (require 'ox-extra nil 'noerror)
  (message "")
  (message "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
  (message "⚠  REQUIRED: ox-extra not found")
  (message "")
  (message "To enable :ignore: tag support, install org-contrib:")
  (message "")
  (message "  Ubuntu/Debian:")
  (message "    sudo apt-get install elpa-org-contrib")
  (message "")
  (message "  Other systems:")
  (message "    M-x package-install RET org-contrib RET")
  (message "")
  (message "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
  (message ""))

;; Activate ignore-headlines if ox-extra is available
(when (featurep 'ox-extra)
  (ox-extras-activate '(ignore-headlines))
  (message "✓ ox-extra loaded: :ignore: tag support enabled"))

;; Disable confirmation for babel evaluation during export
(setq org-confirm-babel-evaluate nil)

;; Set org-export to use buffer-file-name for relative paths
(setq org-export-with-broken-links 'mark)

;; Ensure sub/superscripts only work with braces (not bare _ or ^)
;; This prevents unintended subscripting in file names, code, etc.
(setq org-export-with-sub-superscripts '{})

;; Provide feature
(provide 'export-init)

;;; export-init.el ends here
