# Governance

México Procedural grows in two stages. The rules for the second stage are written now so that the
transition is mechanical, not a negotiation.

## Stage 1 — Founding maintainer (current)

- One maintainer (see [MAINTAINERS.md](MAINTAINERS.md)) decides everything and commits directly to `main`.
- Even so, every rule in this repository (schemas, IP policy, provenance, DCO sign-off) already applies to
  the maintainer's own work, so the history is clean when the project opens.
- Architecture and policy decisions are still written down as RFCs or ADR-style notes in
  [docs/rfcs/](docs/rfcs/), so future contributors can see *why*.

## Stage 2 — Modules (after public opening)

Modelled on Blender's modules and the Linux `MAINTAINERS` file.

### Roles

| Role | Rights | How to become one |
| :--- | :--- | :--- |
| **Contributor** | Opens issues and PRs | Anyone who follows the [Code of Conduct](CODE_OF_CONDUCT.md) |
| **Reviewer** | Approves PRs in a module (non-binding outside it); cultural reviewers approve regional accuracy | Nominated by a module owner after ~5 good reviews or contributions |
| **Module owner** | Binding approval and merge rights in a module; triages its issues | Nominated by maintainers; lazy consensus of the maintainers |
| **Maintainer** | Repository administration, releases, cross-module decisions, security response | Existing module owner, by consensus of all maintainers |

### Modules

| Module | Scope (paths) |
| :--- | :--- |
| Core | `core/`, `schemas/`, recipe API, policy linter |
| Blender integration | `blender/`, add-on UI, Asset Browser integration |
| Export & game-readiness | `core/export/`, engine profiles, LODs, collisions |
| Street commerce | `assets/comercio_ambulante/**` |
| Furniture | `assets/mobiliario/**`, `assets/mobiliario_urbano/**` |
| Signage & roads | `assets/senalizacion/**`, `assets/infraestructura/**` |
| Housing architecture | `assets/vivienda/**` |
| Commercial architecture | `assets/arquitectura_comercial/**` |
| Vehicles | `assets/vehiculos/**` |
| Typography | `fonts/**` |
| Documentation & translation | `docs/**`, `README*` |
| CI & security | `.github/**`, `tools/**` |

Module owners are listed in [MAINTAINERS.md](MAINTAINERS.md) and enforced via `.github/CODEOWNERS`.

### Decision making

1. **Lazy consensus** for ordinary changes: a PR approved by the required reviewers and without unresolved
   objections for 72 hours (48 hours for fixes) can be merged.
2. **RFC** ([template](docs/rfcs/0000-template.md)) for: schema changes, recipe API changes, new licences or
   licensing exceptions, new dependencies, new categories/modules, changes to this document. An RFC is open
   for at least 14 days and is accepted by consensus of the maintainers.
3. **Vote**, when consensus fails: simple majority of maintainers; the founding maintainer breaks ties during
   the first year after opening.
4. **IP or legal doubts block a merge**, whatever the vote. When in doubt, leave it out.

### Inactivity

Module owners with no activity for 6 months are moved to *emeritus* (with thanks) and can return on request.

## Releases

- **Time-based**, as at LibreOffice and Blender: a release every **quarter** (March, June, September,
  December), once Phase 3 is reached. Before that, releases happen when a roadmap phase is completed.
- **Stages** (adapted from Blender's "bcon"): *open* (all merges) → *feature freeze* 3 weeks before release
  (fixes, references and docs only) → *release candidate* 1 week before → *release*.
- **Versioning**
  - Add-on / library: Semantic Versioning (`MAJOR.MINOR.PATCH`), as the Blender extension manifest requires.
  - Each asset has its own SemVer `version` in `asset.toml`. **MAJOR** = a breaking change for users
    (parts renamed or removed, a parameter removed or its meaning changed, pivot moved); **MINOR** = new
    parameters, variants or parts with backwards-compatible defaults; **PATCH** = fixes that keep
    the defaults visually equivalent.
  - The **same version + parameters + seed must produce the same geometry** (see
    [recipe determinism](docs/specs/recipe-api.md#determinism)).
- **Artifacts**: Blender extension `.zip`, per-category glTF packs at default parameters, font packages,
  checksums, SBOM and build attestations ([pipeline](docs/ci/pipeline.md#release)).

## Changes to governance

By RFC, accepted by consensus of all maintainers.
