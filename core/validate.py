# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Checks that a built assembly matches its asset.toml (CHK-PARTS, budgets) and physical sanity."""

from __future__ import annotations

from .assembly import Assembly
from .catalogs import materials, physics_materials
from .loader import AssetDef


def expected_count(part_meta: dict, values) -> int:
    rep = part_meta.get("repeat", 1)
    return int(values.get(rep)) if isinstance(rep, str) else int(rep)


def check_assembly(asset: AssetDef, asm: Assembly, values) -> list[str]:
    """Return a list of problems (empty = OK). ``values`` is the resolved Values used to build."""
    errs: list[str] = []
    declared = {p["name"]: p for p in asset.meta["parts"]}
    built = {p.name for p in asm.parts if p.meta is None}    # used assets declare their own
    for name in built - declared.keys():
        errs.append(f"part {name!r} built but not declared in asset.toml")
    for name, pm in declared.items():
        n = asm.count(name)
        want = expected_count(pm, values)
        if n != want:
            errs.append(f"part {name!r}: built {n} instance(s), asset.toml expects {want}")
    roots = [p for p in asset.meta["parts"] if p["joint"] == "root"]
    if len(roots) != 1:
        errs.append(f"exactly one part must have joint = 'root' (found {len(roots)})")
    obj_names = {p.object_name for p in asm.parts}
    for p in asm.parts:
        if p.parent is not None and p.parent not in obj_names:
            errs.append(f"part {p.object_name!r}: parent {p.parent!r} does not exist")
        if p.material not in materials():
            errs.append(f"part {p.object_name!r}: material {p.material!r} not in core/data/materials.toml")
        if p.texture is not None and not ((p.source or asset.path) / p.texture).is_file():
            errs.append(f"part {p.object_name!r}: texture {p.texture!r} not found")
        if p.mesh.vertex_count == 0:
            errs.append(f"part {p.object_name!r} is empty")
        pm = declared.get(p.name)
        if pm and pm["collision"] == "convex_decomposition" and not p.colliders:
            errs.append(f"part {p.object_name!r}: convex_decomposition needs colliders=[...] pieces")
    for pm in declared.values():
        if pm["physics_material"] not in physics_materials():
            errs.append(f"part {pm['name']!r}: unknown physics_material {pm['physics_material']!r}")
    declared_sockets = {s["name"] for s in asset.meta.get("sockets", [])}
    if declared_sockets != set(asm.sockets):
        errs.append(f"sockets built {sorted(asm.sockets)} != declared {sorted(declared_sockets)}")
    budget = asset.meta["budget"]["lod0"]
    if asm.triangle_count > budget:
        errs.append(f"LOD0 budget exceeded: {asm.triangle_count} tris > {budget}")
    lo, hi = asm.bounds()
    if lo[2] < -0.005:
        errs.append(f"geometry below ground (min z = {lo[2]:.3f} m)")
    return errs


def part_mass(asset: AssetDef, asm: Assembly, object_name: str) -> float:
    """Mass in kg: declared value, or volume × density for ``mass = "derived"``."""
    part = asm.get(object_name)
    pm = part.meta or asset.part_meta(part.name)
    m = pm["mass"]
    if isinstance(m, dict):
        return float(m["kg"])
    density = physics_materials()[pm["physics_material"]]["density"]
    return part.mesh.volume() * density
