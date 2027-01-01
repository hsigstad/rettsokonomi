# Rettsøkonomi (Law & Economics)

Open course materials for a bachelor elective in law and economics (*rettsøkonomi*,
taught in Norwegian). This repository
holds the full course as editable source — a textbook, lecture decks, and problem
sets — released under **[CC BY 4.0](LICENSE)** so other instructors can read,
reuse, and adapt it for their own teaching.

**Live book & slides:** https://hsigstad.github.io/rettsokonomi/
(built automatically from this repo by GitHub Actions.)

## Who this is for

Lecturers and teaching staff who want to **adopt or adapt** a law-and-economics
course. Everything here is the real working source, not a cleaned-up export, so a
fork gives you exactly what the instructor uses. See **[ADAPTING.md](ADAPTING.md)**
for how to fork, build, and rebrand it as your own course.

> This is a public mirror of the teaching materials. Exams (upcoming and past)
> and any student data are kept in a separate private repository.

## What's inside

- **`book/`** — the textbook in org-mode: a small *foundations toolkit* (welfare
  economics, markets, game theory, asymmetric information, reputation, bargaining)
  plus application chapters. Builds to HTML/PDF.
- **`slides/reveal/`** — reveal.js lecture decks and per-problem solution decks,
  using a shared, self-contained presentation toolkit.
- **`assignments/`** — problem sets (øvinger) with model solutions.
- **`exams/`** — practice exams (øvelseseksamener) with solutions.
- A buildable **student site + PWA** (`build/`, `docs/course.json`) that deploys
  to GitHub Pages, and **Claude Code authoring skills** (`.claude/skills/`) for
  drafting questions, solutions, and quality-checking chapters.

## Course overview

An introduction to the economic analysis of law: how businesses adapt to legal
rules, how the legal system shapes markets, and why legal rules take the form
they do. Topics:

1. **Introduction** — welfare economics, market theory, game theory
2. **Criminal Law** — economics of crime, drug policy, optimal punishment, anti-money-laundering
3. **Contract Law** — M&A transactions, shipping contracts, international business
4. **Litigation** — civil procedure, the market for legal services, settlement theory
5. **Review** — course summary

## Repository structure

```
rettsokonomi/
├── book/               # Textbook (org-mode): foundations + chapters
├── slides/             # reveal.js lecture + solution decks (slides/reveal/)
├── assignments/        # Problem sets (øvinger) with solutions
├── exams/              # Practice exams (øvelseseksamener) with solutions
├── docs/               # Authoring spec + course.json (single source of truth for dates)
├── ai/                 # QC rubrics, NotebookLM build, prompts
├── build/              # Site + book build scripts and PWA assets
└── .claude/skills/     # Authoring skills: qc, question, solution, slides
```

## Building

```bash
./build/export_to_html.sh --gate     # rebuild the textbook HTML
python build/build_site.py --assemble _site   # assemble the full student site + PWA
```
Full build, adaptation, and rebranding instructions: **[ADAPTING.md](ADAPTING.md)**.

## License & attribution

Licensed under **[CC BY 4.0](LICENSE)** — reuse and adapt freely with attribution.
Suggested credit: *"Adapted from Rettsøkonomi by Henrik Sigstad (CC BY 4.0)."*
Some third-party figures (photos, logos, excerpts) are **not** covered by this
license and remain their owners' — see [NOTICE](NOTICE).

## Contact

Henrik Sigstad.
