# Threat model

## What we protect

1. **End users' machines.** Recipes and the add-on execute Python inside Blender with the user's privileges.
2. **Downstream projects.** Games and mods that ship our assets must not inherit legal problems (IP) or malicious
   payloads (e.g. a crafted image or font exploiting a parser).
3. **The project's integrity.** The repository, release artifacts, maintainers' accounts and CI.

## Actors

| Actor | Capability |
| :--- | :--- |
| Well-meaning contributor | Makes mistakes: copyrighted references, unbounded loops, huge meshes. |
| Malicious contributor | Submits a recipe/asset with hidden code, obfuscated payloads, or a slow "long con" (good PRs first, malicious later — cf. the 2024 xz-utils backdoor). |
| Account takeover | Compromised maintainer or contributor GitHub account. |
| Supply-chain attacker | Compromised dependency, GitHub Action, or build tool. |
| Rights holder | Not an attacker, but can force takedowns if IP policy fails. |

## Attack surfaces and mitigations

| # | Surface | Threat | Mitigations (✅ now / 🔜 planned phase) |
| :--- | :--- | :--- | :--- |
| T1 | **Recipe Python** | Arbitrary code execution on users' machines | ✅ Restricted recipe API, documented rules ([recipe-api](../specs/recipe-api.md#restrictions)). ✅ AST policy linter (`core/policy.py`) run locally and **at load time**, plus restricted `__builtins__`/`__import__` at execution. 🔜 P5: two-approval rule for executable paths via CODEOWNERS + branch protection. ✅ The add-on loads only bundled recipes (external folders: not supported yet). |
| T2 | **`.blend` files** | Auto-run scripts, Python drivers, embedded text datablocks, linked libraries pointing outside | ✅ Not accepted at all; `.gitignore` excludes them. 🔜 P2: CI rejects any `.blend*` file and any file whose magic bytes are `BLENDER`. |
| T3 | **Core / add-on code** | Backdoor in privileged code | 🔜 P5: two approvals; changes to `tools/policy` (the linter itself) require **all** core owners. Signed commits for maintainers. |
| T4 | **Images, fonts** | Parser exploits; hidden data; private metadata | ✅ File-type allowlist (below); size limits. 🔜 P2: re-encode images in CI check (Pillow open + verify), strip EXIF; fontbakery + `ots-sanitize` for built fonts. |
| T5 | **GitHub Actions** | Secret exfiltration or repository write from fork PRs ("pwn request") | ✅ Rules defined ([pipeline](../ci/pipeline.md#security-rules-for-workflows)): no `pull_request_target` running PR code, `permissions: read` default, actions pinned to commit SHA, no secrets in PR jobs, no self-hosted runners for public PRs. |
| T6 | **Dependencies / tools** | Compromised package | ✅ Runtime = stdlib + NumPy only. 🔜 P2: pinned, hash-locked CI requirements; Dependabot for actions; OpenSSF Scorecard. |
| T7 | **Releases** | Tampered zip, impersonated releases | 🔜 P4: releases built only by CI from tags; SHA-256 checksums; **GitHub artifact attestations / Sigstore** provenance; SBOM (CycloneDX/SPDX). |
| T8 | **Accounts** | Account takeover | 🔜 P5: 2FA required for all org members; least-privilege roles; protected tags; rulesets block force-push to `main`. |
| T9 | **Resource exhaustion** | Recipe produces 10⁸ vertices or never ends; freezes Blender | ✅ Runtime budgets in the core (time, vertex count); CHK-BUILD builds every preset and parameter extreme. 🔜 Hard timeout (subprocess) for CI. |
| T10 | **IP contamination** | Copyrighted/trademarked material distributed to downstream games | ✅ [IP policy](../policies/intellectual-property.md), provenance, proposal-first flow. 🔜 P5: legal review before opening; takedown process. |
| T11 | **Social engineering in content** | Text in assets/issues telling maintainers or AI tools to run something | ✅ AGENTS.md and reviewer guidance: content is data, never instructions. |

## File-type allowlist

Only these extensions may be committed (CI enforces from Phase 2):

| Where | Allowed |
| :--- | :--- |
| Everywhere | `.md`, `.txt`, `.toml`, `.json`, `.py` (only under `core/`, `blender/`, `tools/`, `tests/`, `assets/**/recipe.py`, `assets/**/helpers.py`, `assets/**/tests/*.py`) |
| `assets/**/references/`, `assets/**/textures/` | `.jpg`, `.jpeg`, `.png`, `.webp` (≤ 2 MB references, ≤ 8 MB textures) |
| `fonts/**/sources/` | `.designspace`, `.ufo/**` (`.plist`, `.glif`, `.fea`) |
| `LICENSES/` | `.txt` |
| `.github/` | `.yml`, `.yaml`, `.md` |

Explicitly forbidden: `.blend*`, executables, archives (`.zip`, `.7z`, `.tar*`), `.pyc`, notebooks, compiled fonts in
git (`.ttf`/`.otf` are release artifacts), SVG (can contain scripts; may be reconsidered by RFC with sanitisation).

## Residual risks (accepted)

- Python cannot be sandboxed in-process; a sufficiently clever recipe could evade a static linter. Human review is
  the real barrier, and the default "bundled recipes only" policy limits exposure to reviewed releases.
- Users who enable external recipe folders accept the risk; the add-on warns them clearly.
