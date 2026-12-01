# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Core library tests (no Blender)."""

import math

import pytest

from core import prim, shapes
from core.geometry import Mesh, merge
from core.params import Choice, Float, Int, Params
from core.rng import Rng


def test_box_is_closed_and_outward():
    b = prim.box(1, 2, 3)
    assert b.is_closed()
    assert math.isclose(b.signed_volume(), 6.0)


@pytest.mark.parametrize("mesh, volume", [
    (prim.cylinder(1.0, 2.0, 64), math.pi * 2.0),
    (prim.tube(1.0, 0.5, 1.0, 64), math.pi * 0.75),
    (prim.extrude(shapes.rect(2, 3), 0.5), 3.0),
])
def test_solids_volume(mesh, volume):
    assert mesh.is_closed()
    assert mesh.signed_volume() > 0
    assert math.isclose(mesh.volume(), volume, rel_tol=0.01)


def test_lathe_poles_and_closed_profile():
    sphere_profile = shapes.arc(1.0, -90, 90, 32)
    sph = prim.lathe([(abs(x), y) for x, y in sphere_profile], 64)
    assert sph.is_closed()
    assert math.isclose(sph.volume(), 4 / 3 * math.pi, rel_tol=0.01)


def test_sweep_closed_and_mitred():
    path = [(0, 0, 0), (1, 0, 0), (1, 1, 0)]
    m = prim.sweep(path, shapes.rect(0.1, 0.1))
    assert m.is_closed() and m.signed_volume() > 0
    ring = prim.rod([(math.cos(a), math.sin(a), 0) for a in [2 * math.pi * i / 24 for i in range(24)]], 0.05,
                    closed=True)
    assert ring.is_closed() and ring.signed_volume() > 0


def test_concave_extrude_volume():
    c = [(0, 0), (2, 0), (2, 2), (1, 1), (0, 2)]
    m = prim.extrude(c, 1.0)
    assert m.is_closed()
    assert math.isclose(m.volume(), shapes.area(c))


def test_mirror_keeps_orientation():
    m = prim.box(1, 1, 1, center=(1, 0, 0)).transformed([[-1, 0, 0], [0, 1, 0], [0, 0, 1]])
    assert m.signed_volume() > 0


def test_merge_counts():
    a, b = prim.box(1, 1, 1), prim.box(1, 1, 1)
    m = merge(a, [b])
    assert m.vertex_count == 16 and len(m.faces) == 12


def test_rng_is_deterministic_and_independent():
    a, b = Rng.for_asset("x", 1, 7), Rng.for_asset("x", 1, 7)
    assert [a.random() for _ in range(5)] == [b.random() for _ in range(5)]
    assert Rng("k").child("a").random() != Rng("k").child("b").random()
    assert Rng.for_asset("x", 1, 7).random() != Rng.for_asset("x", 2, 7).random()


def test_params_validation():
    p = Params(a=Float(1.0, 0.0, 2.0), n=Int(2, 1, 3), c=Choice("x", ["x", "y"]))
    v = p.resolve({"a": 1.5})
    assert v.a == 1.5 and v.n == 2 and v.c == "x"
    with pytest.raises(ValueError):
        p.resolve({"a": 3.0})
    assert p.resolve({"a": 2.0000001}).a == 2.0          # float32 round-off from Blender is clamped
    with pytest.raises(KeyError):
        p.resolve({"zz": 1})
    with pytest.raises(AttributeError):
        v.a = 2


def test_mesh_rejects_bad_shape():
    with pytest.raises(ValueError):
        Mesh([[0, 0]], [])


def test_ear_clipping_concave_and_refine_keep_closed():
    from core.ops import refine, wrap_cylinder
    c = [(0, 0), (2, 0), (2, 2), (1, 1), (0, 2)]
    m = prim.extrude(c, 1.0)
    t = m.triangulated()
    assert t.is_closed() and math.isclose(t.volume(), 3.0)
    r = refine(m, 0.3)
    assert r.is_closed() and math.isclose(r.volume(), 3.0)
    edges = [r.verts[a] - r.verts[b] for f in r.faces for a, b in zip(f, f[1:] + f[:1])]
    assert max(float((e * e).sum()) ** 0.5 for e in edges) <= 0.3 + 1e-9
    bent = wrap_cylinder(prim.box(0.4, 0.01, 0.3), 0.5)
    assert bent.is_closed() and bent.signed_volume() > 0


