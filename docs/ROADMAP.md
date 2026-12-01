# Roadmap

Single developer until Phase 5. Each phase ends with a short review of the docs/specs that it exercised; specs
are updated by RFC when reality disagrees with them.

## Phase 0 — Foundations ✅ (this commit)
Governance, licensing, policies, asset spec + JSON Schema, recipe API spec, game-readiness and typography specs,
threat model, CI plan, RFC process.

## Phase 1 — Core library (`mxp`) and local tooling — 🟡 mostly done (v0.1)
Done: geometry kernel, primitives (`box`, `extrude`, `cylinder`, `tube`, `lathe`, `loft`, `sweep`, `rod`), ops,
`Assembly`, `Params`, `Rng`; recipe loader with policy linter, restricted builtins and runtime budgets; add-on
(Add menu, sidebar panel generated from `PARAMS`, presets, live regeneration, sockets, colliders, physics
extras, X-hinge constraints); `tools.check` (FILES, SCHEMA, POLICY, BUILD, GOLDEN, REUSE, LINT, UNIT);
`tools/blender_preview.py` (renders + glTF export). Pending: pre-commit hook, `sheet`/panel/text primitives, a pure-Python fusion path (surface nets) for exports without Blender.

- `core/`: geometry kernel (mesh arrays, transforms), primitives (`box`, `tube`, `lathe`, `sweep`, `extrude`,
  `rod`, `sheet`), ops (`mirror`, `array`, `bevel`, `solidify`, `dent`), `Assembly`, `Params`, `Rng`.
- Recipe loader with AST **policy linter** and runtime budgets.
- `blender/`: add-on skeleton (`blender_manifest.toml`, Blender ≥ 4.2), operator "Add México Procedural asset",
  parameter panel generated from `PARAMS`, materialisation into objects/collections, sockets as empties.
- `tools/check` with CHK-REUSE, FILES, SCHEMA, POLICY, LINT, UNIT, BUILD, PARTS; pre-commit hook.
- Shared catalogues: materials (procedural), physics materials.

## Phase 2 — Vertical slice of assets — 🟡 5 of 7 assets
Done (v0.1.0, `draft`): `olla_tamales`, `mesa_plastica`, `silla_plastica`, `silla_plegable_metal`,
`banco_metalico`. Next: `puesto_tacos` (needs `[[uses]]` composition in the core), `triciclo_vendedor`;
then LODs, engine export profiles (UCX_/-colonly names), `ATTRIBUTION.txt`, pure-Python glTF writer, and
replacing `estimate` references with measured samples or data sheets.

Chosen to exercise every rule of the spec:

| Asset | Exercises |
| :--- | :--- |
| `silla_plastica` (monobloc) | sheet/shell modelling, convex decomposition, stacking socket |
| `mesa_plastica` | simple parametrics, presets (square/round) |
| `silla_plegable_metal` | rods, **hinge joints**, folded/unfolded parameter |
| `olla_tamales` | lathe, **detachable lid**, sockets |
| `banco_metalico` | small prop budget |
| `puesto_tacos` | **composition** (`uses`), variable `n_bancos`, canopy cloth part, brand-free sign slot |
| `triciclo_vendedor` | wheels (pivots/axes), pedal hinge, cargo box, the iconic yellow default palette |

Plus: glTF export with colliders, LODs and `ATTRIBUTION.txt`; CHK-GOLDEN, GEOM, IMG, EXPORT locally;
first `checks.yml` in Actions (Python-only, path-filtered).

## Phase 3 — Typography and signage
- Fonts *Vial MX* and *Rótulo Mercado* (UFO sources, fontmake, fontbakery).
- `prim.text()`, MSDF atlas generation.
- Signage system from NOM-034: sign blanks, posts, kilometre posts; first hand-painted sign generator for stands.

## Phase 4 — Architecture
- Housing **grammar**: lot, modules, levels, façade elements (zaguán, herrería, tinaco, tanque de gas, exposed rebar
  "for the next floor"), owner-built extensions — to generate the many Infonavit variants.
- `gasolinera` and `tienda_conveniencia` typologies with brand slots.
- Asset Browser integration, first tagged release with `release.yml` (checksums, SBOM, attestations).

## Phase 5 — Public opening
Checklist — all must be done before accepting outside PRs:

- [ ] Legal review of the IP policy and licensing (Mexican IP lawyer or a pro-bono clinic).
- [ ] Dedicated project contact for the Code of Conduct and takedowns (not a personal address).
- [ ] Spanish translations of CONTRIBUTING, Code of Conduct summary, IP policy and asset spec.
- [ ] GitHub: private vulnerability reporting, Discussions, labels, issue forms, rulesets on `main` (required checks,
      required reviews, no force-push), protected release tags, 2FA required, DCO app, Dependabot, Scorecard.
- [ ] CI Phases 2–4 enabled; `CODEOWNERS` updated with module owners.
- [ ] At least 2 regional cultural reviewers recruited.
- [ ] `good first asset` issues prepared (10+), with references already gathered.
- [ ] Contributor guide video or walkthrough: from proposal to merged asset.

## Later
Vehicles (generic), decoration/festivities, USD export, Godot/Unity/Unreal import guides, ATS/ETS2 conversion guide,
optional integration with *Procedural Plant Generator* (nopales, agaves, jacarandas for street scenes), a
"street generator" that scatters assets along a road, extensions.blender.org submission.

## Asset backlog (ideas)
Comal, anafre, carrito de elotes/esquites, carrito de hot dogs, hielera, cubeta, huacal (crate), garrafón, tinaco,
tanque de gas estacionario y cilindro, lavadero, tendedero, zaguán, herrería de ventanas, bardas con varilla,
tope, boya, poste de luz CFE-style (generic), parada de camión, bote de basura municipal, puesto de periódicos,
puesto de tianguis con lona, papel picado, piñata, ofrenda, casa Infonavit (variantes), vecindad, tortillería,
tiendita de abarrotes, mercado municipal (módulos), caseta de cobro, gasolinera, tienda de conveniencia.
