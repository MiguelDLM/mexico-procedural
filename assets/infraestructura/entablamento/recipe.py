# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Entablamento: the horizontal band that crowns a colonnade or a facade: architrave with three fasces, frieze
(with an optional blank inscription band), and a cornice with ovolo, dentils, corona and cyma. Straight (along
X, outer face towards −Y) or circular (ring of radius ``radio`` around the Z axis, outer face outwards). The
underside of the architrave is at z = 0.
"""

import math

from mxp.recipe import Assembly, Bool, Choice, Float, Params, merge, prim

PARAMS = Params(
    forma=Choice(
        "circular",
        ["recto", "circular"],
        label=("Forma", "Shape"),
        option_labels={"recto": ("Recto", "Straight"), "circular": ("Circular", "Circular")},
    ),
    largo=Float(6.0, min=1.0, max=60.0, unit="m", label=("Largo (recto)", "Length (straight)")),
    radio=Float(5.5, min=1.0, max=30.0, unit="m", label=("Radio al eje (circular)", "Radius (circular)")),
    alto=Float(0.92, min=0.30, max=2.50, unit="m", label=("Alto total", "Total height")),
    dentellones=Bool(True, label=("Dentellones", "Dentils")),
    inscripcion=Bool(True, label=("Banda de inscripción", "Inscription band")),
    piedra=Choice(
        "cantera_rosa",
        ["cantera_rosa", "piedra_caliza", "aplanado_pintado", "concreto_aparente"],
        label=("Material", "Material"),
        option_labels={
            "cantera_rosa": ("Cantera rosa", "Pink stone"),
            "piedra_caliza": ("Caliza", "Limestone"),
            "aplanado_pintado": ("Aplanado blanco", "White plaster"),
            "concreto_aparente": ("Concreto", "Concrete"),
        },
    ),
)

# Outline (offset outwards from the face of the frieze, height) for a 0.92 m entablature, from the back-bottom
BACK = -0.30
OUTLINE = [
    (BACK, 0.0),
    (0.0, 0.0),
    (0.0, 0.10),
    (0.015, 0.10),
    (0.015, 0.20),
    (0.03, 0.20),
    (0.03, 0.30),
    (0.045, 0.30),
    (0.045, 0.34),
    (0.0, 0.34),
    (0.0, 0.60),
    (0.02, 0.61),
    (0.04, 0.64),
    (0.05, 0.66),
    (0.05, 0.76),
    (0.13, 0.76),
    (0.13, 0.82),
    (0.14, 0.83),
    (0.15, 0.86),
    (0.14, 0.90),
    (0.13, 0.92),
    (BACK, 0.92),
]
BASE = 0.92


def build(p, rng):
    asm = Assembly()
    k = p.alto / BASE
    outline = [(o * k, z * k) for o, z in OUTLINE]
    circ = p.forma == "circular"
    if circ:
        R = p.radio
        body = prim.lathe([(R + o, z) for o, z in outline], segments=max(48, int(6.0 * R)), closed=True)
    else:
        half = 0.5 * p.largo
        body = prim.extrude(outline, p.largo, z0=-half).rotated(90.0, 0.0, -90.0)
    asm.part("entablamento", body, p.piedra)
    dent = []
    if p.dentellones:
        zc = 0.71 * k
        d_w, d_pitch = 0.05 * k, 0.09 * k
        if circ:
            n = int(2.0 * math.pi * R / d_pitch)
            for j in range(n):
                a = 2.0 * math.pi * j / n
                x, y = (R + 0.065 * k) * math.cos(a), (R + 0.065 * k) * math.sin(a)
                dent.append(
                    prim.box(0.035 * k, d_w, 0.09 * k, center=(0.0, 0.0, 0.0))
                    .rotated(0.0, 0.0, math.degrees(a))
                    .translated(x, y, zc)
                )
        else:
            n = int(p.largo / d_pitch)
            for j in range(n):
                x = -half + (j + 0.5) * p.largo / n
                dent.append(prim.box(d_w, 0.035 * k, 0.09 * k, center=(x, -0.065 * k, zc)))
    if dent:
        asm.part("dentellones", merge(*dent), p.piedra, parent="entablamento")
    if p.inscripcion:
        z0, z1 = 0.38 * k, 0.56 * k
        if circ:
            band = prim.lathe(
                [(R + 0.0, z0), (R + 0.012, z0), (R + 0.012, z1), (R, z1)], segments=max(48, int(6.0 * R)), closed=True
            )
        else:
            band = prim.box(p.largo * 0.9, 0.012, z1 - z0, center=(0.0, -0.006, 0.5 * (z0 + z1)))
        asm.part("inscripcion", band, "senal_blanco", parent="entablamento")
    asm.socket("SOCKET_base", (0.0, 0.0, 0.0))
    return asm
