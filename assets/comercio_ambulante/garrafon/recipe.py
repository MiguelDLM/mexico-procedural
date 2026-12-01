# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Garrafón de 20 L: the returnable 19–20 litre water jug (PET / polycarbonate): two wide bands at the foot, a
plain body, one band under the shoulder, a short dome and a thin 55 mm neck with flange, two hand-grip recesses
and a snap cap. Standing on its base at z = 0, centred on x = y = 0. Blank (no brand embossing or labels).

Profile measured on a published 3D model of a Mexican garrafón (0.25 m diameter, 0.433 m tall).
"""

import math

from mxp.recipe import Assembly, Choice, Params, prim

PARAMS = Params(
    material=Choice(
        "azul",
        ["azul", "claro"],
        label=("Plástico", "Plastic"),
        option_labels={"azul": ("Azulado", "Blue tint"), "claro": ("Transparente ámbar", "Clear amber")},
    ),
    tapa=Choice(
        "naranja",
        ["naranja", "azul", "blanco", "verde"],
        label=("Color de tapa", "Cap colour"),
        option_labels={
            "naranja": ("Naranja", "Orange"),
            "azul": ("Azul", "Blue"),
            "blanco": ("Blanco", "White"),
            "verde": ("Verde", "Green"),
        },
    ),
)

PROFILE = [
    (0.0, 0.0),
    (0.100, 0.0),
    (0.113, 0.006),
    (0.119, 0.012),
    (0.125, 0.040),
    (0.123, 0.048),
    (0.117, 0.055),
    (0.117, 0.080),
    (0.122, 0.090),
    (0.122, 0.110),
    (0.118, 0.125),
    (0.116, 0.135),
    (0.116, 0.265),
    (0.121, 0.278),
    (0.122, 0.300),
    (0.118, 0.312),
    (0.108, 0.324),
    (0.092, 0.332),
    (0.070, 0.337),
    (0.050, 0.342),
    (0.036, 0.352),
    (0.029, 0.362),
    (0.027, 0.372),
    (0.027, 0.400),
    (0.0325, 0.404),
    (0.0325, 0.412),
    (0.027, 0.416),
    (0.027, 0.433),
    (0.0, 0.433),
]
GRIP = (0.150, 0.255)  # hand-grip recess z-range
SEGMENTS = 24


def ring(z, r, sector):
    """One horizontal ring of the body; the grip recess pushes the ring inwards inside its angular sector."""
    pts = []
    for k in range(SEGMENTS):
        a = 2.0 * math.pi * k / SEGMENTS
        rr = r
        if sector and (abs(math.sin(a)) < 0.30 and math.cos(a) * math.cos(a) > 0.5):
            rr = r * 0.80
        pts.append((rr * math.cos(a), rr * math.sin(a), z))
    return pts


def build(p, rng):
    asm = Assembly()
    rows = []
    for r, z in PROFILE[1:-1]:
        rows.append((z, r, False))
    rows += [(GRIP[0], 0.116, True), (GRIP[1], 0.116, True)]
    rows.sort()
    rings = [ring(0.0, 0.100, False)] + [ring(z, r, s) for z, r, s in rows] + [ring(PROFILE[-1][1], 0.0, False)]
    body = prim.loft([r for r in rings[:-1]], cap_start=True, cap_end=True, wrap=True)
    asm.part("cuerpo", body, "pet_garrafon_" + p.material)
    cap = prim.lathe([(0.0, 0.0), (0.0345, 0.0), (0.0345, 0.032), (0.030, 0.036), (0.0, 0.036)], segments=14)
    asm.part("tapa", cap.translated(0.0, 0.0, 0.404), "plastico_" + p.tapa, parent="cuerpo")
    asm.socket("SOCKET_boca", (0.0, 0.0, 0.44))
    return asm
