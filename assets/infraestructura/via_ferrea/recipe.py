# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Vía férrea: Mexican 1,435 mm standard-gauge railway track per NOM-050-SCT2 / AREMA
with trapezoidal crushed-stone ballast, concrete or timber sleepers, tie plates, and 115 RE rails."""

from mxp.recipe import Params, Float, Choice, Assembly, prim, merge

PARAMS = Params(
    largo=Float(12.0, min=6.0, max=24.0, unit="m", label=("Longitud del tramo", "Track segment length")),
    durmiente=Choice(
        "concreto",
        ["concreto", "madera"],
        label=("Tipo de durmiente", "Sleeper material"),
        option_labels={"concreto": ("Concreto presforzado", "Prestressed concrete"), "madera": ("Madera tratada", "Timber")},
    ),
    vias=Choice(
        "sencilla",
        ["sencilla", "doble"],
        label=("Número de vías", "Track count"),
        option_labels={"sencilla": ("Vía sencilla", "Single track"), "doble": ("Vía doble", "Double track")},
    ),
)

GAUGE = 1.435          # standard gauge between inner rail heads (m)
RAIL_HEAD_W = 0.069    # 115 RE rail head width
RAIL_CENTRE = GAUGE + RAIL_HEAD_W  # 1.504 m centre-to-centre
TRACK_SPACING = 4.20   # centre-to-centre for double track
BALLAST_H = 0.28
SLEEPER_L = 2.60
SLEEPER_W = 0.26
SLEEPER_H = 0.20


def rail_115re_profile():
    """Closed 2D 115 RE I-rail cross-section (x=lateral, y=vertical from base Z=0)."""
    return [
        (-0.070, 0.0), (0.070, 0.0), (0.070, 0.014),
        (0.011, 0.028), (0.011, 0.122),
        (0.0345, 0.134), (0.0345, 0.168),
        (-0.0345, 0.168), (-0.0345, 0.134),
        (-0.011, 0.122), (-0.011, 0.028),
        (-0.070, 0.014),
    ]


def build(p, rng):
    asm = Assembly()
    L = p.largo
    double = p.vias == "doble"
    track_xs = [-0.5 * TRACK_SPACING, 0.5 * TRACK_SPACING] if double else [0.0]

    # Ballast trapezoidal prism extruded along Y
    top_w = (TRACK_SPACING + 3.40) if double else 3.40
    bot_w = top_w + 1.20
    bal_prof = [(-0.5 * bot_w, 0.0), (0.5 * bot_w, 0.0), (0.5 * top_w, BALLAST_H), (-0.5 * top_w, BALLAST_H)]
    bal_mesh = prim.extrude(bal_prof, L, z0=-0.5 * L).rotated(90.0, 0.0, 0.0)

    n_sleepers = max(6, int(round(L / 0.60)))
    step = L / n_sleepers
    z_sl = BALLAST_H - 0.06  # sleepers embedded 6 cm in ballast
    z_rail = z_sl + SLEEPER_H + 0.015

    sleepers = []
    rails = []
    r_prof = rail_115re_profile()
    # Profile rotated so x->X, y->Z when swept along Y with up=(1,0,0)?
    # Along +Y with up=(0, 0, 1): normal(x)->+Z, binormal(y)=+Y x +Z = +X.
    # So swap (x, y) -> (y, x) so vertical height is along +Z and lateral width along +X:
    r_prof_swapped = [(y, x) for x, y in reversed(r_prof)]

    for tx in track_xs:
        for i in range(n_sleepers):
            sy = -0.5 * L + (i + 0.5) * step
            sleepers.append(prim.box(SLEEPER_L, SLEEPER_W, SLEEPER_H,
                                     center=(tx, sy, z_sl + 0.5 * SLEEPER_H)))
            for rx in (tx - 0.5 * RAIL_CENTRE, tx + 0.5 * RAIL_CENTRE):
                rails.append(prim.box(0.22, 0.24, 0.018, center=(rx, sy, z_sl + SLEEPER_H + 0.009)))
        for rx in (tx - 0.5 * RAIL_CENTRE, tx + 0.5 * RAIL_CENTRE):
            rails.append(prim.sweep([(rx, -0.5 * L, z_rail), (rx, 0.5 * L, z_rail)], r_prof_swapped, up=(0.0, 0.0, 1.0)))

    asm.part("balasto", bal_mesh, "balasto_ferreo")
    asm.part("durmientes", merge(*sleepers), "concreto_aparente" if p.durmiente == "concreto" else "acero_pintado_cafe",
             parent="balasto")
    asm.part("rieles", merge(*rails), "acero_oxidado", parent="balasto")
    return asm
