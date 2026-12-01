# Changelog

All notable changes to this project are documented here. Format based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow [SemVer](https://semver.org/).
Per-asset changes are recorded in each asset's `asset.toml` (`[[changelog]]`).

## [Unreleased]

### Added
- Core library `mxp` (pure Python + NumPy): meshes, primitives, sweeps with rotation-minimising frames, lathe,
  ops, assemblies with parts/sockets/joints/colliders, parameters, deterministic RNG, recipe loader with
  AST policy linter and restricted execution, validation against `asset.toml`.
- Blender extension: Add menu, sidebar panel generated from recipe parameters, presets, live regeneration,
  procedural materials, colliders (box, cylinder, convex, convex decomposition), physics metadata as custom
  properties (exported as glTF extras), sockets, hinge constraints.
- First assets (draft): `olla_tamales`, `mesa_plastica`, `silla_plastica`, `silla_plegable_metal`,
  `banco_metalico`.
- `python -m tools.check` (local CI), `tools/blender_preview.py` (headless renders and glTF export), tests.
- Evaluated reference sources in the provenance policy; `espuma` physics material.
- Phase 0 foundations: governance, contribution process (DCO), licensing (GPL-3.0-or-later code,
  CC-BY-4.0 outputs and docs, OFL-1.1 fonts), IP/provenance/cultural-review policies, asset specification and
  JSON Schema, recipe API specification, game-readiness and typography specs, threat model, phased CI plan,
  RFC process and roadmap.
