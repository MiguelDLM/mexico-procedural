# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Cazo de carnitas: hammered copper cauldron on a steel burner stand, optionally full of frying pork."""

import math

from mxp.recipe import Assembly, Choice, Float, Int, Params, merge, prim

PARAMS = Params(
    diametro=Float(0.80, min=0.45, max=1.20, unit="m", label=("Diámetro de boca", "Rim diameter")),
    altura_base=Float(0.60, min=0.30, max=0.80, unit="m", label=("Altura de la base", "Stand height")),
    material_cazo=Choice(
        "cobre",
        ["cobre", "inoxidable"],
        label=("Material del cazo", "Pot material"),
        option_labels={"cobre": ("Cobre martillado", "Hammered copper"), "inoxidable": ("Acero inoxidable", "Steel")},
    ),
    lleno=Int(1, min=0, max=1, label=("Con carnitas", "Filled")),
    trozos=Int(60, min=10, max=120, label=("Trozos visibles", "Visible chunks")),
)


def build(p, rng):
    asm = Assembly()
    R = 0.5 * p.diametro
    hb = p.altura_base
    depth = 0.42 * R
    # Stand: open drum with a fire door at the front and three vent holes left as gaps in the top ring
    rb = 0.74 * R
    n = 24
    stand = []
    for i in range(n):
        a0, a1 = 2.0 * math.pi * i / n, 2.0 * math.pi * (i + 1) / n
        front = abs(0.5 * (a0 + a1) - 1.5 * math.pi) < 0.55
        z0 = 0.55 * hb if front else 0.02
        ring = [
            (rb * math.cos(a0), rb * math.sin(a0)),
            (rb * math.cos(a1), rb * math.sin(a1)),
            ((rb - 0.008) * math.cos(a1), (rb - 0.008) * math.sin(a1)),
            ((rb - 0.008) * math.cos(a0), (rb - 0.008) * math.sin(a0)),
        ]
        stand.append(prim.extrude(ring, hb - z0, z0=z0))
    stand.append(prim.tube(rb + 0.012, rb - 0.016, 0.025, segments=24, z0=0.0))
    stand.append(prim.tube(rb + 0.012, rb - 0.016, 0.025, segments=24, z0=hb - 0.025))
    stand.append(prim.cylinder(0.16 * R, 0.04, segments=12, z0=0.10))  # burner head
    stand.append(prim.rod([(0.0, -0.16 * R, 0.12), (0.0, -rb - 0.14, 0.12)], 0.014, sides=6))  # gas pipe
    asm.part("base", merge(*stand), "acero_pintado_negro")

    z0 = hb - 0.55 * depth
    outer = [(0.0, z0), (0.42 * R, z0 + 0.03 * depth), (0.72 * R, z0 + 0.30 * depth), (R, z0 + depth)]
    rim = [(R + 0.022, z0 + depth + 0.004), (R + 0.018, z0 + depth + 0.020), (R - 0.006, z0 + depth + 0.012)]
    inner = [(0.71 * R, z0 + 0.34 * depth), (0.41 * R, z0 + 0.03 * depth + 0.012), (0.0, z0 + 0.012)]
    pot = [prim.lathe(outer + rim + inner, segments=32)]
    for s in (-1.0, 1.0):
        x = s * (R + 0.01)
        z = z0 + depth - 0.01
        pot.append(
            prim.rod(
                [(x, -0.09, z), (x + s * 0.085, -0.07, z + 0.015), (x + s * 0.085, 0.07, z + 0.015), (x, 0.09, z)],
                0.011,
                sides=8,
                bend_radius=0.03,
            )
        )
    asm.part(
        "cazo", merge(*pot), "cobre_martillado" if p.material_cazo == "cobre" else "acero_inoxidable", parent="base"
    )

    if p.lleno:
        z_fat = z0 + 0.74 * depth
        r_fat = 0.885 * R
        fat = prim.cylinder(r_fat, 0.012, segments=32, z0=z_fat - 0.012)
        r = rng.child("carnitas")
        chunks = []
        for _ in range(p.trozos):
            a, d = r.uniform(0.0, 2.0 * math.pi), math.sqrt(r.random()) * (r_fat - 0.07)
            s = r.uniform(0.035, 0.085)
            c = prim.lathe(
                [(0.0, -0.4 * s), (0.45 * s, -0.25 * s), (0.5 * s, 0.1 * s), (0.28 * s, 0.38 * s), (0.0, 0.42 * s)],
                segments=6,
            )
            c = c.scaled(r.uniform(0.8, 1.5), r.uniform(0.7, 1.1), r.uniform(0.7, 1.0))
            c = c.rotated(r.uniform(-30.0, 30.0), r.uniform(-30.0, 30.0), r.uniform(0.0, 360.0))
            lift = 0.05 * (1.0 - d / r_fat)
            chunks.append(c.translated(d * math.cos(a), d * math.sin(a), z_fat + r.uniform(-0.008, 0.01) + lift))
        # Wooden-handled paddle resting on the rim
        paddle = prim.rod([(0.15 * R, 0.1 * R, z_fat + 0.02), (R + 0.28, 0.45 * R, z0 + depth + 0.12)], 0.016, sides=8)
        asm.part("contenido", fat, "manteca_caliente", instance=0, parent="cazo")
        asm.part("carne", merge(*chunks), "carne_dorada", instance=0, parent="cazo")
        asm.part("pala", paddle, "madera_viga", instance=0, parent="cazo")
    asm.socket("SOCKET_cazo", (0.0, 0.0, z0 + depth))
    return asm
