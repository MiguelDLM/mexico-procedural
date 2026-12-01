# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: CC-BY-4.0
"""Parametric Mexican rooftop water tank (tinaco) with ribs, plumbing and stand."""

import math

from mxp.recipe import (
    Assembly,
    Bool,
    Choice,
    Float,
    Params,
    merge,
    prim,
)

PARAMS = Params(
    capacidad=Choice(
        "1100l",
        ["450l", "750l", "1100l", "2500l"],
        label=("Capacidad", "Capacity"),
        option_labels={
            "450l": ("450 L", "450 L"),
            "750l": ("750 L", "750 L"),
            "1100l": ("1,100 L", "1,100 L"),
            "2500l": ("2,500 L", "2,500 L"),
        },
    ),
    color=Choice(
        "negro",
        ["negro", "beige", "azul"],
        label=("Color", "Color"),
        option_labels={
            "negro": ("Negro tricapa", "Black"),
            "beige": ("Beige / arena", "Beige / sand"),
            "azul": ("Azul", "Blue"),
        },
    ),
    soporte=Choice(
        "murete_cruz",
        ["ninguno", "murete_cruz", "herreria"],
        label=("Base / soporte", "Support stand"),
        option_labels={
            "ninguno": ("Sin base", "No stand"),
            "murete_cruz": ("Murete en cruz", "Cruciform masonry"),
            "herreria": ("Base de herrería", "Steel tubular stand"),
        },
    ),
    altura_base=Float(0.55, min=0.30, max=1.20, unit="m", label=("Altura de base", "Stand height")),
    con_tuberia=Bool(True, label=("Tubería y jarro de aire", "Plumbing & air vent")),
)


def tank_dimensions(cap):
    """Return (radius, total_height) in metres for standard Mexican capacities."""
    table = {
        "450l": (0.425, 0.99),
        "750l": (0.550, 1.05),
        "1100l": (0.550, 1.40),
        "2500l": (0.775, 1.65),
    }
    return table[cap]


