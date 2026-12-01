# CI pipeline (phased plan)

The project starts with a single developer and a limited GitHub Actions quota, so checks are introduced **in
phases**. Every check is specified now, gets a stable ID, and is first implemented as a **local command**; it moves
to GitHub Actions only when it is needed and affordable.

> Quota note: GitHub Actions minutes on standard GitHub-hosted runners are free for **public** repositories; private
> repositories consume the account's monthly allowance. While the repository is private, keep Actions off or
> minimal; after it is public, Phases 2–4 become affordable. Re-check GitHub's current billing terms before each
> phase.

## Principle: one command, two places

All checks live in `tools/` and are run through a single entry point (implemented: CHK-FILES, SCHEMA, POLICY,
BUILD + PARTS + budgets, GOLDEN, REUSE, LINT, UNIT; `tools/blender_preview.py` covers PREVIEW and a first
EXPORT pass locally):

```
python -m tools.check                # everything that applies to the changed files
python -m tools.check --only CHK-SCHEMA,CHK-POLICY
python -m tools.check --blender      # also the checks that need headless Blender
```

CI workflows only call this entry point. There is no logic in YAML, so local results equal CI results and moving
a check into Actions is a one-line change.

## Check catalogue

| ID | What it checks | Needs Blender | Local from | CI from |
| :--- | :--- | :---: | :---: | :---: |
| CHK-REUSE | `reuse lint`: every file has licence + copyright info | — | P1 | P2 |
| CHK-FILES | File-type allowlist, size limits, no `.blend` (also by magic bytes), no executables | — | P1 | P2 |
| CHK-SCHEMA | `asset.toml` and presets validate against `schemas/asset.schema.json`; id/folder/category match; unique IDs; `uses` resolvable and acyclic | — | P1 | P2 |
| CHK-POLICY | Recipe AST policy linter ([restrictions](../specs/recipe-api.md#restrictions)) | — | P1 | P2 |
| CHK-UNIT | `pytest` for `core/` and `tools/` (pure Python + NumPy) | — | P1 | P2 |
| CHK-LINT | `ruff check` + `ruff format --check` | — | P1 | P2 |
| CHK-BUILD | Each changed asset builds in pure Python at defaults, every preset, and min/max of every parameter, within time/vertex budgets | — | P1 | P3 |
| CHK-PARTS | Parts/sockets produced == declared; repeat counts; one root | — | P1 | P3 |
| CHK-GOLDEN | Geometry hashes match `tests/golden.toml`, or the version was bumped correctly | — | P2 | P3 |
| CHK-GEOM | Manifold/closed where required, no degenerate faces, normals outward, origins at pivots, scale (1,1,1), triangle budgets per LOD, collider enclosure tolerance | ✅ (or core) | P2 | P3 |
| CHK-IMG | Images open and re-encode cleanly (Pillow), EXIF/GPS absent, dimensions sane | — | P2 | P3 |
| CHK-EXPORT | Headless Blender: materialise → export glTF → Khronos glTF-Validator: 0 errors | ✅ | P2 | P3 |
| CHK-PREVIEW | Headless render (Workbench/EEVEE) of thumbnail + 8-frame turntable, uploaded as PR artifact | ✅ | P3 | P4 |
| CHK-FONT | fontmake build + fontbakery + ots-sanitize for changed font families | — | P3 | P4 |
| CHK-DCO | Every commit has a `Signed-off-by` matching the author | — | — | P5 (DCO GitHub App, no Actions minutes) |
| CHK-SCORECARD | OpenSSF Scorecard | — | — | P5 (weekly) |

Headless Blender runs use `blender --background --factory-startup --python-exit-code 1 -P tools/blender_runner.py`
with a pinned Blender version (the extension's minimum LTS plus the latest stable when affordable).

## Phases

| Phase | Trigger | Workflows |
| :--- | :--- | :--- |
| **P0** (now) | Docs only | None. |
| **P1** | Core library exists | None in Actions. A **pre-commit hook** runs `tools.check --fast` (REUSE, FILES, SCHEMA, POLICY, LINT, UNIT on changed files). |
| **P2** | Before inviting first collaborators | `checks.yml`: on `pull_request` and `push` to `main`, **path-filtered**, ubuntu-latest, Python only (no Blender), `concurrency` cancels superseded runs, target < 2 min. |
| **P3** | Repository public (free minutes) | `assets.yml`: only when `assets/**` or `core/**` changes; matrix **only over changed assets**; cached Blender download; BUILD, PARTS, GOLDEN, GEOM, IMG, EXPORT. |
| **P4** | First tagged release | `preview.yml` (renders, artifact upload, PR comment via a separate `workflow_run` job with write permission that never executes PR code); `fonts.yml`; `release.yml`. |
| **P5** | Public opening | Branch protection/rulesets, required checks, DCO app, CODEOWNERS enforcement, Scorecard, Dependabot. |

### Cost controls

- Path filters on every workflow; docs-only PRs run nothing but CHK-REUSE.
- `concurrency: { group: ${{ github.workflow }}-${{ github.ref }}, cancel-in-progress: true }`.
- Only changed assets are built (`tools.check --changed-since origin/main`).
- Cache Blender and pip downloads; pin versions so caches hit.
- Heavy jobs (`CHK-PREVIEW`) run only when a PR has the label `ready-for-review`.
- Require approval for workflows from first-time contributors (repository setting).

## Security rules for workflows

1. Default `permissions: contents: read` at the top of every workflow; grant more per job only when needed.
2. **Never** use `pull_request_target` or `workflow_run` to check out and run PR code. Jobs with write tokens
   (PR comments) consume **artifacts** produced by an unprivileged run, and treat them as untrusted data.
3. Pin every third-party action to a **full commit SHA** (with the version in a comment); Dependabot updates them.
4. No secrets in jobs triggered by PRs. Releases use OIDC (attestations) instead of long-lived tokens where possible.
5. No self-hosted runners for jobs triggered by public PRs.
6. Do not interpolate untrusted context (`${{ github.event.pull_request.title }}`, branch names) directly into
   `run:` scripts; pass them through environment variables.
7. `.github/` changes need maintainer approval (CODEOWNERS) and must come in a dedicated PR.

## Release

Built only by `release.yml` from a signed, protected tag `vX.Y.Z`:

1. Run the full check suite.
2. Build the Blender extension `.zip` (`blender --command extension build`), and validate it
   (`blender --command extension validate`).
3. Export per-category glTF packs at default parameters + `ATTRIBUTION.txt` + `manifest.json`.
4. Build fonts.
5. Generate SBOM, SHA-256 checksums, and **build provenance attestations** (`actions/attest-build-provenance`).
6. Draft a GitHub Release with the changelog; a maintainer publishes it. Later: submit to extensions.blender.org.
