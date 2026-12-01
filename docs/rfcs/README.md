# RFCs (design proposals)

Significant changes are discussed in writing before they are built, like Blender's design tasks and Rust's RFCs.

**Needs an RFC:** schema changes, recipe API changes, licensing changes, new dependencies, new categories or modules,
governance changes, new export formats, anything that breaks existing assets.

**Does not need one:** new assets (use the *Asset proposal* issue), bug fixes, documentation.

## Process

1. Copy `0000-template.md` to `NNNN-short-title.md` (next free number) and open a PR labelled `rfc`.
2. Discussion happens on the PR. Minimum 14 days open (Stage 2; in Stage 1 the founding maintainer may accept
   immediately, but must still write it down).
3. Accepted → merged with status `accepted`; rejected → merged with status `rejected` and the reason, so the idea's
   history is kept.
4. Implementation PRs link to the RFC.

## Index

| # | Title | Status |
| :--- | :--- | :--- |
| 0001 | [Foundations: licensing, recipes in Python, no .blend sources](0001-foundations.md) | accepted |
