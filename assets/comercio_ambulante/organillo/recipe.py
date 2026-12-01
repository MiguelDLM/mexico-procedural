# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Organillo: the hand-cranked barrel organ of the street organ grinders. An ornate wooden box with a front of
brass pipes and a painted panel, a crank on the side and four wooden wheels on a small carriage. Faces −Y with
the crank on the right side; wheels on z = 0.
"""

import math

from mxp.recipe import Assembly, Choice, Float, Int, Params, hinge, merge, prim

PARAMS = Params(
    tubos=Int(13, min=6, max=24, label=("Tubos", "Pipes")),
    giro=Float(0.0, min=0.0, max=360.0, unit="°", label=("Giro de manivela", "Crank angle")),
    acabado=Choice(
        "caoba",
        ["caoba", "oscuro", "claro"],
        label=("Acabado de la caja", "Case finish"),
        option_labels={"caoba": ("Caoba", "Mahogany"), "oscuro": ("Oscuro", "Dark"), "claro": ("Claro", "Light")},
    ),
)

BW, BD, BH = 0.62, 0.46, 0.80  # case width, depth, height
Z0 = 0.34  # case underside


def wheel(r, hubs=0.05, spokes=8):
    out = [
        prim.lathe(
            [(hubs, -0.025), (hubs + 0.012, -0.025), (hubs + 0.012, 0.025), (hubs, 0.025)], segments=10, closed=True
        )
    ]
    out.append(prim.lathe([(r - 0.035, -0.02), (r, -0.02), (r, 0.02), (r - 0.035, 0.02)], segments=20, closed=True))
    for k in range(spokes):
        a = math.pi * k / spokes
        out.append(
            prim.rod(
                [
                    (-(r - 0.02) * math.cos(a), -(r - 0.02) * math.sin(a), 0.0),
                    ((r - 0.02) * math.cos(a), (r - 0.02) * math.sin(a), 0.0),
                ],
                0.008,
                sides=5,
            )
        )
    return merge(*out)


def build(p, rng):
    asm = Assembly()
    wood = {"caoba": "madera_viga", "oscuro": "madera_cimbra", "claro": "madera_corte"}[p.acabado]
    hw = 0.5 * BW
    case = [
        prim.box(BW, BD, 0.04, center=(0.0, 0.0, Z0 + 0.02)),
        prim.box(0.03, BD, BH, center=(-hw + 0.015, 0.0, Z0 + 0.5 * BH)),
        prim.box(0.03, BD, BH, center=(hw - 0.015, 0.0, Z0 + 0.5 * BH)),
        prim.box(BW, 0.03, BH, center=(0.0, 0.5 * BD - 0.015, Z0 + 0.5 * BH)),
        prim.box(BW + 0.06, BD + 0.06, 0.04, center=(0.0, 0.0, Z0 + BH + 0.02)),  # lid
        prim.box(BW + 0.04, BD + 0.04, 0.05, center=(0.0, 0.0, Z0 + 0.065)),  # base moulding
        prim.box(BW + 0.04, BD + 0.04, 0.03, center=(0.0, 0.0, Z0 + BH - 0.015)),  # cornice
    ]
    asm.part("caja", merge(*case), wood)
    # Front panel: painted board with a lower frame and an upper pipe window
    asm.part(
        "panel",
        prim.box(BW - 0.08, 0.012, BH * 0.38, center=(0.0, -0.5 * BD + 0.006, Z0 + 0.5 * BH * 0.5 + 0.06)),
        "acero_pintado_rojo",
        parent="caja",
    )
    asm.part(
        "friso",
        merge(
            *[
                prim.box(BW - 0.04, 0.016, 0.02, center=(0.0, -0.5 * BD + 0.008, z))
                for z in (Z0 + 0.1, Z0 + 0.52, Z0 + BH * 0.5 + 0.03)
            ]
        ),
        "laton_pulido",
        parent="caja",
    )
    # Pipes: row of brass tubes of increasing length behind the upper window
    pipes = []
    n = p.tubos
    x0 = -hw + 0.07
    step = (BW - 0.14) / max(1, n - 1)
    ztop = Z0 + BH - 0.04
    zbot = Z0 + 0.58
    for k in range(n):
        h = (ztop - zbot) * (0.55 + 0.45 * abs(math.sin(math.pi * k / (n - 1)))) if n > 1 else ztop - zbot
        r = 0.016
        pipes.append(prim.tube(r, r - 0.004, h, segments=10, z0=zbot).translated(x0 + k * step, -0.5 * BD + 0.05, 0.0))
    asm.part("tubos", merge(*pipes), "laton_pulido", parent="caja")
    # Crank on the right side: handle rotates about the X axis
    hub = (hw + 0.03, 0.0, Z0 + 0.35)
    crank = merge(
        prim.cylinder(0.012, 0.08, segments=8).rotated(0.0, 90.0, 0.0),
        prim.rod([(0.08, 0.0, 0.0), (0.08, 0.0, 0.11)], 0.008, sides=6),
        prim.cylinder(0.014, 0.09, segments=8).rotated(0.0, 90.0, 0.0).translated(0.04, 0.0, 0.11),
    )
    asm.part(
        "manivela",
        crank,
        "acero_cromado",
        at=hub,
        rot=(p.giro, 0.0, 0.0),
        parent="caja",
        joint=hinge((1.0, 0.0, 0.0), -360.0, 360.0),
    )
    # Carriage: two axles, four wheels, a pulling handle at the back
    car = [
        prim.box(0.04, 0.60, 0.04, center=(-0.5 * BW + 0.08, 0.0, Z0 - 0.03)),
        prim.box(0.04, 0.60, 0.04, center=(0.5 * BW - 0.08, 0.0, Z0 - 0.03)),
        prim.rod([(-0.5 * BW - 0.06, -0.21, 0.19), (0.5 * BW + 0.06, -0.21, 0.19)], 0.012, sides=8),
        prim.rod([(-0.5 * BW - 0.06, 0.21, 0.13), (0.5 * BW + 0.06, 0.21, 0.13)], 0.012, sides=8),
        prim.rod(
            [(0.0, 0.30, Z0 - 0.02), (0.0, 0.62, Z0 + 0.10), (0.0, 0.70, Z0 + 0.10)], 0.014, sides=8, bend_radius=0.08
        ),
    ]
    asm.part("carreta", merge(*car), "madera_viga", parent="caja")
    for i, (x, y, r) in enumerate(((-1, -0.21, 0.19), (1, -0.21, 0.19), (-1, 0.21, 0.13), (1, 0.21, 0.13))):
        asm.part(
            "rueda",
            wheel(r).rotated(0.0, 90.0, 0.0),
            "madera_viga",
            at=(x * (0.5 * BW + 0.08), y, r),
            instance=i,
            parent="carreta",
            joint=hinge((1.0, 0.0, 0.0), -360.0, 360.0),
        )
    asm.socket("SOCKET_organillero", (0.0, 0.9, 0.0))
    return asm
