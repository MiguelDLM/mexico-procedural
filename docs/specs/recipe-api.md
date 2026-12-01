# Recipe API specification (v1, draft)

A **recipe** is a small Python module that declares parameters and builds an *assembly*: a tree of parts made
of meshes, plus sockets and metadata. Recipes **never touch Blender directly**. The core library
(`mxp`, pure Python + NumPy) turns the assembly into Blender objects or exported files. This keeps recipes
testable without Blender, portable to other hosts later, and reviewable.

> Status: implemented in `core/` (v0.1). The **Implemented** list below is authoritative; items under
> **Planned** are not available yet. Names may still change through RFCs before v1.0.

## Shape of a recipe

Simplified from the real [`olla_tamales` recipe](../../assets/comercio_ambulante/olla_tamales/recipe.py):

```python
# SPDX-FileCopyrightText: 2026 Ana Pérez <anaperez>
# SPDX-License-Identifier: GPL-3.0-or-later
"""Olla tamalera: aluminium steamer pot with separate lid."""

import math
from mxp.recipe import Params, Float, Int, Choice, Bool, Assembly, prim, ops, V3

PARAMS = Params(
    diametro = Float(0.40, min=0.25, max=0.70, unit="m",
                     label={"es": "Diámetro", "en": "Diameter"}),
    altura   = Float(0.45, min=0.25, max=0.80, unit="m",
                     label={"es": "Altura", "en": "Height"}),
    abolladuras = Float(0.2, min=0.0, max=1.0,
                        label={"es": "Abolladuras", "en": "Dents"}),
    acabado  = Choice("martillado", ["liso", "martillado"],
                      label={"es": "Acabado", "en": "Finish"}),
)

def build(p, rng) -> Assembly:
    asm = Assembly()
    r = p.diametro / 2
    profile = [(0.0, 0.0), (r * 0.97, 0.0), (r, 0.02), (r, p.altura)]
    body = prim.lathe(profile, segments=32, cap_bottom=True)
    body = ops.dent(body, amount=p.abolladuras * 0.01, rng=rng)
    asm.part("cuerpo", body, material="aluminio_" + p.acabado)
    asm.socket("SOCKET_tapa", V3(0, 0, p.altura))
    lid = prim.lathe([(0, 0.06), (r * 1.02, 0.0)], segments=32)
    asm.part("tapa", lid, material="aluminio_" + p.acabado, at="SOCKET_tapa")
    for i, side in enumerate((-1, 1)):
        asm.part("asa", prim.rod(handle_path, 0.005, bend_radius=0.012), "aluminio_" + p.acabado,
                 instance=i, at=V3(side * r, 0, p.altura * 0.85), parent="cuerpo")
    return asm
```

### Contract

| Symbol | Required | Meaning |
| :--- | :---: | :--- |
| `PARAMS` | ✅ | A `Params(...)` declaration. Parameter types: `Float`, `Int`, `Bool`, `Choice`, `Color`, `Asset` (reference to another asset in `[[uses]]`). Every parameter has a default, bounds (numeric), optional `unit`, and `label` in `es` and `en`. |
| `build(p, rng)` | ✅ | Pure function. `p` is a read-only namespace of validated parameter values; `rng` is a seeded `mxp.recipe.Rng`. Returns an `Assembly`. |
| `LODS` | — | Optional mapping LOD → parameter overrides (e.g. fewer `segments`). Otherwise the core decimates automatically. |
| `validate(p)` | — | Optional extra constraints between parameters; returns a list of error strings. |

### The `mxp.recipe` surface

**Implemented (v0.1)** — see `core/recipe_api.py`:

