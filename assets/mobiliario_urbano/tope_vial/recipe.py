# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tope vial y boyas (NOM-034-SCT2/SEDATU-2022): Mexican parabolic speed bump,
trapezoidal speed table, and metallic road studs (boyas)."""

from mxp.recipe import Params, Float, Choice, Assembly, prim, merge

PARAMS = Params(
    tipo=Choice(
        "tope_parabolico",
        ["tope_parabolico", "reductor_trapezoidal", "boyas_metalicas"],
        label=("Tipo", "Type"),
        option_labels={
            "tope_parabolico": ("Tope parabólico", "Parabolic speed bump"),
            "reductor_trapezoidal": ("Reductor trapezoidal", "Trapezoidal speed table"),
            "boyas_metalicas": ("Línea de boyas metálicas", "Metallic road studs"),
        },
    ),
    ancho_calzada=Float(7.0, min=3.5, max=12.0, unit="m", label=("Ancho de calzada", "Roadway width")),
    altura=Float(0.09, min=0.06, max=0.12, unit="m", label=("Altura", "Height")),
)


def build(p, rng):
    asm = Assembly()
    w = p.ancho_calzada
    h = p.altura

    if p.tipo == "tope_parabolico":
        # Rounded parabolic profile along Y, extruded across X
        half_d = 0.50
        n = 8
        prof = [(-half_d + i * (2.0 * half_d / n),
                 h * (1.0 - ((-half_d + i * (2.0 * half_d / n)) / half_d) ** 2)) for i in range(n + 1)]
        mesh = prim.extrude(prof, w, z0=-0.5 * w).rotated(90.0, 0.0, 0.0).rotated(0.0, 0.0, 90.0)
        cols = [prim.box(w, 2.0 * half_d, h, center=(0.0, 0.0, 0.5 * h))]
        mat = "acero_pintado_amarillo"
    elif p.tipo == "reductor_trapezoidal":
        prof = [(-1.80, 0.0), (1.80, 0.0), (1.10, h), (-1.10, h)]
        mesh = prim.extrude(prof, w, z0=-0.5 * w).rotated(90.0, 0.0, 0.0).rotated(0.0, 0.0, 90.0)
        cols = [prim.box(w, 3.60, h, center=(0.0, 0.0, 0.5 * h))]
        mat = "concreto_aparente"
    else:
        # Row of metallic road studs (boyas 20x20x4.5 cm) every 0.35 m
        stud_h = min(0.055, max(0.038, h * 0.55))
        stud = prim.loft(
            [
                [(-0.10, -0.10, 0.0), (0.10, -0.10, 0.0), (0.10, 0.10, 0.0), (-0.10, 0.10, 0.0)],
                [(-0.07, -0.07, stud_h), (0.07, -0.07, stud_h), (0.07, 0.07, stud_h), (-0.07, 0.07, stud_h)],
            ],
            cap_start=True,
            cap_end=True,
        )
        n_studs = max(4, int(round((w - 0.30) / 0.35)))
        studs = []
        for i in range(n_studs):
            sx = -0.5 * (w - 0.40) + i * ((w - 0.40) / max(1, n_studs - 1))
            studs.append(stud.translated(sx, 0.0, 0.0))
        mesh = merge(*studs)
        cols = [prim.box(w, 0.22, stud_h, center=(0.0, 0.0, 0.5 * stud_h))]
        mat = "acero_pintado_amarillo"

    asm.part("cuerpo", mesh, mat, colliders=cols)
    return asm
