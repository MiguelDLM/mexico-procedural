# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Defensa metálica (NOM-037-SCT2): galvanized steel W-beam highway guardrail with
C-channel steel posts, spacer blocks, yellow valley reflectors, and single,
double-median or flared terminal variants."""

from mxp.recipe import Params, Float, Choice, Assembly, prim, merge

PARAMS = Params(
    tipo=Choice(
        "simple",
        ["simple", "doble_camellon", "terminal_abatible"],
        label=("Configuración", "Configuration"),
        option_labels={
            "simple": ("Simple lateral", "Single roadside"),
            "doble_camellon": ("Doble (camellón central)", "Double (median)"),
            "terminal_abatible": ("Con terminal abatible", "With flared end terminal"),
        },
    ),
    largo=Float(11.43, min=3.81, max=22.86, unit="m", label=("Longitud", "Length")),
    separacion_postes=Choice(
        "1.905",
        ["1.905", "3.81"],
        label=("Separación de postes (m)", "Post spacing (m)"),
        option_labels={"1.905": ("1.905 m (Estándar)", "1.905 m (Standard)"), "3.81": ("3.81 m (Espaciado)", "3.81 m (Wide)")},
    ),
)

RAIL_Z = 0.56
POST_TOP = 0.74


def w_beam_profile():
    """Closed 2D W-beam cross-section. With up=(0, 0, 1) along +X:
    profile x -> +Z (vertical 31 cm height), profile y -> -Y (8 cm depth towards traffic)."""
    t = 0.004
    pts_front = [
        (-0.155, 0.0),
        (-0.105, 0.080),
        (-0.045, 0.080),
        (0.0, 0.015),
        (0.045, 0.080),
        (0.105, 0.080),
        (0.155, 0.0),
    ]
    pts_back = [(x, y - t) for x, y in reversed(pts_front)]
    return pts_front + pts_back


def c_post_profile(w=0.076, d=0.120, t=0.006):
    hw, hd = 0.5 * w, 0.5 * d
    return [
        (-hw, -hd), (hw, -hd), (hw, -hd + t), (-hw + t, -hd + t),
        (-hw + t, hd - t), (hw, hd - t), (hw, hd), (-hw, hd),
    ]


def build(p, rng):
    asm = Assembly()
    L = p.largo
    step = float(p.separacion_postes)
    n_posts = max(2, int(round(L / step)) + 1)
    actual_step = L / (n_posts - 1)
    parts = []
    reflectors = []

    w_prof = w_beam_profile()
    double = p.tipo == "doble_camellon"

    if p.tipo == "terminal_abatible":
        flare_l = min(3.81, 0.35 * L)
        x_start = -0.5 * L
        x_flare = x_start + flare_l
        x_end = 0.5 * L
        parts.append(prim.sweep([(x_flare, -0.14, RAIL_Z), (x_end, -0.14, RAIL_Z)], w_prof, up=(0.0, 0.0, 1.0)))
        parts.append(prim.sweep([(x_start, 0.10, 0.18), (x_flare, -0.14, RAIL_Z)], w_prof, up=(0.0, 0.0, 1.0)))
    else:
        ys = (-0.14, 0.14) if double else (-0.14,)
        for ry in ys:
            prof = w_prof if ry < 0 else [(x, -y) for x, y in reversed(w_prof)]
            parts.append(prim.sweep([(-0.5 * L, ry, RAIL_Z), (0.5 * L, ry, RAIL_Z)], prof, up=(0.0, 0.0, 1.0)))

    c_prof = c_post_profile()
    ref_prof = [(-0.045, 0.0), (0.045, 0.0), (0.025, 0.075), (-0.025, 0.075)]
    ref_base = prim.extrude(ref_prof, 0.015, z0=-0.0075).rotated(90.0, 0.0, 0.0)

    for i in range(n_posts):
        px = -0.5 * L + i * actual_step
        if p.tipo == "terminal_abatible" and px < -0.5 * L + min(3.81, 0.35 * L):
            t = (px - (-0.5 * L)) / max(0.1, min(3.81, 0.35 * L))
            py = 0.10 + t * (-0.14 - 0.10) + 0.09
            pz_top = 0.28 + t * (POST_TOP - 0.28)
            rz = 0.18 + t * (RAIL_Z - 0.18)
            ry_ref = 0.10 + t * (-0.14 - 0.10) - 0.02
        else:
            py = 0.0 if double else -0.02
            pz_top = POST_TOP
            rz = RAIL_Z
            ry_ref = -0.16

        parts.append(prim.extrude(c_prof, pz_top, z0=0.0).translated(px, py, 0.0))
        if double:
            for sy in (-0.09, 0.09):
                parts.append(prim.box(0.08, 0.10, 0.28, center=(px, sy, RAIL_Z)))
                reflectors.append(ref_base.translated(px, 0.16 if sy > 0 else -0.16, RAIL_Z))
        else:
            parts.append(prim.box(0.08, 0.10, 0.28, center=(px, py - 0.07, rz)))
            reflectors.append(ref_base.translated(px, ry_ref, rz))

    asm.part("defensa", merge(*parts), "lamina_galvanizada")
    asm.part("reflejante", merge(*reflectors), "acero_pintado_amarillo", parent="defensa")
    return asm