| Name | Signature / purpose |
| :--- | :--- |
| `Params`, `Float`, `Int`, `Bool`, `Choice` | Parameter declarations. `label=("es", "en")` or `{"es":…, "en":…}`; `Choice(option_labels={opt: ("es", "en")})`; `Float(unit="m" \| "deg")`. |
| `Assembly` | `.part(name, mesh, material, at=(x,y,z) \| "SOCKET_x", rot=(rx,ry,rz)°, instance=i, parent="obj", colliders=[mesh…], joint=hinge(...))`, `.socket(name, at, rot)`. `at`/`rot` are **always in asset space**; `parent` only sets the hierarchy. The part mesh is in local space with its origin at the pivot. |
| `hinge(axis, min_deg, max_deg)`, `slider(axis, min_m, max_m)` | Joint metadata (exported as extras; X-axis hinges get a Limit Rotation constraint in Blender). |
| `moulded(voxel, fillet, target_tris)` → `part(..., fuse=moulded(...))` | The part is **one moulded/cast piece**: compose it from overlapping closed pieces (and leave openings such as slots out of them); the host fuses the pieces into a single watertight surface (voxel union), rounds the junctions with fillets and reduces it to `target_tris`. Colliders keep using the pieces. Use it for monobloc chairs, crates, buckets, cast concrete: anything that does not come apart. |
| `Mesh` | `.translated(x,y,z)`, `.rotated(rx,ry,rz)` (degrees, XYZ), `.rotated_axis(axis, deg, pivot)`, `.scaled(sx,sy,sz)`, `.flipped()`, `.bounds()`, `.size()`, `.volume()`, `.triangle_count`. |
| `merge(*meshes_or_lists)` | Concatenate meshes. |
| `prim.box(sx,sy,sz,center)` · `prim.extrude(profile,h,z0)` · `prim.cylinder(r,h,seg,z0)` · `prim.tube(ro,ri,h,seg,z0)` | Closed solids. Concave extrude profiles are fine. |
| `prim.lathe(profile_rz, segments, closed)` | Surface of revolution about Z; r = 0 points become poles. |
| `prim.sweep(path, profile, closed, caps, bend_radius, bend_segments, up, taper, profile_end, morph)` · `prim.rod(path, r, sides, …)` · `prim.loft(rings, …)` · `prim.fillet_path(...)` | Swept solids with rotation-minimising frames, mitred or filleted corners. Profile x → frame normal (initially `up`), y → binormal. `up` as a list (one guide per path point) gives twist-free guided frames; `profile_end` + `morph=(s0, s1)` morphs the section along the path. |
| `ops.mirror`, `ops.array_linear`, `ops.array_radial`, `ops.place`, `ops.dent(mesh, rng, count, depth, radius, mode)`, `ops.sag`, `ops.taper_z`, `ops.wrap_cylinder(mesh, radius, max_edge)`, `ops.refine(mesh, max_edge)` | Mesh operations. Use `dent(mode="radial")` on thin lathed walls. |
| `sdf.slab(outline, z0, z1, edge, dish)` · `sdf.panel(outline, thickness, origin, wrap, recline, holes, edge, hole_round, rim, rim_r, rim_k)` · `sdf.sweep(path, sections, guides, bend_radius, kind, flip)` (`kind="rect"`, `"L"` or `"U"`: angle / channel profiles of moulded-chair legs with bevels and a `fill` that closes them into a square foot) · `sdf.wall(plan, top, bottom, thickness, base_z, holes, flange, recline, recline_y0, recline_y, side_lean)` (thin constant-thickness wall on a plan curve, described by its unrolled (s, z) silhouette with holes; the backbone of tub-like mouldings) · `sdf.union(nodes, k)` · `sdf.subtract(a, b, k)` · `sdf.mesh(node, cell)` · `sdf.partition(mesh, nodes)` | **Organic one-piece objects.** Signed-distance shapes joined by smooth unions: `k` is the fillet radius of each junction, holes are smooth subtractions. `sdf.mesh` extracts one closed surface (surface nets, cell ≥ 3 mm) in pure NumPy; pass it with `fuse=moulded(voxel=0, target_tris=…)` so the host only reduces it to the budget, and use `sdf.partition` for convex-decomposition collider pieces. Example: `silla_plastica`. |
| `shapes.circle`, `ellipse`, `rect`, `rounded_rect`, `superellipse`, `arc`, `scale`, `offset`, `ccw`, `area` | 2-D profiles (CCW lists of (x, y)). |
| `V3`, `lerp`, `clamp`, `smoothstep` | Small math helpers; `math` is importable too. |
| `rng` (argument of `build`) | `.random()`, `.uniform(a,b)`, `.normal(m,s)`, `.integers(lo,hi)` (inclusive), `.choice(seq)`, `.chance(p)`, `.child(name)`. |

**Planned:** panels with openings, booleans, bevel/solidify, text (fonts), per-recipe `LODS`, `validate(p)`, `Color` and `Asset` parameter types.

## Restrictions

Recipes are code that runs on end users' machines, so they are restricted. The **policy linter**
(`core/policy.py`) parses the recipe's AST and rejects it if any rule is broken. It runs locally
(`python -m tools.check --only CHK-POLICY`), in CI, and again every time the add-on loads a recipe; the recipe then
executes with a curated `__builtins__` whose `__import__` only returns `math` and `mxp.recipe`.

