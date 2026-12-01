# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Silla confidente (tête-à-tête, "love seat" S): a garden seat of two opposite seats joined in an S, each with a
curved balustrade back and a turned pedestal, in cast concrete, wrought iron or wood. Both seats along X;
the first faces −Y, the second +Y; standing on z = 0.
"""

import math

from mxp.recipe import Assembly, Choice, Float, Int, Params, merge, prim

PARAMS = Params(
    material=Choice(
        "concreto",
        ["concreto", "hierro", "madera"],
        label=("Material", "Material"),
        option_labels={
            "concreto": ("Concreto colado", "Cast concrete"),
            "hierro": ("Hierro forjado", "Wrought iron"),
            "madera": ("Madera", "Wood"),
        },
    ),
    radio=Float(0.28, min=0.22, max=0.36, unit="m", label=("Radio de cada asiento", "Seat radius")),
    balaustres=Int(9, min=4, max=14, label=("Balaustres por respaldo", "Balusters per back")),
    alto_asiento=Float(0.44, min=0.38, max=0.50, unit="m", label=("Altura del asiento", "Seat height")),
)


def arc_pts(cx, cy, r, a0, a1, z, n=24):
    return [
        (
            cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)),
            cy + r * math.sin(math.radians(a0 + (a1 - a0) * k / n)),
            z,
        )
        for k in range(n + 1)
    ]


def s_path(d, a_start, b_end, z, n=24):
    """The S-shaped centre line of the armrest: round seat A (centre −d) clockwise to the tangent point at the origin,
    then round seat B (centre +d) counter-clockwise. Both circles have radius d and are tangent at the origin, so the
    rail is one continuous curve joining the two seats."""
    a = arc_pts(-d, 0.0, d, a_start, 0.0, z, n)  # clockwise (decreasing angle) ends at (0, 0)
    b = arc_pts(d, 0.0, d, 180.0, b_end, z, n)  # counter-clockwise starts at (0, 0)
    return a + b[1:]


def build(p, rng):
    asm = Assembly()
    mat = {"concreto": "concreto_aparente", "hierro": "acero_pintado_negro", "madera": "madera_cimbra"}[p.material]
    d = p.radio * 0.92  # radius of the rail circles; the seats are a little larger so that they overlap and merge
    R = p.radio
    H = p.alto_asiento
    back = 0.40
    # One figure-eight seat slab (two overlapping discs with a rounded edge) over a lower apron
    seat = []
    for s in (-1.0, 1.0):
        seat.append(
            prim.lathe(
                [(0.0, H - 0.07), (R - 0.03, H - 0.07), (R, H - 0.055), (R, H - 0.02), (R - 0.02, H), (0.0, H)],
                segments=36,
            ).translated(s * d, 0.0, 0.0)
        )
        seat.append(
            prim.lathe(
                [(0.0, H - 0.12), (R - 0.06, H - 0.12), (R - 0.03, H - 0.07), (0.0, H - 0.07)], segments=36
            ).translated(s * d, 0.0, 0.0)
        )
    asm.part("asientos", merge(*seat), mat)
    # Continuous S rail: armrest at the top, a lower rail, balusters all along the curve, end finials
    top = s_path(d, 250.0, 430.0, H + back)
    low = s_path(d, 250.0, 430.0, H + 0.05)
    rails = [prim.rod(top, 0.028, sides=10), prim.rod(low, 0.018, sides=8)]
    # balusters evenly spaced along the path length
    seg = []
    total = 0.0
    for q0, q1 in zip(low, low[1:]):
        length = math.hypot(q1[0] - q0[0], q1[1] - q0[1])
        seg.append((total, length, q0, q1))
        total += length
    n = p.balaustres * 2
    bal = []
    for k in range(n + 1):
        target = total * k / n
        for start, length, q0, q1 in seg:
            if target <= start + length + 1e-9:
                t = (target - start) / length if length else 0.0
                x, y = q0[0] + (q1[0] - q0[0]) * t, q0[1] + (q1[1] - q0[1]) * t
                break
        bal.append(
            prim.lathe(
                [
                    (0.0, H + 0.05),
                    (0.016, H + 0.055),
                    (0.011, H + 0.10),
                    (0.021, H + 0.17),
                    (0.011, H + 0.24),
                    (0.017, H + 0.31),
                    (0.011, H + back - 0.03),
                    (0.0, H + back - 0.03),
                ],
                segments=8,
            ).translated(x, y, 0.0)
        )
    # Central post at the tangent point where the two backs meet, with a turned finial
    post = prim.lathe(
        [
            (0.0, H - 0.02),
            (0.035, H - 0.02),
            (0.03, H + 0.05),
            (0.04, H + 0.2),
            (0.03, H + back - 0.02),
            (0.045, H + back),
            (0.03, H + back + 0.04),
            (0.0, H + back + 0.07),
        ],
        segments=12,
    )
    asm.part("respaldos", merge(*rails, *bal, post), mat, parent="asientos")
    ped = []
    for s in (-1.0, 1.0):
        ped.append(
            prim.lathe(
                [
                    (0.0, 0.0),
                    (0.17, 0.0),
                    (0.17, 0.05),
                    (0.12, 0.09),
                    (0.09, 0.14),
                    (0.14, 0.20),
                    (0.07, 0.28),
                    (0.07, H - 0.16),
                    (0.14, H - 0.13),
                    (0.18, H - 0.12),
                    (0.0, H - 0.12),
                ],
                segments=20,
            ).translated(s * d, 0.0, 0.0)
        )
    asm.part("pedestales", merge(*ped), mat, parent="asientos")
    asm.socket("SOCKET_a", (-d, -0.05, H))
    asm.socket("SOCKET_b", (d, 0.05, H))
    return asm
