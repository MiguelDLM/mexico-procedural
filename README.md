<!-- SPDX-FileCopyrightText: 2026 México Procedural contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# México Procedural

*[Leer en español](README.es.md)*

> **Status: Phase 0 — foundations.** The rules, schemas and pipelines are being defined. No code yet, and
> **contributions are not open yet** (see [docs/ROADMAP.md](docs/ROADMAP.md)).

**México Procedural** is an open, community-maintained library of **procedural 3D assets of Mexico** for
Blender: street-vendor tricycles, tamale pots, taco stands, plastic party chairs, folding metal chairs,
road signage, Infonavit-style housing, gas stations, corner shops, and more.

The aim is to make it easy to "mexicanize" games, mods, renders and animations with assets that are:

- **Free to use.** Generated assets are licensed **CC-BY-4.0**: use them anywhere, including commercially,
  as long as you credit the authors.
- **Procedural.** Each asset is a Python *recipe* with documented parameters, so one recipe yields many
  variants: a taco stand of any length with as many stools as you need, or an Infonavit house with or
  without a second floor, a garage or owner-built extensions.
- **Modular and game-ready.** Every physical part is its own object with a pivot, a collision shape, a
  physics material and an approximate mass. A pot's lid can fly off in a crash and a stand's stools can be
  knocked over. Real-world scale, LODs, sockets and glTF 2.0 export come built in.
- **Documented.** Every measurement points to a source (an official standard, a measured sample or a
  published plan). See [docs/policies/provenance.md](docs/policies/provenance.md).
- **Brand-free.** The repository contains no real trademarks or logos. Buildings come with empty sign
  slots. See [docs/policies/intellectual-property.md](docs/policies/intellectual-property.md).

## Quick start (development)

```bash
# Run the add-on from the repository (Blender ≥ 4.2): link it into your extensions folder
ln -s "$PWD" ~/.config/blender/<version>/extensions/user_default/mexico_procedural
# then enable "México Procedural" in Preferences → Add-ons, and use Add → México Procedural (3D Viewport)

# Local checks (Python ≥ 3.11)
pip install -e ".[dev]"        # numpy, pytest, jsonschema, reuse, ruff
python -m tools.check

# Headless previews and glTF export
blender -b --factory-startup -P tools/blender_preview.py -- --out /tmp/prev --gltf
```

### Assets so far (v0.1, draft)

| Asset | Parts | Highlights |
| :--- | :--- | :--- |
| `olla_tamales` — Olla tamalera | body, **detachable lid**, 2 handles, steamer rack | hammered/plain aluminium, dents, size presets |
| `mesa_plastica` — Mesa de plástico | top, 4 **detachable legs** | square/round, 7 colours |
| `silla_plastica` — Silla monobloc | 1 part, convex-decomposition collider | arms, slats/slots, recline, 7 colours |
| `silla_plegable_metal` — Silla plegable | front frame, rear frame (**hinge**), seat (**hinge**) | `plegado` 0–1 for folding animation |
| `banco_metalico` — Banco de taquería | frame, vinyl cushion | height, 3/4 legs, foot ring, colours |

## Documentation map

| Topic | Document |
| :--- | :--- |
| How to contribute (when open) | [CONTRIBUTING.md](CONTRIBUTING.md) |
| Who decides, and how | [GOVERNANCE.md](GOVERNANCE.md), [MAINTAINERS.md](MAINTAINERS.md) |
| Reporting security problems | [SECURITY.md](SECURITY.md) |
| Code of conduct | [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) |
| Architecture overview | [docs/architecture.md](docs/architecture.md) |
| Asset package format (`asset.toml`) | [docs/specs/asset-spec.md](docs/specs/asset-spec.md), [schemas/asset.schema.json](schemas/asset.schema.json) |
| Recipe API (Python) and its restrictions | [docs/specs/recipe-api.md](docs/specs/recipe-api.md) |
| Naming, units, axes | [docs/specs/naming-and-units.md](docs/specs/naming-and-units.md) |
| Game-readiness (collisions, LODs, export) | [docs/specs/game-readiness.md](docs/specs/game-readiness.md) |
| Typography | [docs/specs/typography.md](docs/specs/typography.md) |
| Licensing | [docs/policies/licensing.md](docs/policies/licensing.md) |
| Trademarks and intellectual property | [docs/policies/intellectual-property.md](docs/policies/intellectual-property.md) |
| References and provenance | [docs/policies/provenance.md](docs/policies/provenance.md) |
| Cultural review | [docs/policies/cultural-review.md](docs/policies/cultural-review.md) |
| Threat model | [docs/security/threat-model.md](docs/security/threat-model.md) |
| CI pipeline (phased) | [docs/ci/pipeline.md](docs/ci/pipeline.md) |
| Design proposals (RFCs) | [docs/rfcs/](docs/rfcs/) |
| Roadmap | [docs/ROADMAP.md](docs/ROADMAP.md) |
| Glossary (es/en) | [docs/glossary.md](docs/glossary.md) |

## Licensing at a glance

| What | License |
| :--- | :--- |
| Code: add-on, core library, recipes, tools | [GPL-3.0-or-later](LICENSES/GPL-3.0-or-later.txt) |
| Generated assets, exported files, textures, reference photos, documentation | [CC-BY-4.0](LICENSES/CC-BY-4.0.txt) |
| Fonts | [OFL-1.1](https://openfontlicense.org) (text added to `LICENSES/` with the first font) |
| Trivial configuration files | [CC0-1.0](LICENSES/CC0-1.0.txt) |

What you generate with a recipe is CC-BY-4.0, **not** GPL. See
[docs/policies/licensing.md](docs/policies/licensing.md#output-license) and [NOTICE](NOTICE) for how to give
credit.

The repository follows the [REUSE](https://reuse.software) specification.
