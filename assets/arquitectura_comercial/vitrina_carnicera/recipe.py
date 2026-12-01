# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Vitrina carnicera: refrigerated butcher's display counter with sloped glass, trays and cuts of meat."""

from mxp.recipe import Assembly, Choice, Float, Int, Params, merge, prim, shapes

PARAMS = Params(
    largo=Float(2.50, min=1.20, max=3.80, unit="m", label=("Largo", "Length")),
    color=Choice(
        "blanco",
        ["blanco", "rojo", "negro"],
        label=("Color del mueble", "Cabinet colour"),
        option_labels={"blanco": ("Blanco", "White"), "rojo": ("Rojo", "Red"), "negro": ("Negro", "Black")},
    ),
    surtido=Int(1, min=0, max=1, label=("Con carne", "Stocked")),
)

DEPTH = 1.05


def along_x(profile, x0, x1):
    return prim.extrude(shapes.ccw(profile), x1 - x0).rotated(90.0, 0.0, 90.0).translated(x0, 0.0, 0.0)


def build(p, rng):
    """Customer side towards −Y, butcher side towards +Y."""
    asm = Assembly()
    L = p.largo
    hl, hd = 0.5 * L, 0.5 * DEPTH
    cab = [
        along_x(
            [(-hd + 0.06, 0.10), (-hd, 0.62), (-hd, 0.74), (-0.2, 0.74), (0.30, 0.80), (hd, 0.80), (hd, 0.10)], -hl, hl
        )
    ]
    for x in (-hl + 0.012, hl - 0.012):
        cab.append(
            along_x(
                [(-hd, 0.74), (-0.36, 1.22), (0.12, 1.24), (0.14, 1.18), (-0.34, 1.16), (-hd + 0.05, 0.74)],
                x - 0.012,
                x + 0.012,
            )
        )
    asm.part("mueble", merge(*cab), "acero_pintado_" + p.color)
    trim = [
        prim.box(L, 0.42, 0.012, center=(0.0, 0.31, 0.90)),  # work counter
        prim.box(L, 0.025, 0.10, center=(0.0, 0.50, 0.85)),
        prim.box(L, 0.05, 0.035, center=(0.0, -hd + 0.005, 0.70)),  # bumper rail
        prim.box(L, 0.28, 0.016, center=(0.0, -0.22, 1.24)),  # top shelf
        prim.box(L - 0.1, 0.01, 0.09, center=(0.0, -hd + 0.052, 0.14)),
    ]
    for i in range(max(2, int(L / 0.6))):
        x = -hl + (i + 0.5) * L / max(2, int(L / 0.6))
        trim.append(prim.box(L / max(2, int(L / 0.6)) - 0.03, 0.50, 0.012, center=(x, -0.20, 0.752)))  # trays
    asm.part("accesorios", merge(*trim), "acero_inoxidable", parent="mueble")
    pane = [
        along_x([(-hd + 0.004, 0.745), (-hd + 0.016, 0.745), (-0.345, 1.222), (-0.36, 1.226)], -hl + 0.025, hl - 0.025)
    ]
    asm.part("vidrio", merge(*pane), "vidrio_vitrina", parent="mueble")
    legs = [
        prim.box(0.07, 0.07, 0.10, center=(sx * (hl - 0.08), sy * (hd - 0.10), 0.05))
        for sx in (-1.0, 1.0)
        for sy in (-1.0, 1.0)
    ]
    asm.part("patas", merge(*legs), "acero_pintado_negro", parent="mueble")
    if p.surtido:
        r = rng.child("carne")
        groups = [[], []]
        x = -hl + 0.10
        while x < hl - 0.14:
            w = r.uniform(0.14, 0.26)
            kind = int(r.chance(0.3))
            for j in range(3):
                for k in range(r.integers(1, 3)):
                    s = prim.lathe([(0.0, 0.0), (0.07, 0.004), (0.08, 0.018), (0.05, 0.032), (0.0, 0.034)], segments=8)
                    s = s.scaled(r.uniform(0.6, 1.0) * w / 0.2, r.uniform(0.7, 1.0), r.uniform(0.7, 1.2))
                    s = s.rotated(0.0, 0.0, r.uniform(-40.0, 40.0))
                    y = -0.38 + j * 0.15 + r.uniform(-0.02, 0.02)
                    g = kind if k == 0 else 1 - kind if r.chance(0.2) else kind
                    groups[g].append(s.translated(x + 0.5 * w, y, 0.758 + 0.024 * k))
            x += w + 0.02
        groups[1].append(prim.box(0.05, 0.05, 0.02, center=(hl - 0.1, 0.0, 0.77)))
        groups[0].append(prim.box(0.05, 0.05, 0.02, center=(-hl + 0.1, 0.0, 0.77)))
        for k, mat in enumerate(("carne_roja", "carne_grasa")):
            asm.part("carne", merge(*groups[k]), mat, instance=k, parent="mueble")
    else:
        for k in range(2):
            asm.part(
                "carne",
                prim.box(0.05, 0.05, 0.002, center=(0.0, 0.0, 0.76)),
                "acero_inoxidable",
                instance=k,
                parent="mueble",
            )
    asm.socket("SOCKET_carnicero", (0.0, hd + 0.40, 0.0))
    return asm
