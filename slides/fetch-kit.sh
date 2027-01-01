#!/usr/bin/env bash
# Fetch the shared slide toolkit from the public teach-kit repo into slides/reveal/.
#
# These files are the single source of truth in github.com/hsigstad/teach-kit and
# are git-IGNORED here (via the repo-ROOT .gitignore — NOT a .gitignore inside
# slides/reveal/, which build assembly would copy into _site/decks/ and the
# gh-pages publish step would then skip the very files it lists). Run this after
# cloning, and whenever you want a newer toolkit. CI runs it before the build.
#
# 2026-09-07: re-fetch to pull the teach-kit poll.js singleton-client fix after a
# live-lecture poll outage (a deck opened one Supabase websocket per poll mount,
# exhausting the free-tier Realtime cap so students could not join). This dated
# comment also serves to trigger the course rebuild that pulls that fix.
#
# 2026-10-19: re-fetch to pull the teach-kit poll.js fix where multi-answer
# (free-text / argument-board) submissions overwrote a student's earlier answer
# after the view re-mounted (phone lock, reload) — ids are now unique per submit.
#
#   slides/fetch-kit.sh                      # latest main (default — improvements auto-apply)
#   TEACH_KIT_REF=v1 slides/fetch-kit.sh     # pin a tag/commit (reproduce an old build)
#   TEACH_KIT_REPO=/path/to/teach-kit TEACH_KIT_REF=main slides/fetch-kit.sh   # local checkout
#
# Solo-maintainer model: CI tracks teach-kit@main, so a push to teach-kit reaches
# every course on its next build with no per-course bump. Do NOT hand-edit the
# fetched files under slides/reveal/ — edit teach-kit and push instead.
set -euo pipefail
cd "$(dirname "$0")"

KIT_REPO="${TEACH_KIT_REPO:-https://github.com/hsigstad/teach-kit.git}"
KIT_REF="${TEACH_KIT_REF:-main}"

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
# teach-kit is public → clone anonymously. Disable any credential helper and
# terminal prompt so a machine configured for authenticated GitHub HTTPS (e.g.
# after `gh auth login`) doesn't try to prompt for a username on a public repo.
GIT_TERMINAL_PROMPT=0 git -c credential.helper= \
  clone --depth 1 --branch "$KIT_REF" "$KIT_REPO" "$TMP" >/dev/null 2>&1

mkdir -p reveal/lib
# Rettsøkonomi uses the poll toolkit but no interactive plot widget → no widget.js.
cp "$TMP"/poll.js "$TMP"/transcript.js "$TMP"/vote.html "$TMP"/theme.css "$TMP"/config.js reveal/
cp -r "$TMP"/lib/. reveal/lib/
echo "fetched teach-kit@$KIT_REF -> reveal/"
