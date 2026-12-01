# RFC 0001 — Foundations

- **Status:** accepted
- **Author(s):** @MiguelDLM
- **Created:** 2026-12-01
- **Module(s):** all

## Summary
Records the founding decisions so future contributors know why they were made.

## Decisions

1. **Name:** *México Procedural*; repository `mexico-procedural`; Blender extension id `mexico_procedural`;
   core Python package `mxp`.
2. **Hosting:** GitHub (reach, Discussions, private vulnerability reporting, artifact attestations, LFS).
3. **Licensing:** code GPL-3.0-or-later (required for Blender add-ons); generated assets, references and docs
   **CC-BY-4.0** (users only need to credit authors); fonts OFL-1.1; trivial config CC0-1.0. REUSE-compliant.
   *Rejected:* CC0 for assets (the author preferred attribution); CC-BY-SA (share-alike would burden games).
4. **Contribution certification:** DCO sign-off (Linux), no CLA.
5. **Recipes are Python** using a restricted, Blender-independent API (`mxp.recipe`), rather than Geometry Nodes.
   Reasons: reviewable text diffs, unit-testable without Blender, determinism control, the same pure-Python
   `core/` + `blender/` architecture as the author's other procedural projects.
   *Rejected:* Geometry Nodes node groups stored in `.blend` (binary, hard to review, can carry Python drivers).
   Geometry Nodes may still be used *inside* the Blender layer for materials/scattering, generated from code.
6. **No `.blend` files as sources** (security and reviewability).
7. **No real trademarks** in the repository; brand slots for user-supplied decals.
8. **Phased CI**: all checks defined now, implemented locally first, moved to Actions per phase (quota).
9. **Documentation language:** English for code and technical docs; README and glossary bilingual; Spanish
   translations of the contributor docs before public opening. Asset IDs in Mexican Spanish.

## Influences
Linux kernel (DCO, MAINTAINERS, subsystem commit prefixes), Blender (modules, bcon release stages, extension
platform), LibreOffice (licence statement, time-based releases), ArtCraft (one PR per issue, isolated CI changes,
dependency licence allowlist, NOTICE file, AGENTS.md), Poly Haven / ambientCG / Kenney (free asset distribution),
REUSE (FSFE), OpenSSF (supply-chain practices).
