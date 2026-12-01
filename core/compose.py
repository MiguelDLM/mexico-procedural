# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Asset composition (``[[uses]]``): version ranges and the resolver behind ``Assembly.use``."""

from __future__ import annotations

import hashlib

MAX_DEPTH = 4


class UsesError(ValueError):
    pass


def _numbers(text: str) -> list[int]:
    return [int(x) for x in text.split(".")]


def satisfies(version: str, spec: str) -> bool:
    """SemVer range as accepted by the schema: ``^1.2``, ``~1.2.3`` or ``1.2`` (prefix match).

    ``^`` keeps the left-most non-zero component fixed; ``~`` keeps major.minor (major if only that is given).
    """
    have = _numbers(version)
    op = spec[0] if spec[0] in "^~" else ""
    want = _numbers(spec[len(op) :])
    if not op:
        return have[: len(want)] == want
    full = want + [0] * (3 - len(want))
    if have < full:
        return False
    if op == "^":
        keep = next((i + 1 for i, n in enumerate(want) if n != 0), len(want))
    else:
        keep = min(2, len(want))
    return have[:keep] == full[:keep]


def declared_uses(meta: dict) -> dict[str, str]:
    return {u["id"]: u["version"] for u in meta.get("uses", [])}


def child_seed(seed: int, name: str) -> int:
    """Stable seed for a used asset: depends on the parent's seed and the instance name only."""
    digest = hashlib.blake2b(f"{int(seed)}/{name}".encode(), digest_size=4).digest()
    return int.from_bytes(digest, "little") & 0x7FFFFFFF


def check_graph(metas: dict[str, dict]) -> list[str]:
    """Problems in the ``uses`` graph of ``{asset_id: asset.toml}``: unknown ids, versions, cycles."""
    errs: list[str] = []
    for asset_id, meta in metas.items():
        for used, spec in declared_uses(meta).items():
            if used not in metas:
                errs.append(f"{asset_id}: uses unknown asset {used!r}")
            elif not satisfies(metas[used]["version"], spec):
                errs.append(f"{asset_id}: uses {used} {spec}, but its version is {metas[used]['version']}")

    def visit(node, path):
        if node in path:
            errs.append(f"uses cycle: {' -> '.join(path[path.index(node) :] + [node])}")
            return
        for used in declared_uses(metas.get(node, {})):
            visit(used, path + [node])

    for asset_id in metas:
        visit(asset_id, [])
    return sorted(set(errs))
