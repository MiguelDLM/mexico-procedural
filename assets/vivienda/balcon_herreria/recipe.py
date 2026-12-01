# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Balcón de herrería: a projecting balcony with a slab on corbels, a floor finish and a wrought-iron railing with
balusters, scrolls or diamonds. Attached to the wall plane y = 0 (facing −Y); centred on x = 0; the lowest
point (the corbels) is at z = 0 and the slab underside at z = 0.30.
"""

import math

from mxp.recipe import Assembly, Choice, Float, Params, merge, prim

PARAMS = Params(
    ancho=Float(1.60, min=0.80, max=4.00, unit="m", label=("Ancho", "Width")),
    vuelo=Float(0.55, min=0.30, max=1.20, unit="m", label=("Vuelo", "Projection")),
    alto=Float(1.00, min=0.90, max=1.20, unit="m", label=("Alto del barandal", "Railing height")),
    estilo=Choice(
        "volutas",
        ["liso", "volutas", "rombos"],
        label=("Estilo de barandal", "Railing style"),
        option_labels={"liso": ("Liso", "Plain"), "volutas": ("Volutas", "Scrolls"), "rombos": ("Rombos", "Diamonds")},
    ),
    piso=Choice(
        "madera",
        ["madera", "concreto", "cantera"],
        label=("Piso", "Floor"),
        option_labels={
            "madera": ("Madera", "Wood"),
            "concreto": ("Concreto", "Concrete"),
            "cantera": ("Cantera", "Cut stone"),
        },
    ),
    color=Choice(
        "negro",
        ["negro", "blanco", "verde", "cafe", "azul"],
        label=("Color de herrería", "Ironwork colour"),
        option_labels={
            "negro": ("Negro", "Black"),
            "blanco": ("Blanco", "White"),
            "verde": ("Verde", "Green"),
            "cafe": ("Café", "Brown"),
            "azul": ("Azul", "Blue"),
        },
    ),
)

SLAB = 0.14
FLIP = (0.0, 0.0, 180.0)  # built towards +Y, turned to project towards −Y
BASE = 0.30  # corbels hang below the slab; the lowest point sits at z = 0


def scroll(cx, cz, r, a0, a1, n=14):
    return [
        (
            cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)),
            cz + r * math.sin(math.radians(a0 + (a1 - a0) * k / n)),
        )
        for k in range(n + 1)
    ]


def run(pts, y):
    return [(x, y, z) for x, z in pts]


def build(p, rng):
    asm = Assembly()
    W, V, H = p.ancho, p.vuelo, p.alto
    hw = 0.5 * W
    slab = [prim.box(W, V, SLAB, center=(0.0, 0.5 * V, BASE + 0.5 * SLAB))]
    for s in (-1.0, 1.0):  # corbels under the slab
        for k in range(3):
            slab.append(
                prim.box(
                    0.10,
                    V * (0.8 - 0.25 * k),
                    0.10,
                    center=(s * (hw - 0.25), 0.5 * V * (0.8 - 0.25 * k) + 0.02, BASE - 0.05 - 0.10 * k),
                )
            )
    asm.part(
        "losa",
        merge(*slab),
        {"madera": "concreto_aparente", "concreto": "concreto_aparente", "cantera": "cantera_rosa"}[p.piso],
        rot=FLIP,
    )
    asm.part(
        "piso",
        prim.box(W - 0.04, V - 0.04, 0.025, center=(0.0, 0.5 * V, BASE + SLAB + 0.0125)),
        {"madera": "madera_cimbra", "concreto": "concreto_aparente", "cantera": "piedra_caliza"}[p.piso],
        rot=FLIP,
        parent="losa",
    )
    z0 = BASE + SLAB + 0.025
    bar = 0.014
    parts = []
    # Perimeter: front (y = V - 0.04) and both sides
    yf = V - 0.04
    path = [(-hw + 0.04, 0.04), (-hw + 0.04, yf), (hw - 0.04, yf), (hw - 0.04, 0.04)]
    # rails
    for z in (z0 + 0.06, z0 + H - 0.03):
        parts.append(prim.rod([(x, y, z) for x, y in path], 0.014, sides=8))
    parts.append(prim.rod([(x, y, z0 + H) for x, y in path], 0.022, sides=10))
    # posts at corners and midspans
    posts = [(-hw + 0.04, 0.04), (-hw + 0.04, yf), (hw - 0.04, yf), (hw - 0.04, 0.04), (0.0, yf)]
    for x, y in posts:
        parts.append(prim.box(0.04, 0.04, H, center=(x, y, z0 + 0.5 * H)))
    # infill along the front
    seg = [(-hw + 0.04, 0.0), (0.0, 0.0), (hw - 0.04, 0.0)]
    for a in range(2):
        xa, xb = seg[a][0], seg[a + 1][0]
        wd = xb - xa - 0.04
        if p.estilo == "liso":
            n = max(2, int(wd / 0.11))
            for k in range(n + 1):
                parts.append(
                    prim.rod(
                        [(xa + 0.02 + k * wd / n, yf, z0 + 0.06), (xa + 0.02 + k * wd / n, yf, z0 + H - 0.03)],
                        bar * 0.7,
                        sides=6,
                    )
                )
        elif p.estilo == "rombos":
            n = max(2, int(wd / 0.16))
            for k in range(n):
                x0 = xa + 0.02 + k * wd / n
                x1 = x0 + wd / n
                zc = z0 + 0.5 * H
                parts.append(
                    prim.rod(
                        [
                            (x0, yf, zc),
                            (0.5 * (x0 + x1), yf, z0 + 0.12),
                            (x1, yf, zc),
                            (0.5 * (x0 + x1), yf, z0 + H - 0.1),
                            (x0, yf, zc),
                        ],
                        bar * 0.7,
                        sides=6,
                    )
                )
        else:
            n = max(2, int(wd / 0.14))
            for k in range(n + 1):
                x = xa + 0.02 + k * wd / n
                parts.append(prim.rod([(x, yf, z0 + 0.06), (x, yf, z0 + H - 0.03)], bar * 0.7, sides=6))
            # paired C-scrolls in the middle band
            cols = max(1, int(wd / 0.28))
            for k in range(cols):
                cx = xa + 0.02 + (k + 0.5) * wd / cols
                r = min(0.07, 0.35 * wd / cols)
                for sgn in (-1.0, 1.0):
                    parts.append(
                        prim.rod(
                            run(
                                scroll(
                                    cx + sgn * r,
                                    z0 + 0.5 * H,
                                    r,
                                    90 + 90 * sgn,
                                    (90 + 90 * sgn) + (-300 if sgn > 0 else 300),
                                ),
                                yf + 0.004,
                            ),
                            0.006,
                            sides=5,
                        )
                    )
    # side infill: plain bars
    ns = max(2, int((V - 0.08) / 0.11))
    for s in (-1.0, 1.0):
        for k in range(1, ns):
            parts.append(
                prim.rod(
                    [
                        (s * (hw - 0.04), 0.04 + k * (V - 0.08) / ns, z0 + 0.06),
                        (s * (hw - 0.04), 0.04 + k * (V - 0.08) / ns, z0 + H - 0.03),
                    ],
                    bar * 0.7,
                    sides=6,
                )
            )
    asm.part("barandal", merge(*parts), "acero_pintado_" + p.color, rot=FLIP, parent="losa")
    asm.socket("SOCKET_puerta", (0.0, -0.05, z0))
    return asm
