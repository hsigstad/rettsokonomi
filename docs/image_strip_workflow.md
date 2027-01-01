# Public image strip (copyrighted third-party images)

The public repo ships **captioned placeholders** in place of genuinely third-party
(copyrighted) images — news screenshots, press-agency photos, logos, filings,
infographics, book covers. The ledger `slides/reveal/assets/third-party-images.json`
is the strip list: every entry whose `source` is NOT a free licence (Wikimedia
Commons / CC / public domain / GODL) is stripped. Freely-licensed images, AI images
(`slides/reveal/assets/ai-images.json`) and own graphics stay as real pixels.

The real pixels live in the paired **private** repo, `ELE3786-private/slides-assets/`.

## Build for teaching (restore real images)
    python build/img_strip.py . restore
Copies the pixels back from the private repo and swaps each placeholder for the exact
original `<img>` (lossless). Do this only in a teaching/throwaway checkout — never
commit a restored (pixels-present) tree to the public repo.

## Re-strip before publishing public
    python build/img_strip.py . strip --lang no
Swaps each non-free `<img>` for a placeholder; move any newly-added pixel into
`ELE3786-private/slides-assets/`.