def build(p, rng):
    """Build ribbed tinaco with optional stand and rooftop plumbing."""
    asm = Assembly()

    r, h_tank = tank_dimensions(p.capacidad)
    mat_body = {
        "negro": "plastico_negro",
        "beige": "plastico_beige",
        "azul": "plastico_azul",
    }[p.color]

    # Stand / base
    base_parts = []
    z_tank = 0.0
    if p.soporte == "murete_cruz":
        hb = p.altura_base
        pad_t = 0.08
        leg_h = hb - pad_t
        span = r * 1.95
        base_parts.append(prim.box(span, 0.14, leg_h, center=(0.0, 0.0, 0.5 * leg_h)))
        base_parts.append(prim.box(0.14, span, leg_h, center=(0.0, 0.0, 0.5 * leg_h)))
        base_parts.append(prim.cylinder(r * 1.06, pad_t, segments=20, z0=leg_h))
        base_mat = "concreto_aparente"
        z_tank = hb
    elif p.soporte == "herreria":
        hb = p.altura_base
        w_sq = r * 1.52
        hw = 0.5 * w_sq
        leg_r = 0.022
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                base_parts.append(
                    prim.box(2.0 * leg_r, 2.0 * leg_r, hb, center=(sx * hw, sy * hw, 0.5 * hb))
                )
        # Top perimeter frame + cross bars
        for sy in (-hw, hw):
            base_parts.append(prim.box(w_sq + 0.04, 0.04, 0.04, center=(0.0, sy, hb - 0.02)))
        for sx in (-hw, hw):
            base_parts.append(prim.box(0.04, w_sq + 0.04, 0.04, center=(sx, 0.0, hb - 0.02)))
        base_parts.append(prim.box(w_sq, 0.03, 0.03, center=(0.0, 0.0, hb - 0.015)))
        base_parts.append(prim.box(0.03, w_sq, 0.03, center=(0.0, 0.0, hb - 0.015)))
        # Lower horizontal tie bars
        z_tie = 0.32 * hb
        for sy in (-hw, hw):
            base_parts.append(prim.box(w_sq, 0.025, 0.025, center=(0.0, sy, z_tie)))
        for sx in (-hw, hw):
            base_parts.append(prim.box(0.025, w_sq, 0.025, center=(sx, 0.0, z_tie)))
        base_mat = "acero_pintado_negro"
        z_tank = hb
    else:
        # Small non-zero root pad so root part "base" always has valid geometry
        base_parts.append(prim.cylinder(r * 0.96, 0.015, segments=16, z0=0.0))
        base_mat = "concreto_aparente"
        z_tank = 0.015

    asm.part("base", merge(*base_parts), base_mat)

    # Ribbed tank body profile (normalized to h_tank)
    h_cyl = h_tank * 0.78
    h_sh = h_tank * 0.93
    r_neck = min(0.24, r * 0.44)
    rib_out = r * 1.035

    prof_body = [
        (0.0, 0.0),
        (r * 1.03, 0.0),
        (r * 1.03, 0.035),
        (r * 0.98, 0.055),
        (r, 0.08),
        # Lower rib
        (r, h_cyl * 0.24),
        (rib_out, h_cyl * 0.27),
        (rib_out, h_cyl * 0.31),
        (r, h_cyl * 0.34),
        # Middle rib
        (r, h_cyl * 0.50),
        (rib_out, h_cyl * 0.53),
        (rib_out, h_cyl * 0.57),
        (r, h_cyl * 0.60),
        # Upper rib
        (r, h_cyl * 0.76),
        (rib_out, h_cyl * 0.79),
        (rib_out, h_cyl * 0.83),
        (r, h_cyl * 0.86),
        # Top cylinder shoulder
        (r, h_cyl),
        (r * 0.88, h_cyl + 0.35 * (h_sh - h_cyl)),
        (r_neck * 1.12, h_sh),
        (r_neck, h_sh + 0.01),
        (r_neck, h_tank - 0.03),
        (0.0, h_tank - 0.03),
    ]
    tank_body = prim.lathe(prof_body, segments=24).translated(0.0, 0.0, z_tank)
    asm.part("cuerpo", tank_body, mat_body, parent="base")

    # Threaded lid with raised center grip
    r_lid = r_neck + 0.025
    prof_lid = [
        (0.0, h_tank - 0.05),
        (r_lid, h_tank - 0.05),
        (r_lid, h_tank + 0.01),
        (r_lid * 0.92, h_tank + 0.025),
        (r_lid * 0.55, h_tank + 0.025),
        (r_lid * 0.50, h_tank + 0.042),
        (0.0, h_tank + 0.042),
    ]
    lid_mesh = prim.lathe(prof_lid, segments=20)
    # Cross handle ribs on lid
    lid_rib1 = prim.box(r_lid * 1.1, 0.025, 0.022, center=(0.0, 0.0, h_tank + 0.035))
    lid_rib2 = prim.box(0.025, r_lid * 1.1, 0.022, center=(0.0, 0.0, h_tank + 0.035))
    asm.part(
        "tapa",
        merge(lid_mesh, lid_rib1, lid_rib2).translated(0.0, 0.0, z_tank),
        mat_body,
        parent="cuerpo",
    )

    # Plumbing: discharge tee, shutoff valve, vertical jarro de aire, and top fill pipe
    if p.con_tuberia:
        pipe_r = 0.016
        x_out = r + 0.06
        z_out = z_tank + 0.07

        pipe_parts = []
        # Bottom discharge stub + tee
        pipe_parts.append(
            prim.cylinder(pipe_r, 0.14, segments=8).rotated(0.0, 90.0, 0.0).translated(r - 0.02, 0.0, z_out)
        )
        # Vertical jarro de aire (air vent) rising above tank top
        z_vent_top = z_tank + h_tank + 0.28
        pipe_parts.append(
            prim.cylinder(pipe_r * 0.85, z_vent_top - z_out, segments=8, z0=z_out).translated(x_out + 0.05, 0.0, 0.0)
        )
        # Vent top elbow (inverted U / horizontal return)
        pipe_parts.append(
            prim.cylinder(pipe_r * 0.85, 0.07, segments=8).rotated(0.0, 90.0, 0.0).translated(x_out + 0.05, 0.0, z_vent_top)
        )
        # Horizontal bridge from stub to vent/downcomer
        pipe_parts.append(
            prim.cylinder(pipe_r, 0.06, segments=8).rotated(0.0, 90.0, 0.0).translated(x_out, 0.0, z_out)
        )
        # Downcomer pipe to roof slab
        pipe_parts.append(
            prim.cylinder(pipe_r, z_out + 0.02, segments=8, z0=0.0).translated(x_out + 0.05, 0.0, 0.0)
        )
        # Shutoff valve body + red/orange handle
        pipe_parts.append(
            prim.box(0.045, 0.045, 0.045, center=(x_out + 0.01, 0.0, z_out))
        )
        pipe_parts.append(
            prim.box(0.02, 0.09, 0.015, center=(x_out + 0.01, 0.03, z_out + 0.03))
        )
        # Top inlet pipe entering shoulder
        z_in = z_tank + h_cyl + 0.08
        pipe_parts.append(
            prim.cylinder(pipe_r * 0.85, 0.14, segments=8).rotated(0.0, 90.0, 0.0).translated(r * 0.86, 0.0, z_in)
        )
        pipe_parts.append(
            prim.cylinder(pipe_r * 0.85, z_in, segments=8, z0=0.0).translated(r * 0.86 + 0.14, 0.0, 0.0)
        )

        asm.part("tuberia", merge(*pipe_parts), "plastico_blanco", parent="cuerpo")
    else:
        plug = prim.cylinder(0.025, 0.04, segments=8).rotated(0.0, 90.0, 0.0).translated(r - 0.01, 0.0, z_tank + 0.07)
        asm.part("tuberia", plug, "plastico_blanco", parent="cuerpo")

    return asm
