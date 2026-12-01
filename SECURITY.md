# Security policy

México Procedural ships **Python code that runs inside the user's Blender**: the add-on, the core library
and every asset recipe. A malicious recipe would run with the same permissions as Blender. We take that
seriously. The full analysis is in [docs/security/threat-model.md](docs/security/threat-model.md).

## Supported versions

| Version | Supported |
| :--- | :--- |
| Latest release | ✅ |
| Previous minor release | ✅ security fixes only, for 3 months after a new minor |
| Older | ❌ |

(Nothing has been released yet.)

## Reporting a vulnerability

**Do not open a public issue.** Use GitHub's **private vulnerability reporting** ("Report a vulnerability" in
the repository's *Security* tab), enabled when the repository goes public.

Please include the affected version or commit, the file(s), and a description or proof of concept that
does not harm anyone's machine.

Examples of what to report:

- A recipe or asset that can read or write files, open network connections, import modules or execute code
  outside the [recipe API](docs/specs/recipe-api.md#restrictions), or a way to bypass the policy linter.
- Malicious content in a merged asset, font, image or release artifact.
- Compromise of the CI/release pipeline or of a maintainer account.
- Copyright or trademark violations are **not** security issues; report them as normal issues with the
  `needs: ip-review` label, or privately to the maintainers if they involve personal data.

## Our commitment

| Step | Target |
| :--- | :--- |
| Acknowledge report | 3 business days |
| Initial assessment | 7 days |
| Fix or mitigation for high/critical | 30 days |
| Public advisory (GitHub Security Advisory, CVE when applicable) | After a fix ships, crediting the reporter unless they prefer otherwise |

We follow coordinated disclosure. If a malicious asset was released, we will **yank** the release, publish
an advisory naming the affected asset versions, and release a fixed version.

## Hardening already part of the design

- No `.blend` files are accepted (they can carry auto-run scripts and Python drivers).
- Recipes are restricted Python, checked by a static policy linter at review time **and** at load time.
  The linter is a guard rail, not a sandbox: the real barrier is human review plus the
  [two-approval rule](GOVERNANCE.md) for code paths.
- The add-on only loads recipes bundled with a signed release, unless the user explicitly enables external
  recipe folders (with a warning).
- CI never runs untrusted code with secrets or write permissions ([pipeline](docs/ci/pipeline.md#security-rules-for-workflows)).