1. **Imports**: only `math` and `mxp.recipe`. No relative imports, no `from x import *`, no private names.
2. **Forbidden names**: `open`, `exec`, `eval`, `compile`, `__import__`, `getattr`, `setattr`, `delattr`,
   `globals`, `locals`, `vars`, `input`, `breakpoint`, `memoryview`, `type`, `object`, `super`, `help`, `dir`,
   `id`, `hash`, `classmethod`, `staticmethod`, `property`, `bytes`, `bytearray`, `exit`, `quit`.
3. **No underscore names**: any name, argument, function or attribute beginning with `_` is rejected
   (`obj.__class__`, `_private`); a bare `_` is allowed.
4. **Forbidden attributes** that reach files or interpreter internals from objects a recipe can hold (e.g. NumPy
   arrays inside a `Mesh`): `tofile`, `fromfile`, `dump(s)`, `load(s)`, `save*`, `memmap`, `ctypes`, `lib`, `os`,
   `sys`, … and any attribute starting with `gi_`, `f_`, `co_`, `cr_`, `ag_`, `tb_` (frame/generator internals).
5. **Forbidden constructs** in v0.1: `class`, `global`, `nonlocal`, `async`/`await`, `yield` (generators),
   `try`/`except`, `with`, `del`, and decorators. Comprehensions and lambdas are fine.
6. **Size**: ≤ 1,500 lines. A recipe is a single file in v0.1 (helper modules: planned).
7. **Runtime limits** (`core/loader.py`): 10 s build time at the given parameters and 2,000,000 vertices per
   assembly; CHK-BUILD also builds every preset and each parameter at its extremes.

**The linter is a guard rail, not a sandbox.** Python cannot be safely sandboxed in-process. The barriers
are: (1) human review with two approvals for anything executable, (2) the linter catching mistakes and
low-effort attacks, (3) the add-on loading only recipes from signed releases by default. See the
[threat model](../security/threat-model.md).

## Determinism

- `build()` must depend only on `p` and `rng`. No clocks, no environment, no hash-ordering-dependent
  iteration (`set` iteration order is not stable across runs for strings).
- `rng` is a `mxp.recipe.Rng` (PCG64 underneath) seeded from a stable digest (BLAKE2b) of `(asset_id, major version, seed)` — never Python's
  built-in `hash()`, which is randomised per process. Sub-streams:
  `rng.child("tapa")` gives an independent, stable stream so adding randomness in one part does not change
  another part.
- **Golden test**: `tests/golden.toml` stores a geometry hash (positions rounded to 0.1 mm, topology, part
  names) for the default parameters and for listed presets. A changed hash requires a version bump according
  to the [versioning rules](../../GOVERNANCE.md#releases).

## Composition

```python
gate = asm.use("zaguan", at=(1.4, -7.1, 0.14), parent="estructura",
               params={"ancho": 2.3, "diseno": "duela"})
asm.use("herreria_ventana", name="ventana", instance=0, preset="medio_sol", at=(1.2, -4.0, 1.1))
```

`Assembly.use(asset_id, name=None, params=None, preset=None, at=(0,0,0), rot=(0,0,0), parent=None,
instance=None, seed=None)` builds an asset declared in [`[[uses]]`](asset-spec.md#composition-uses) and adds
its parts, placed in this asset's space. `preset` is applied first, then `params`. Without `seed` it is derived
from the parent's seed and the instance name, so builds stay deterministic. It returns a handle with `name`,
`root` (object name), `socket(name)` and bounds `lo` / `hi`.

## Materials

Recipes name materials from the shared catalogue (`aluminio_martillado`, `plastico_rojo`, `lamina_galvanizada`,
`concreto_aparente`, `aplanado_pintado`, …), defined once in `core/data/materials.toml` (Blender builds them as procedural node setups; a PBR bake path
for export of those is planned). Materials with a `texture` key (`ladrillo`, `block`, `aplanado`, `concreto`,
`barro`, `piedra`, `madera`) get tiling albedo and normal maps generated by `core/textures.py`, mapped at true
scale on the metre UVs and embedded in glTF exports. Use the `*_pieza` variants for individually modelled bricks
and blocks, whose joints are geometry. New materials are added to the catalogue, not inside recipes.