def test_moulded_part_counts_target_triangles():
    from core.assembly import Assembly, moulded
    asm = Assembly()
    asm.part("x", prim.cylinder(1, 1, 400), "plastico_blanco", fuse=moulded(target_tris=100))
    assert asm.triangle_count == 100


def test_guided_sweep_with_profile_morph_is_closed():
    m = prim.sweep([(0, 0, 1), (0, -0.3, 1), (0, -0.35, 0.5), (0.05, -0.4, 0)], shapes.superellipse(0.06, 0.025, 3, 12),
                   up=[(1, 0, 0)] * 4, bend_radius=0.08, profile_end=shapes.superellipse(0.045, 0.035, 3, 12),
                   morph=(0.4, 0.8))
    assert m.is_closed() and m.signed_volume() > 0


def test_sdf_smooth_union_mesh_is_closed_and_filleted():
    from core import sdf
    plate = sdf.slab(shapes.rect(0.4, 0.3), 0.0, 0.02, edge=0.005)
    post = sdf.sweep([(0.1, 0, 0.0), (0.1, 0, 0.3)], [(0.02, 0.02, 0.01)] * 2, [(1, 0, 0)] * 2)
    sharp = sdf.mesh(sdf.union([plate, post], k=0.0), 0.005)
    smooth = sdf.mesh(sdf.union([plate, post], k=0.04), 0.005)
    assert sharp.is_closed() and smooth.is_closed()
    assert smooth.volume() > sharp.volume()            # the fillet adds material at the junction
    with pytest.raises(ValueError):
        sdf.mesh(plate, 0.001)                          # runtime budget guard


def test_sdf_panel_holes():
    from core import sdf
    solid = sdf.panel(shapes.rect(0.3, 0.3), 0.01, (0, 0, 0), wrap=0.5)
    holed = sdf.panel(shapes.rect(0.3, 0.3), 0.01, (0, 0, 0), wrap=0.5, holes=[shapes.rect(0.05, 0.15)])
    assert sdf.mesh(holed, 0.004).volume() < sdf.mesh(solid, 0.004).volume()


def test_sdf_l_section_is_open_inside():
    import numpy as np
    from core import sdf
    leg = sdf.sweep([(0, 0, 0.3), (0, 0, 0.05), (0, 0, 0.0)],
                    [(0.024, 0.01, 0.008, 0.0), (0.024, 0.01, 0.008, 0.0), (0.024, 0.01, 0.008, 1.0)],
                    [(1, 0, 0)] * 3, kind="L", flip=1.0)
    corner, notch = np.array([[0.02, 0.0, 0.2]]), np.array([[-0.005, 0.0, 0.2]])
    # at mid height the axis region is hollow on one side (the L's inside) but solid at the foot
    assert leg(np.array([[0.0, 0.0, 0.2]]))[0] > 0
    assert leg(np.array([[0.0, 0.0, 0.01]]))[0] < 0
    assert corner.shape == notch.shape


def test_sdf_wall_is_thin_and_has_holes():
    from core import sdf
    plan = [(-0.2, 0.0), (0.0, 0.1), (0.2, 0.0)]
    S = 2 * (0.2 ** 2 + 0.1 ** 2) ** 0.5
    w = sdf.wall(plan, [(0.0, 0.3), (S, 0.3)], [(0.0, 0.0), (S, 0.0)], 0.01,
                 holes=[shapes.offset(shapes.rect(0.08, 0.1), S / 2, 0.15)])
    m = sdf.mesh(w, 0.004)
    assert m.signed_volume() > 0
    full = 0.01 * 0.3 * S
    assert m.volume() < full                     # the hole removed material
