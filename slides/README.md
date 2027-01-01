# Rettsøkonomi slides

reveal.js decks with live polls, using the shared toolkit.

- **Shared toolkit** (phone page, theme, libs, Supabase config): source of truth
  is the public **teach-kit** repo (github.com/hsigstad/teach-kit). Run
  `./fetch-kit.sh` to pull it into `reveal/`; the fetched files are **git-ignored**
  (via the repo ROOT `.gitignore`) and CI re-fetches them at build time, so there
  is no committed copy to drift. Never hand-edit the fetched files — edit teach-kit
  and move its release tag.
- **Course-owned** (tracked here): `reveal/polls.js` (poll definitions), the
  decks `reveal/*.html`, and any `reveal/assets/`.
- New deck: start from teach-kit's `_deck-template.html`.

Pedagogy / interaction pattern: `../../../teach/cross-cutting/interaction-ideas.md`.
