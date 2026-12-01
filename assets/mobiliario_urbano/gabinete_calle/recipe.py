# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Gabinete de calle: the sheet-steel cabinet for telecom / fibre-optic or electrical equipment on a concrete plinth,
with two louvred doors, a hasp, and the sticker and poster clutter that covers it. The clutter comes from
``rotulos_muro`` through ``[[uses]]``. Front on the plane y = 0 facing −Y; plinth on z = 0.
"""

from mxp.recipe import Assembly, Choice, Float, Params, hinge, merge, prim

PARAMS = Params(
    ancho=Float(0.90, min=0.60, max=1.50, unit="m", label=("Ancho", "Width")),
    alto=Float(1.30, min=0.80, max=1.80, unit="m", label=("Alto", "Height")),
    fondo=Float(0.45, min=0.30, max=0.80, unit="m", label=("Fondo", "Depth")),
    abierta=Float(0.0, min=0.0, max=1.0, label=("Apertura de puertas", "Door opening")),
    pegotes=Float(0.7, min=0.0, max=1.0, label=("Calcomanías y carteles", "Stickers and posters")),
    color=Choice(
        "gris",
        ["gris", "verde", "azul", "blanco"],
        label=("Color", "Colour"),
        option_labels={
            "gris": ("Gris", "Grey"),
            "verde": ("Verde", "Green"),
            "azul": ("Azul", "Blue"),
            "blanco": ("Blanco", "White"),
        },
    ),
)

PLINTH = 0.18


def build(p, rng):
    asm = Assembly()
    W, H, D = p.ancho, p.alto, p.fondo
    hw = 0.5 * W
    paint = "acero_pintado_" + p.color
    asm.part("base", prim.box(W + 0.16, D + 0.16, PLINTH, center=(0.0, 0.5 * D, 0.5 * PLINTH)), "concreto_aparente")
    z0 = PLINTH
    shell = [
        prim.box(W, 0.02, H, center=(0.0, D - 0.01, z0 + 0.5 * H)),
        prim.box(0.02, D, H, center=(-hw + 0.01, 0.5 * D, z0 + 0.5 * H)),
        prim.box(0.02, D, H, center=(hw - 0.01, 0.5 * D, z0 + 0.5 * H)),
        prim.box(W + 0.04, D + 0.04, 0.03, center=(0.0, 0.5 * D, z0 + H + 0.015)),  # roof
        prim.box(W, D, 0.02, center=(0.0, 0.5 * D, z0 + 0.01)),
    ]
    asm.part("cuerpo", merge(*shell), paint, parent="base")
    # Doors: two leaves hinged at the sides with louvres
    dw = 0.5 * W - 0.01
    dh = H - 0.04
    ang = 100.0 * p.abierta
    for i, s in enumerate((-1.0, 1.0)):
        d = -s  # direction from the hinge to the leaf centre (hinge at the outer side)
        hx = s * (hw - 0.005)
        leaf = [
            prim.box(dw, 0.025, dh, center=(d * 0.5 * dw, -0.0125, 0.5 * dh)),
            prim.box(0.03, 0.03, 0.18, center=(d * (dw - 0.04), -0.04, 0.5 * dh)),
        ]
        for k in range(8):
            leaf.append(
                prim.box(dw - 0.14, 0.012, 0.02, center=(d * 0.5 * dw, -0.032, 0.10 * dh + k * 0.045 * dh * 0.5))
            )
        asm.part(
            "puerta",
            merge(*leaf),
            paint,
            at=(hx, 0.0, z0 + 0.02),
            rot=(0.0, 0.0, -s * ang),
            instance=i,
            parent="cuerpo",
            joint=hinge((0.0, 0.0, 1.0), -105.0 if s > 0 else 0.0, 0.0 if s > 0 else 105.0),
        )
    asm.part(
        "herrajes", prim.box(0.04, 0.03, 0.07, center=(0.0, -0.03, z0 + 0.5 * H)), "acero_cromado", parent="cuerpo"
    )
    if p.pegotes > 0.0 and p.abierta < 0.05:
        asm.use(
            "rotulos_muro",
            name="pegotes",
            at=(0.0, -0.03, z0 + 0.04),
            parent="cuerpo",
            params={"ancho": W - 0.08, "alto": H - 0.10, "densidad": p.pegotes, "estilo": "placas", "paleta": "viva"},
        )
    asm.socket("SOCKET_frente", (0.0, -0.8, 0.0))
    return asm
