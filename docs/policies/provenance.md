# References and provenance

Accuracy is a core value: an asset says where its numbers come from. This also protects the project legally
(facts and measurements are not copyrightable; copied drawings are).

## Every asset needs references

`asset.toml` has a `[[references]]` list (≥ 1) whose entries say **what kind** of source, **what was taken** from
it (`used_for`), and under which licence any committed file is shared.

| `kind` | Example | May the file be committed? |
| :--- | :--- | :--- |
| `standard` | NOM-034-SCT2-2011, *Manual de Señalización Vial y Dispositivos de Seguridad* (SCT) | No need — cite edition, table/figure numbers. |
| `plan` | Developer's published plan of a housing prototype | **No.** Cite it, extract measurements only. |
| `measurement` | Tape-measured chair at a party rental, 2026-11-20 | Yes: the contributor's notes/sketches (CC-BY-4.0). |
| `photo` | Own photo of a taco stand in Guadalajara | Yes, if own work or CC0/CC-BY, EXIF stripped, people/plates blurred. |
| `literature` | Academic study on Infonavit housing typologies | No — cite (DOI when available). |
| `catalogue` | Manufacturer's spec sheet with dimensions | No — cite; facts only. |
| `estimate` | "Handle thickness estimated from photos" | — Mark honestly; reviewers may ask for better data. |

Rules:

1. **Never present an estimate as a measurement.** It is fine to start with estimates; it is not fine to hide them.
2. **No AI-generated images as references** for real-world measurements.
3. **No screenshots of Google Street View/Maps or similar services** (terms of service). Cite the location in text
   instead if useful.
4. Committed reference files go in the asset's `references/` folder, ≤ 2 MB each, JPEG/PNG/WebP only, and are
   listed in `[[references]]` with `file` and `license`.
5. Measurement notes should state the **sample** (how many objects measured, where, when) so variants can be
   parameterised (e.g. "4 chairs measured: seat height 43–45 cm").

## PROVENANCE.md (optional narrative)

For complex assets (buildings, signage systems), add a `PROVENANCE.md` explaining assumptions, how variants map to
parameters, and open questions. Template:

```markdown
# Provenance — <asset_id>

## Sources
(numbered, matching [[references]] order)

## Measurements
| Dimension | Value | Source # | Notes |

## Assumptions and estimates

## Regional variants
(which parameters / presets represent which regions, and who confirmed them)

## Open questions
```

## Evaluated sources

Sources proposed for parameterising generators, with how the project may use them. ✅ = primary source, cite and
use freely; ⚠️ = measurements/facts only, never copy, trace or commit; ❌ = do not use.

| Source | Verdict | Use / caveats |
| :--- | :---: | :--- |
| *Manual de Señalización y Dispositivos para el Control del Tránsito* (NOM-034-SCT2/SEDATU-2022, DOF) | ✅ | Sign boards, posts, guardrails, road studs, speed bumps, markings, alphabets, colours, mounting heights. Official regulation (LFDA art. 14). Cite edition + table/figure. |
| SEDATU / SEDUVI CDMX public-space and urban design manuals | ✅ | Sidewalks, kerbs, ramps, bollards, benches, bus shelters, utility covers, semi-fixed stalls. Cite; do not commit the PDFs. |
| *Normas Técnicas Complementarias para el Proyecto Arquitectónico* (CDMX) | ✅ | Minimum heights, door widths, parking bays, ramps, stairs, canopies. CDMX-specific: other states' building codes are regional presets. |
| Infonavit / CONAVI / FOVISSSTE self-build manuals and housing prototypes | ✅ | Lot sizes, 1–2 storey layouts, structural bays, progressive growth stages → housing grammar. Measurements only. |
| ArchDaily (social housing projects) | ⚠️ | Copyrighted drawings: extract dimensions and regional typology traits; never trace plans or elevations. |
| Housing developers' brochures (series housing) | ⚠️ | Statistics of the most repeated typologies (≈38–65 m²). Copyrighted marketing and trademarks: never name or replicate a developer's model. |
| Gas-station brand image manuals (e.g. copies hosted on Scribd) | ❌ | Unlicensed copies of brand manuals and trade dress. Use functional sources instead: ASEA regulations for service stations (e.g. NOM-005-ASEA-2016, to verify) and public environmental impact statements (MIA) for clearances, island spacing and canopy heights. |
| Environmental impact statements (MIA, ASEA / state / municipal) for stations and convenience stores | ⚠️ | Public documents with plans; take dimensions only, keep the result brand-free with `brand_slots`. |
| BiblioCAD / BloquesAutoCAD (.dwg blocks) | ⚠️ | Uploaders' licences are unclear and blocks are often copied; at most cross-check a dimension. Never import into the repository or derive meshes. Low priority. |
| Manufacturers' data sheets (water tanks, cargo tricycles, plastic and folding furniture, aluminium cookware) | ✅ | Dimensions are facts (`kind = "catalogue"`). Model the generic object; do not copy distinctive registered designs, and do not use brand names in IDs, names or tags. |
| Mapillary / KartaView street imagery | ⚠️ | CC-BY-SA: visual reference only (wear, wall textures, ironwork, overhead cables, vernacular lettering). Cite image keys; never commit or trace (share-alike is incompatible with our CC-BY outputs). |
| INEGI open data (geostatistical framework, housing statistics) | ✅ | Block and street dimensions, regional distribution of building materials, street nomenclature. |
| Wikimedia Commons "Road signs in Mexico" | ⚠️ | Check each file's licence; SVG is not allowed in the repository. Use to cross-check, and rebuild signs from the NOM itself. |
| Photogrammetry | — | Out of scope for now (cost/effort). May be revisited by RFC for texture references. |
| Contributors' own field measurements | ✅ | The most valuable source of all (`kind = "measurement"`). |
