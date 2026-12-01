# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Carrito de helados / paletas: the push-cart with an insulated box on two big wheels, two hinged lids, a rear
tubular handle, front prop legs, a bell and an optional umbrella. Side panels are blank (no brands). Long axis
along Y, handle at +Y, front (the side the vendor faces away from) at −Y; wheels rest on z = 0.
"""

from mxp.recipe import Assembly, Bool, Choice, Float, Params, hinge, merge, prim

PARAMS = Params(
    largo=Float(1.25, min=0.90, max=1.60, unit="m", label=("Largo de la caja", "Box length")),
    ancho=Float(0.62, min=0.50, max=0.80, unit="m", label=("Ancho de la caja", "Box width")),
    tapas=Float(0.0, min=0.0, max=1.0, label=("Apertura de tapas", "Lid opening")),
    color=Choice(
        "azul",
        ["azul", "blanco", "rojo", "amarillo", "verde"],
        label=("Color de la caja", "Box colour"),
        option_labels={
            "azul": ("Azul", "Blue"),
            "blanco": ("Blanco", "White"),
            "rojo": ("Rojo", "Red"),
            "amarillo": ("Amarillo", "Yellow"),
            "verde": ("Verde", "Green"),
        },
    ),
    sombrilla=Bool(False, label=("Sombrilla", "Umbrella")),
    patas=Bool(True, label=("Patas de apoyo abajo", "Prop legs down")),
)

R = 0.27  # wheel radius
BOX_Z = 0.52  # underside of the box
BOX_H = 0.42


def build(p, rng):
    asm = Assembly()
    L, W = p.largo, p.ancho
    paint = "acero_pintado_" + p.color
    z_top = BOX_Z + BOX_H
    # Insulated box: walls, floor and ribbed rim
    shell = [
        prim.box(W, L, 0.05, center=(0.0, 0.0, BOX_Z + 0.025)),
        prim.box(0.05, L, BOX_H, center=(-0.5 * W + 0.025, 0.0, BOX_Z + 0.5 * BOX_H)),
        prim.box(0.05, L, BOX_H, center=(0.5 * W - 0.025, 0.0, BOX_Z + 0.5 * BOX_H)),
        prim.box(W, 0.05, BOX_H, center=(0.0, -0.5 * L + 0.025, BOX_Z + 0.5 * BOX_H)),
        prim.box(W, 0.05, BOX_H, center=(0.0, 0.5 * L - 0.025, BOX_Z + 0.5 * BOX_H)),
    ]
    asm.part("caja", merge(*shell), paint)
    asm.part(
        "paneles",
        merge(
            *[
                prim.box(0.006, L * 0.62, BOX_H * 0.62, center=(s * (0.5 * W + 0.003), -0.05, BOX_Z + 0.5 * BOX_H))
                for s in (-1.0, 1.0)
            ]
        ),
        "acero_pintado_blanco",
        parent="caja",
    )
    # Chassis: two side rails with axle, front legs, rear handle
    ch = [
        prim.rod(
            [
                (s * (0.5 * W - 0.06), -0.5 * L + 0.05, BOX_Z - 0.01),
                (s * (0.5 * W - 0.06), 0.5 * L - 0.05, BOX_Z - 0.01),
            ],
            0.014,
            sides=8,
        )
        for s in (-1.0, 1.0)
    ]
    ch.append(prim.rod([(-0.5 * W - 0.03, -0.05, R), (0.5 * W + 0.03, -0.05, R)], 0.016, sides=8))
    for s in (-1.0, 1.0):
        ch.append(
            prim.rod([(s * (0.5 * W - 0.06), -0.05, BOX_Z - 0.01), (s * (0.5 * W - 0.06), -0.05, R)], 0.012, sides=6)
        )
        ch.append(
            prim.rod(
                [
                    (s * (0.5 * W - 0.05), 0.5 * L - 0.02, z_top - 0.05),
                    (s * (0.5 * W + 0.02), 0.5 * L + 0.18, z_top + 0.14),
                    (s * (0.5 * W + 0.02), 0.5 * L + 0.22, z_top + 0.14),
                ],
                0.014,
                sides=8,
                bend_radius=0.05,
            )
        )
    ch.append(
        prim.rod(
            [(-0.5 * W - 0.02, 0.5 * L + 0.22, z_top + 0.14), (0.5 * W + 0.02, 0.5 * L + 0.22, z_top + 0.14)],
            0.016,
            sides=8,
        )
    )
    if p.patas:
        for s in (-1.0, 1.0):
            ch.append(
                prim.rod(
                    [
                        (s * (0.5 * W - 0.05), -0.5 * L + 0.08, BOX_Z - 0.02),
                        (s * (0.5 * W - 0.05), -0.5 * L + 0.08, 0.0),
                    ],
                    0.012,
                    sides=6,
                )
            )
    asm.part("chasis", merge(*ch), "acero_pintado_negro", parent="caja")
    # Wheels: tyre and rim, free to spin about the axle
    tire = prim.lathe([(0.17, -0.030), (R, -0.030), (R, 0.030), (0.17, 0.030)], segments=20, closed=True)
    rim = prim.lathe([(0.0, -0.020), (0.17, -0.020), (0.17, 0.020), (0.0, 0.020)], segments=16, closed=True)
    for i, s in enumerate((-1.0, 1.0)):
        at = (s * (0.5 * W + 0.06), -0.05, R)
        asm.part(
            "rueda",
            tire.rotated(0.0, 90.0, 0.0),
            "hule_negro",
            at=at,
            instance=i,
            parent="chasis",
            joint=hinge((1.0, 0.0, 0.0), -360.0, 360.0),
        )
        asm.part("rin", rim.rotated(0.0, 90.0, 0.0), "acero_cromado", at=at, instance=i, parent=f"rueda_{i + 1:02d}")
    # Two lids hinged on the rear edge of each half
    half = 0.5 * L - 0.01
    ang = -85.0 * p.tapas
    for i in range(2):
        y_front = -0.5 * L + 0.02 + i * half
        hy = y_front + half - 0.02  # hinge line at the rear of this lid
        lid = merge(
            prim.box(W - 0.02, half - 0.02, 0.04, center=(0.0, -0.5 * (half - 0.02), 0.02)),
            prim.box(W - 0.02, 0.012, 0.03, center=(0.0, -(half - 0.03), 0.055)),
            prim.box(0.14, 0.03, 0.03, center=(0.0, -0.5 * (half - 0.02), 0.06)),
        )
        asm.part(
            "tapa",
            lid,
            "acero_pintado_blanco",
            at=(0.0, hy, z_top),
            rot=(ang, 0.0, 0.0),
            instance=i,
            parent="caja",
            joint=hinge((1.0, 0.0, 0.0), -100.0, 0.0),
        )
    # Bell on the left rail
    asm.part(
        "campana",
        prim.lathe([(0.0, 0.0), (0.045, 0.0), (0.04, 0.03), (0.02, 0.05), (0.0, 0.055)], segments=12).translated(
            -0.5 * W - 0.02, 0.5 * L + 0.1, z_top + 0.14
        ),
        "laton_pulido",
        parent="chasis",
    )
    if p.sombrilla:
        pole = prim.rod([(0.5 * W - 0.1, 0.5 * L - 0.1, z_top), (0.5 * W - 0.1, 0.5 * L - 0.1, 2.15)], 0.014, sides=8)
        asm.part("mastil", pole, "acero_pintado_blanco", parent="caja")
        cx, cy, rr = 0.5 * W - 0.1, 0.5 * L - 0.1, 0.55
        canopy = prim.lathe(
            [(0.0, 2.35), (0.30 * rr, 2.31), (0.7 * rr, 2.22), (rr, 2.12), (0.96 * rr, 2.11), (0.0, 2.2)],
            segments=16,
            closed=False,
        )
        asm.part("sombrilla", canopy.translated(cx, cy, 0.0), "lona_roja", parent="mastil")
    asm.socket("SOCKET_vendedor", (0.0, 0.5 * L + 0.7, 0.0))
    return asm
