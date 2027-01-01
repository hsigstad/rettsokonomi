# Adapting this course for your own teaching

This repository is a complete, self-building **course-site kit**: an org-mode
textbook, reveal.js lecture decks, problem sets with solutions, practice exams,
and a static student site (installable as a PWA) that is assembled and deployed to
GitHub Pages by CI. It is released under **CC BY 4.0** — you are free to adapt
and reuse it for your own course, with attribution.

> Third-party figures in the slides (photographs, logos, excerpts) are **not**
> covered by CC BY 4.0 and remain the property of their owners — see `LICENSE`.

## Quick start

1. **Use this template / fork** this repo into your own account.
2. In **Settings → Pages**, set *Source* to **GitHub Actions**.
3. Edit `docs/course.json` — the single source of truth for course title, code,
   term dates, lecture time/room, exam facts, and the schedule shown on the site.
4. Push to `main` (or run the *Publish course site* workflow manually). Your site
   builds and deploys to `https://<you>.github.io/<repo>/`.

## What lives where

| Path | What it is |
|------|------------|
| `book/` | The textbook, in org-mode. `book/book.org` is the master; `book/foundations/` holds the core models, `book/chapters/` the applications. |
| `slides/reveal/` | reveal.js lecture + problem-set decks. The shared toolkit (poll/theme/widgets) is fetched at build time by `slides/fetch-kit.sh` from [`teach-kit`](https://github.com/hsigstad/teach-kit), a separate public repo. The fetched files are git-ignored — edit them in `teach-kit`, not here. |
| `assignments/` | Exercises (øvinger) with model solutions. |
| `exams/ovelseseksamen/` | Practice exams (øvelseseksamener) with solutions. |
| `docs/course.json` | **Edit this first.** Drives the site header and schedule. |
| `build/` | The site/PWA builder (`build_site.py`), the textbook exporter (`export_to_html.sh`), the exam-PDF exporter (`export_exam_pdf.sh`), PWA assets (`build/pwa/`), and the book linter. |
| `.github/workflows/pages.yml` | CI: build book + assemble site + deploy to Pages. |
| `docs/authoring_spec.md`, `docs/chapter_writing_instructions.md` | Authoring conventions — org-mode syntax, the box types, notation, and cross-referencing rules the book relies on. Read these before editing chapters. |

## Building locally

```bash
# Textbook → HTML (needs Emacs with org-contrib, and pandoc)
./build/export_to_html.sh --gate

# Full student site into ./_site (also injects the PWA)
python build/build_site.py --assemble _site
```

## Rebranding checklist

- `docs/course.json` — title, code, dates, schedule, exam info.
- `build/pwa/` — replace the cover image and icons with your own.
- `book/` — adapt chapters; keep the Foundations Toolkit (`book/foundations/`)
  consistent with the applications, per `docs/authoring_spec.md`.
- `slides/reveal/` — adapt the decks, or fork [`teach-kit`](https://github.com/hsigstad/teach-kit)
  and point `slides/fetch-kit.sh` at your fork (set `TEACH_KIT_REPO`).

## Attribution

If you reuse this material, please credit the original author per CC BY 4.0,
e.g. *"Adapted from Rettsøkonomi by Henrik Sigstad (CC BY 4.0)."*
