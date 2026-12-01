# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Letrero de caballete (A-frame sidewalk sign): two hinged panels, folded or opened, with blank advertising
bands (no logos) or a chalk/black board. Standing on its two bottom edges at z = 0, centred on x = 0, y = 0.
"""

from mxp.recipe import Assembly, Choice, Float, Params, hinge, merge, prim

PARAMS = Params(
    estilo=Choice(
        "publicitario",
        ["publicitario", "pizarra", "lamina"],
        label=("Estilo", "Style"),
        option_labels={
            "publicitario": ("Publicitario (franjas)", "Advertising bands"),
            "pizarra": ("Pizarrón", "Chalkboard"),
            "lamina": ("Lámina rotulada", "Painted sheet"),
        },
    ),
    ancho=Float(0.60, min=0.45, max=0.90, unit="m", label=("Ancho", "Width")),
    alto=Float(0.95, min=0.70, max=1.30, unit="m", label=("Alto", "Height")),
    abierto=Float(1.0, min=0.0, max=1.0, label=("Apertura", "Opening")),
    color=Choice(
        "blanco",
        ["amarillo", "rojo", "azul", "verde", "blanco"],
        label=("Color principal", "Main colour"),
        option_labels={
            "amarillo": ("Amarillo", "Yellow"),
            "rojo": ("Rojo", "Red"),
            "azul": ("Azul", "Blue"),
            "verde": ("Verde", "Green"),
            "blanco": ("Blanco", "White"),
        },
    ),
    color_franja=Choice(
        "azul",
        ["rojo", "azul", "verde", "negro", "blanco"],
        label=("Color de franjas", "Band colour"),
        option_labels={
            "rojo": ("Rojo", "Red"),
            "azul": ("Azul", "Blue"),
            "verde": ("Verde", "Green"),
            "negro": ("Negro", "Black"),
            "blanco": ("Blanco", "White"),
        },
    ),
)

TILT = 17.0  # degrees from the vertical when fully open


def build(p, rng):
    asm = Assembly()
    W, H = p.ancho, p.alto
    ang = TILT * p.abierto
    asm.part(
        "bisagra", prim.rod([(-0.5 * W + 0.03, 0.0, H), (0.5 * W - 0.03, 0.0, H)], 0.012, sides=8), "acero_cromado"
    )
    face = "acero_pintado_negro" if p.estilo == "pizarra" else "acero_pintado_" + p.color
    frame_mat = "madera_cimbra" if p.estilo == "pizarra" else "acero_pintado_negro"
    band_mat = {"negro": "acero_pintado_negro", "blanco": "acero_pintado_blanco"}.get(
        p.color_franja, "acero_pintado_" + p.color_franja
    )
    b = 0.035
    for i in range(2):
        # Panel hangs from the ridge (local origin at the hinge line, z down); tilts about X
        frame = [
            prim.box(W, 0.025, b, center=(0.0, 0.0, -0.5 * b)),
            prim.box(W, 0.025, b, center=(0.0, 0.0, -H + 0.5 * b)),
            prim.box(b, 0.025, H, center=(-0.5 * W + 0.5 * b, 0.0, -0.5 * H)),
            prim.box(b, 0.025, H, center=(0.5 * W - 0.5 * b, 0.0, -0.5 * H)),
        ]
        # front panel (i = 0) leans towards −Y: bottom moves to −Y → rotation about X by −θ
        rot = (ang, 0.0, 0.0) if i == 1 else (-ang, 0.0, 0.0)
        lo, hi = (0.0, 25.0) if i == 1 else (-25.0, 0.0)
        asm.part(
            "marco",
            merge(*frame),
            frame_mat,
            at=(0.0, 0.0 if i == 0 else 0.03, H),
            rot=rot,
            instance=i,
            parent="bisagra",
            joint=hinge((1.0, 0.0, 0.0), lo, hi),
        )
        nm = f"marco_{i + 1:02d}"
        asm.part(
            "cara",
            prim.box(W - 2 * b, 0.012, H - 2 * b, center=(0.0, 0.0, -0.5 * H)),
            face,
            at=(0.0, 0.0 if i == 0 else 0.03, H),
            rot=rot,
            instance=i,
            parent=nm,
        )
        extras = []
        if p.estilo == "publicitario":
            extras.append(prim.box(W - 2 * b, 0.016, 0.20 * H, center=(0.0, 0.0, -b - 0.10 * H)))
            extras.append(prim.box(W - 2 * b, 0.016, 0.14 * H, center=(0.0, 0.0, -H + b + 0.07 * H)))
            extras.append(
                prim.cylinder(0.17 * W, 0.018, segments=20).rotated(90.0, 0.0, 0.0).translated(0.0, 0.0, -0.52 * H)
            )
        elif p.estilo == "pizarra":
            for k in range(4):
                extras.append(
                    prim.box(W * (0.45 + 0.1 * (k % 2)), 0.014, 0.012, center=(0.0, 0.0, -0.30 * H - 0.12 * H * k))
                )
        else:
            extras.append(prim.box(W * 0.8, 0.014, 0.10 * H, center=(0.0, 0.0, -0.28 * H)))
            extras.append(prim.box(W * 0.6, 0.014, 0.07 * H, center=(0.0, 0.0, -0.62 * H)))
        asm.part(
            "franja",
            merge(*extras),
            "senal_blanco" if p.estilo == "pizarra" else band_mat,
            at=(0.0, 0.0 if i == 0 else 0.03, H),
            rot=rot,
            instance=i,
            parent=nm,
        )
    asm.socket("SOCKET_frente", (0.0, -0.6, 0.0))
    return asm
