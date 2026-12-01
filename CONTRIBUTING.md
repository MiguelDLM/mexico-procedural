# Contributing to México Procedural

> **Contributions are not open yet.** The project is in Phase 0/1 with a single maintainer. This document
> describes the process that applies once the repository opens (see the opening checklist in
> [docs/ROADMAP.md](docs/ROADMAP.md#phase-5--public-opening)). Until then, issues are welcome for
> discussion, but pull requests from outside will be closed with a link here.

Thank you for helping build a free library of Mexican 3D assets. This guide follows practices from
the Linux kernel (Developer Certificate of Origin, subsystem-prefixed commits, maintainers file),
Blender (modules with owners, design tasks before code), LibreOffice (license statement, time-based
releases) and ArtCraft (one PR per issue, CI changes isolated, dependency license allowlist).

## Ways to contribute

| Kind | Where to start |
| :--- | :--- |
| Propose a new asset | Open an **Asset proposal** issue (template) — *before* writing a recipe |
| Write or improve a recipe | Pick an issue labelled `asset: accepted` |
| Contribute references (photos, measurements, plans) | Comment on the asset's issue; see [provenance policy](docs/policies/provenance.md) |
| Cultural / regional review | Ask to join the reviewers list for your region ([cultural review](docs/policies/cultural-review.md)) |
| Fonts | See [typography spec](docs/specs/typography.md); open a *Font proposal* issue |
| Core library, Blender add-on, tools | Pick an issue labelled `area: core` / `area: blender`; larger changes need an [RFC](docs/rfcs/) |
| Documentation and translation | Always welcome; Spanish translations are a priority |

## The contribution lifecycle

1. **Proposal issue.** For a new asset: name (es/en), category, references you have, licence of each
   reference, list of parts (what must be a separate object and why), target polygon budget. A maintainer
   or module owner checks IP risk ([IP policy](docs/policies/intellectual-property.md)) and duplicates,
   then labels it `asset: accepted` or explains what is missing. This avoids two people modelling the same
   chair and catches trademark problems before anyone spends a weekend on them.
2. **Fork and branch.** Branch name: `asset/<asset_id>`, `fix/<short-topic>`, `core/<short-topic>`,
   `docs/<short-topic>`.
3. **Work locally** and run the local checks (`python -m tools.check`, planned — see
   [CI pipeline](docs/ci/pipeline.md)). They are the same checks CI runs.
4. **Pull request.** Fill in the template. **One PR per issue / per asset.**
5. **Automated checks** (when enabled; see the phases in [docs/ci/pipeline.md](docs/ci/pipeline.md)).
6. **Review.**
   - Technical review by a module owner (see [MAINTAINERS.md](MAINTAINERS.md)).
   - Cultural review for new assets or new regional variants ([policy](docs/policies/cultural-review.md)).
   - Changes to `core/`, `blender/`, `tools/`, `schemas/`, `.github/` need **two** maintainer approvals
     (enforced by `CODEOWNERS` + branch protection once public).
7. **Merge.** Maintainers squash-merge asset PRs and rebase-merge multi-commit core PRs. The `Signed-off-by`
   lines are preserved.
8. **Release.** Merged assets ship in the next scheduled release ([GOVERNANCE.md](GOVERNANCE.md#releases)).

## Rules for pull requests

- **One PR per issue/asset.** Do not bundle unrelated assets or fixes.
- **Moves/renames and behaviour changes go in separate PRs**, so reviewers can see what really changed.
- **CI and workflow changes (`.github/`) go in their own PR**, never mixed with features.
- **Bug fixes add a test that fails without the fix.**
- **New third-party dependencies** must be on the licence allowlist (GPL-3.0-compatible: MIT, BSD-2/3,
  Apache-2.0, ISC, PSF, LGPL, GPL) and need an RFC or maintainer approval. The runtime target is
  *pure Python + NumPy* (NumPy ships with Blender).
- **No `.blend` files.** Everything is reproducible from text ([why](docs/security/threat-model.md)).
- **No third-party copyrighted material** (photos you did not take, scanned plans, traced logos, fonts).
- **No real trademarks, logos or brand liveries** ([IP policy](docs/policies/intellectual-property.md)).
- Keep recipes within the [recipe API restrictions](docs/specs/recipe-api.md#restrictions); the
  policy linter rejects anything else.

## Commits

### Developer Certificate of Origin (DCO)

We use the [DCO](https://developercertificate.org/) instead of a CLA, as the Linux kernel does: you keep your
copyright and certify that you have the right to submit the work. Sign off every commit:

```
git commit -s
```

which adds `Signed-off-by: Your Name <your@email>` using your git identity. Pseudonyms are accepted if
you are consistently known by them; anonymous contributions are not.

### Licence statement

By signing off, you also agree to the project's licensing (LibreOffice-style licence statement):
code under GPL-3.0-or-later, and **the assets that your recipe generates, plus any references, textures and
documentation you contribute, under CC-BY-4.0**, crediting the names in the asset's `[[authors]]`
([details](docs/policies/licensing.md#output-license)).

### Message format

Linux-style `area: summary`, imperative mood, ≤ 72 characters, blank line, body explaining *why*:

```
assets/olla_tamales: make the lid a detachable part

The lid was merged with the pot body, so physics engines could not
separate them on impact. It is now its own part with a convex collider
and a SOCKET_tapa on the rim.

Signed-off-by: Ana Pérez <ana@example.org>
```

Areas: `assets/<asset_id>`, `core`, `blender`, `export`, `fonts/<family>`, `schemas`, `tools`, `ci`, `docs`.

### AI-assisted contributions

AI tools are allowed. You are fully responsible for what you submit: you must understand it, have tested it,
and be able to certify the DCO, which **only a human can sign**. Disclose the assistance in the PR template
and with an `Assisted-by: <tool>` trailer. Do not submit AI-generated images or references as
*measurements* of real objects.

## Labels (planned)

`asset: proposal` · `asset: accepted` · `asset: in-progress` · `needs: references` · `needs: cultural-review`
· `needs: ip-review` · `area: core|blender|export|fonts|docs|ci` · `good first asset` · `rfc` · `security`

## Code style

- Python ≥ 3.11 (Blender 4.2+ ships 3.11). Formatting and linting with `ruff` (configuration planned).
- `core/` must not import `bpy`; it is pure Python + NumPy and testable without Blender.
- Every source file starts with SPDX headers:
  ```python
  # SPDX-FileCopyrightText: 2026 Your Name <handle>
  # SPDX-License-Identifier: GPL-3.0-or-later
  ```
- English for identifiers, comments and documentation. Asset IDs and part names use Mexican Spanish terms
  in ASCII snake_case (see [naming](docs/specs/naming-and-units.md)), because many objects have no exact
  English equivalent.

## Getting help

Open a GitHub Discussion (enabled at public opening). For conduct issues see
[CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md); for security issues **do not open a public issue**, see
[SECURITY.md](SECURITY.md).
