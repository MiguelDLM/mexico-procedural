# Notes for AI agents

Read these before changing anything:

- **Phase:** see [docs/ROADMAP.md](docs/ROADMAP.md). Do not build features from later phases unless asked.
- **Asset format:** [docs/specs/asset-spec.md](docs/specs/asset-spec.md); machine-readable contract:
  [schemas/asset.schema.json](schemas/asset.schema.json). Keep both in sync. A schema change needs an RFC.
- **Recipes:** [docs/specs/recipe-api.md](docs/specs/recipe-api.md). Recipes import only `math` and `mxp.recipe`.
  No `bpy`, no I/O, no `random`/`time`; use the provided `rng`. Same parameters + seed → same geometry.
- **Naming/units/axes:** [docs/specs/naming-and-units.md](docs/specs/naming-and-units.md) (metres, Z up, front faces −Y).
- **Game-readiness:** separate objects for anything that moves, detaches or collides on its own
  ([docs/specs/game-readiness.md](docs/specs/game-readiness.md)).
- **IP:** never add real brand names, logos or liveries, or copyrighted references
  ([docs/policies/intellectual-property.md](docs/policies/intellectual-property.md)). Every measurement needs a
  source in `[[references]]` ([provenance](docs/policies/provenance.md)). Do not invent measurements and present
  them as sourced; mark estimates with `kind = "estimate"`.
- **Code layout:** `core/` pure Python + NumPy (no `bpy`), `blender/` add-on layer, `assets/` recipes,
  `tools/` checks, `tests/` pytest (no Blender). `fonts/` UFO sources (planned).
- **Before handing work over:** `python -m tools.check` must print only PASS/SKIP. After an intended geometry
  change, bump the asset `version` (SemVer rules in GOVERNANCE.md) and run `python -m tools.check --update-golden`.
- **Look at what you built:** `blender -b --factory-startup --python-exit-code 1 -P tools/blender_preview.py --
  --out /tmp/prev [--gltf] [--colliders] asset_id[:preset] ...` renders PNGs (and .glb) for review.
- **Commits:** `area: summary` + `Signed-off-by` from the human author; add `Assisted-by:` for AI help.
  One PR per issue; keep `.github/` changes in their own PR. Never commit `.blend`, `.claude/` or `.cursor/`.
- **Docs language:** English for code and docs; asset IDs and part names in Mexican Spanish (ASCII snake_case).
