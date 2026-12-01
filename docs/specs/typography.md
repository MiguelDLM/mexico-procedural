# Typography specification

Lettering is everywhere in Mexican streets: road signs, hand-painted shop signs (*rotulación*), price boards,
market stall labels, house numbers, licence plates. Games need it to be **legible at distance, crisp at any
resolution and legally clean**. Fonts are first-class, carefully drawn project outputs, not an afterthought.

## Rules

1. **No tracing or copying of proprietary fonts.** Signs and shop fronts may only be *studied* for proportions and
   style; outlines are drawn from scratch.
2. **Licence: SIL OFL 1.1.** Every family has an `OFL.txt` and a `FONTLOG.txt` (design history, sources, authors).
3. **Derivatives of open fonts** are allowed only if their licence permits it. Check the **Reserved Font Names**
   in OFL fonts: a derivative of an OFL font with a reserved name must be renamed.
4. **Official signage letterforms**: Mexican road signs (NOM-034-SCT2) use letterforms from the same family as the
   U.S. FHWA "Highway Gothic" alphabets. The *standard* (alphabet drawings, spacing tables) is a public regulation;
   we rebuild the letterforms from the standard's drawings and/or derive from openly licensed revivals (e.g.
   *Overpass*, OFL), never from commercial digitisations. Record exactly which in the FONTLOG.
5. **No real brand wordmarks.** A font may evoke "the style of tiendita signs", but it may not reproduce a brand
   logotype.

## Source format and build

```
fonts/<FamilyName>/
├── sources/
│   ├── <FamilyName>.designspace     # masters and axes (weight, width, "worn" for painted styles)
│   └── <FamilyName>-<Master>.ufo/   # UFO 3 sources (plain XML — reviewable in diffs)
├── OFL.txt
├── FONTLOG.txt
├── DESCRIPTION.es.md / DESCRIPTION.en.md
├── specimen/                        # generated, not committed
└── build.toml                       # targets, feature flags
```

- Build with **fontmake** → TTF (variable + statics) and OTF. Built binaries go to releases, **not** to git.
- QA with **fontbakery** (Universal + OpenType profiles; Google Fonts profile as a stretch goal).
- Editors: any UFO-capable editor (FontForge, Fontra, TruFont, Glyphs via `glyphsLib` round-trip).

## Character set

Minimum for every family (**MX Core**):

- Basic Latin, digits, punctuation, `$`, `¢`, `%`, `#`, `°`, `@`, `&`, `/`, `-`, `–`, `—`.
- Spanish: `Á É Í Ó Ú Ü Ñ á é í ó ú ü ñ ¿ ¡ « »`.
- `×` for dimensions, `½ ¼ ¾` (price boards: "½ kg"), `º ª` (1º, 2ª).
- Recommended: the vowels and letters with diacritics used to write indigenous languages of Mexico
  (e.g. `ä ë ï ö ü`, `ɨ`, `ʉ`, `'`/`ꞌ` saltillo, `ẽ`, `ã`, underlines/macrons per language orthographies) — tracked as
  **MX Extended**, coordinated with speakers through cultural review.

Signage families also need: arrows (→ ← ↑ ↓ ↗ …), km/h, `km`, `m`, `t` and the numerals used on kilometre posts.

## Quality requirements

- Kerning for all MX Core pairs; spacing tested on the 20 most frequent Spanish bigrams and on real sign texts.
- Hinting: autohint (ttfautohint) for TTF.
- Legibility tests: render sign templates at 32, 64 and 128 px tall; compare against the standard's minimum
  legibility distances for signage families.
- Painted styles provide a **"worn"** axis or alternates (brush irregularity, chipped paint) driven by OpenType
  features (`salt`, `calt` for randomised alternates), so procedural signs do not repeat letters identically.

## Use inside the pipeline

| Consumer | How |
| :--- | :--- |
| Blender (render) | `prim.text()` loads the built TTF and converts outlines to curves/meshes (bevel, extrude for 3D letters). |
| Signs in games | Text baked into the sign texture at the sign's texel density, plus an **MSDF** atlas (via `msdf-atlas-gen`, MIT) for engines that render dynamic text. |
| 3D letters (channel letters, painted relief) | Mesh text with budget-aware curve resolution. |

## Planned families (initial)

| Working name | Purpose |
| :--- | :--- |
| *Vial MX* | Road signs (NOM-034 alphabets), kilometre posts |
| *Rótulo Mercado* | Hand-painted market and tiendita signs, several weights + worn axis |
| *Pizarra* | Chalk/marker price boards |
| *Placa* | House numbers and plate-style numerals (generic, no real plate numbers) |
