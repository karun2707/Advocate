# Advocate — Brand system

SVG masters in `svg/` are the single source of truth. PNGs in `png/` and
`frontend/public/` are generated — never edit them by hand. Rebuild:

```bash
python assets/brand/export_assets.py
```

## Palette

| Token | Hex | Use |
|---|---|---|
| Ink navy | `#0E2233` | Primary text, mark tile, dark backgrounds |
| Teal | `#0E7C7B` | Secondary text, accents, links |
| Teal bright | `#2BB3A3` | The approval check, highlights on dark |
| Paper | `#F6F4EE` | Light backgrounds |
| White | `#FFFFFF` | Mark tile on dark, cards |

## Type

Segoe UI (fallback: Inter, Helvetica, Arial). Wordmark: semibold, tight
tracking. Tagline: uppercase, letterspaced, teal. Sans-serif throughout —
no serif display faces anywhere (film, Devpost, UI).

## The mark

Concept **A (final)**: the letter "A" of Advocate on a navy rounded tile;
its crossbar is an approval check that escapes the letterform — *drafted by
the agent, sent only by you*. Concepts B (envelope inbox) and C (shield)
are archived alternatives in `svg/concept-*.svg`; do not ship them.

Variants: `mark-final` (navy tile), `mark-final-on-dark` (white tile for
dark grounds), `mark-mono-ink`, `mark-mono-white` (no tile, single color).

## Clear space & minimums

Keep clear space ≥ 25% of the mark's width on all sides. Minimum print
size 18 mm, minimum screen size 24 px (below that use the tile/favicon).

## Misuse

Don't rotate, recolor the check, add gradients/shadows, place the navy-tile
mark on navy, or set the wordmark in another typeface. Don't use the emoji
🩺 as a logo anywhere.

## Files

- `svg/mark-final.svg`, `svg/mark-final-on-dark.svg`, `svg/lockup-horizontal.svg`, `svg/lockup-horizontal-dark.svg` — production masters
- `png/` — mark/lockup exports (1024, 512, 880), `og-1200x630.png`,
  `og-dark-1200x630.png`, `devpost-banner-1920x1080.png`, `concepts-sheet.png`
- `frontend/public/` — favicon set (16/32/48/180/192/512, `.ico`),
  `apple-touch-icon.png`, `og-image.png`
