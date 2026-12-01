# Architecture overview (planned)

```
                ┌──────────────────────────────── repository ────────────────────────────────┐
                │                                                                             │
 assets/<cat>/<id>/                     core/ (package `mxp`, pure Python + NumPy, no bpy)    │
   asset.toml ──── validated by ──────▶ schemas/asset.schema.json                             │
   recipe.py  ──── linted by ─────────▶ tools/policy (AST rules)                              │
        │                                                                                     │
        │ imports only                                                                         │
        ▼                                                                                     │
   mxp.recipe (Params, Rng, prim, ops, Assembly) ──▶ Assembly (parts, meshes, sockets, joints) │
                                                          │                                    │
                          ┌───────────────────────────────┼─────────────────────────────┐      │
                          ▼                               ▼                             ▼      │
              blender/ (add-on, bpy)            core/export (no Blender)       tests/ + tools/check
              objects, collections,            glTF writer, colliders,         golden hashes,
              materials, Asset Browser,        LODs, ATTRIBUTION.txt,          geometry checks
              UI from PARAMS                   manifest.json                                  │
                │                                                                             │
                └──── FBX / USD via Blender exporters ───────────────────────────────────────┘
 fonts/<Family>/sources (UFO) ── fontmake ──▶ TTF/OTF (release) ──▶ prim.text(), MSDF atlases
```

## Layers

| Layer | Path | Depends on | Notes |
| :--- | :--- | :--- | :--- |
| Recipes | `assets/**/recipe.py` | `mxp.recipe` only | Restricted Python; reviewed like code. |
| Core | `core/` (`mxp`) | stdlib, NumPy | Geometry kernel, primitives, ops, assembly, colliders, LODs, glTF writer. Unit-tested without Blender. |
| Blender integration | `blender/` | `core`, `bpy` | Thin: converts assemblies into Blender data, UI, procedural materials, Asset Browser catalogue. |
| Tools | `tools/` | `core`, optional Blender | `tools.check` (all CHK-*), policy linter, release helpers. |
| Fonts | `fonts/` | fontmake (build-time) | Separate build; outputs consumed by `prim.text()`. |

The add-on bundles `core/` and all `stable` recipes in the extension zip. Recipes are text, so the whole library
stays small (the procedural advantage over shipping meshes).

## Why not export from Blender only?
A pure-Python glTF writer in `core/export` lets CI and users generate packs without Blender, and keeps exports
deterministic. Blender's exporters are still used for FBX/USD and for users who edit assets in Blender.

## Relation to sister projects
Shares design patterns with *Procedural Plant Generator* and *Procedural Bone Generator* (pure core + Blender
layer, JSON Schema contracts, AGENTS.md). A later optional integration may place PPG plants (nopal, agave,
jacaranda) in street scenes; it will be an optional dependency, never required.
