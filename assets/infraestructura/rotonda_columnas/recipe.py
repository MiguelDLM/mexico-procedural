# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Rotonda de columnas: a circular monument with a ring of columns on a stepped platform and a circular
entablature with a blank inscription band. Columns and entablature come from ``columna`` and ``entablamento``
through ``[[uses]]``. Centred on the origin, platform on z = 0.
"""

import math

from mxp.recipe import Assembly, Bool, Choice, Float, Int, Params, merge, prim

PARAMS = Params(
    columnas=Int(16, min=6, max=32, label=("Columnas", "Columns")),
    radio=Float(5.5, min=2.5, max=14.0, unit="m", label=("Radio", "Radius")),
    alto_columna=Float(3.8, min=2.0, max=7.0, unit="m", label=("Altura de columna", "Column height")),
    orden=Choice(
        "dorico",
        ["toscano", "dorico", "jonico"],
        label=("Orden", "Order"),
        option_labels={"toscano": ("Toscano", "Tuscan"), "dorico": ("Dórico", "Doric"), "jonico": ("Jónico", "Ionic")},
    ),
    escalones=Int(3, min=1, max=5, label=("Escalones", "Steps")),
    inscripcion=Bool(True, label=("Banda de inscripción", "Inscription band")),
    dentellones=Bool(True, label=("Dentellones", "Dentils")),
    piedra=Choice(
        "cantera_rosa",
        ["cantera_rosa", "piedra_caliza", "concreto_aparente"],
        label=("Piedra", "Stone"),
        option_labels={
            "cantera_rosa": ("Cantera rosa", "Pink quarry stone"),
            "piedra_caliza": ("Caliza", "Limestone"),
            "concreto_aparente": ("Concreto", "Concrete"),
        },
    ),
)

STEP_H = 0.16
STEP_D = 0.35


def build(p, rng):
    asm = Assembly()
    R = p.radio
    n = p.columnas
    seg = max(32, 4 * n)
    steps = []
    for k in range(p.escalones):
        steps.append(prim.cylinder(R + 0.9 + (p.escalones - 1 - k) * STEP_D, STEP_H, segments=seg, z0=k * STEP_H))
    z0 = p.escalones * STEP_H
    steps.append(prim.cylinder(R + 0.9, 0.02, segments=seg, z0=z0 - 0.0))
    # Low parapet ring on the platform edge (between the steps and the columns' outside)
    asm.part("plataforma", merge(*steps), p.piedra)
    for k in range(n):
        a = 2.0 * math.pi * k / n
        asm.use(
            "columna",
            name="columna",
            instance=k,
            at=(R * math.cos(a), R * math.sin(a), z0),
            parent="plataforma",
            params={
                "orden": p.orden,
                "alto": p.alto_columna,
                "segmentos": 24,
                "acanaladuras": 16 if p.orden != "toscano" else 0,
                "plinto": False,
            },
        )
    asm.use(
        "entablamento",
        name="entablamento",
        at=(0.0, 0.0, z0 + p.alto_columna),
        parent="plataforma",
        params={
            "forma": "circular",
            "radio": R,
            "alto": min(1.1, 0.30 * p.alto_columna),
            "dentellones": p.dentellones,
            "inscripcion": p.inscripcion,
            "piedra": p.piedra,
        },
    )
    asm.socket("SOCKET_centro", (0.0, 0.0, z0))
    return asm
