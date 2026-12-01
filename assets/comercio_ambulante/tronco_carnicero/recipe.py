# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tronco de carnicero: butcher's chopping block from a tree trunk, iron hoop and cleaver."""

import math

from mxp.recipe import Assembly, Float, Int, Params, merge, prim, shapes

PARAMS = Params(
    diametro=Float(0.55, min=0.35, max=0.90, unit="m", label=("Diámetro", "Diameter")),
    altura=Float(0.80, min=0.55, max=0.95, unit="m", label=("Altura", "Height")),
    cuchillo=Int(1, min=0, max=1, label=("Hacha / cuchilla", "Cleaver")),
)


def build(p, rng):
    asm = Assembly()
    R, H = 0.5 * p.diametro, p.altura
    r = rng.child("corteza")
    n = 28
    bark = [1.0 + r.uniform(-0.06, 0.06) for _ in range(n)]
    rings = []
    for z, s in ((0.0, 1.08), (0.08, 1.0), (0.5 * H, 0.97), (H - 0.012, 1.0)):
        rings.append(
            [
                (R * s * bark[i] * math.cos(2 * math.pi * i / n), R * s * bark[i] * math.sin(2 * math.pi * i / n), z)
                for i in range(n)
            ]
        )
    trunk = [prim.loft(rings)]
    asm.part("tronco", merge(*trunk), "madera_viga")
    # Worn, slightly dished end grain
    top = prim.lathe(
        [(0.0, H - 0.030), (0.5 * R, H - 0.026), (0.92 * R, H - 0.008), (0.92 * R, H - 0.016), (0.0, H - 0.040)],
        segments=n,
        closed=True,
    )
    cap = prim.cylinder(0.92 * R, 0.014, segments=n, z0=H - 0.045)
    asm.part("cara", merge(top, cap), "madera_corte", parent="tronco")
    asm.part("aro", prim.tube(R * 1.075, R * 1.0, 0.045, segments=28, z0=H - 0.10), "acero_oxidado", parent="tronco")
    if p.cuchillo:
        blade = shapes.ccw([(-0.15, 0.0), (0.10, 0.0), (0.11, 0.10), (-0.13, 0.12), (-0.16, 0.07)])
        steel = prim.extrude(blade, 0.006).rotated(90.0, 0.0, 0.0).translated(0.0, 0.003, H - 0.035)
        asm.part(
            "cuchilla",
            steel.rotated_axis((0.0, 0.0, 1.0), 35.0, (0.0, 0.0, 0.0)),
            "acero_inoxidable",
            instance=0,
            parent="tronco",
        )
        grip = prim.rod([(0.10, 0.0, H + 0.035), (0.25, 0.0, H + 0.075)], 0.018, sides=8)
        asm.part(
            "mango",
            grip.rotated_axis((0.0, 0.0, 1.0), 35.0, (0.0, 0.0, 0.0)),
            "madera_cimbra",
            instance=0,
            parent="tronco",
        )
    asm.socket("SOCKET_corte", (0.0, 0.0, H - 0.025))
    return asm
