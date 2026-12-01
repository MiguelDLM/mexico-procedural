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
    modelo=Choice(
        "clasico",
        ["clasico", "acostillado"],
        label=("Modelo", "Model"),
        option_labels={
            "clasico": ("Clásico liso (tricapa)", "Classic smooth (three-layer)"),
            "acostillado": ("Con costillas de refuerzo", "Ribbed"),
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
        ["ninguno", "murete_cruz", "murete_block", "base_plastica", "herreria"],
        label=("Base / soporte", "Support stand"),
        option_labels={
            "ninguno": ("Sin base", "No stand"),
            "murete_cruz": ("Murete en cruz", "Cruciform masonry"),
            "murete_block": ("Muretes de block con losa", "Block piers with slab"),
            "base_plastica": ("Base plástica de rayos", "Moulded plastic spoke base"),
            "herreria": ("Base de herrería", "Steel tubular stand"),
        },
    ),
    altura_base=Float(0.55, min=0.30, max=1.20, unit="m", label=("Altura de base", "Stand height")),
    con_tuberia=Bool(True, label=("Tubería y jarro de aire", "Plumbing & air vent")),
)


def tank_dimensions(cap):
    """Return (radius, total_height including lid) in metres for standard Mexican capacities."""
    table = {
        "450l": (0.425, 0.99),
        "750l": (0.550, 1.05),
        "1100l": (0.550, 1.40),
        "2500l": (0.775, 1.65),
    }
    return table[cap]


LID_H = 0.15


def classic_profile(r, h):
    """Smooth three-layer tank: footing band, straight wall, rounded shoulder, flat top ring, lid seat.

    Proportions measured from a 1,100 L reference (Ø1.09 × 1.41 m): wall up to 0.815 H, shoulder radius
    ≈ 0.10 m ending at 0.92 R, flat annulus to the lid seat at ≈ 0.54 R.
    """
    k = r / 0.545
    z_flat = h - LID_H
    z_sh = z_flat - 0.11 * k
    r_seat = min(0.29, r * 0.56)
    prof = [
        (0.0, 0.0),
        (r * 0.975, 0.0),
        (r * 0.99, 0.012),
        (r * 1.004, 0.03),
        (r * 1.004, 0.125),
        (r * 0.992, 0.135),
        (r, 0.15),
    ]
    prof.append((r, 0.5 * (0.15 + z_sh)))
    # Rounded shoulder: quarter ellipse from the wall to the flat top
    for i in range(7):
        a = 0.5 * math.pi * i / 6.0
        prof.append((r * 0.92 + r * 0.08 * math.cos(a), z_sh + (z_flat - z_sh) * math.sin(a)))
    prof += [
        (r_seat + 0.035, z_flat + 0.004),
        (r_seat + 0.01, z_flat + 0.012),
        (r_seat, z_flat + 0.03),
        (r_seat, z_flat + 0.05),
        (0.0, z_flat + 0.05),
    ]
    return prof, z_flat, r_seat


def ribbed_profile(r, h):
    """Older ribbed tank profile (three stiffening ribs, conical shoulder)."""
    h_cyl = h * 0.78
    h_sh = h * 0.93
    r_neck = min(0.24, r * 0.44)
    rib_out = r * 1.035
    prof = [(0.0, 0.0), (r * 1.03, 0.0), (r * 1.03, 0.035), (r * 0.98, 0.055), (r, 0.08)]
    for a, b in ((0.24, 0.34), (0.50, 0.60), (0.76, 0.86)):
        prof += [(r, h_cyl * a), (rib_out, h_cyl * (a + 0.03)), (rib_out, h_cyl * (b - 0.03)), (r, h_cyl * b)]
    prof += [
        (r, h_cyl),
        (r * 0.88, h_cyl + 0.35 * (h_sh - h_cyl)),
        (r_neck * 1.12, h_sh),
        (r_neck, h_sh + 0.01),
        (r_neck, h - 0.03),
        (0.0, h - 0.03),
    ]
    return prof, h - 0.05, r_neck - 0.025


def classic_lid(r_seat, z0):
    """Large screw lid: skirt with grip notches, domed top and raised radial lugs."""
    r_l = r_seat + 0.012
    prof = [
        (0.0, z0),
        (r_l, z0),
        (r_l, z0 + 0.035),
        (r_l - 0.018, z0 + 0.045),
        (r_l - 0.012, z0 + 0.055),
        (r_l - 0.012, z0 + 0.105),
        (r_l - 0.03, z0 + 0.125),
        (r_l * 0.55, z0 + 0.142),
        (r_l * 0.28, z0 + 0.15),
        (0.0, z0 + 0.15),
    ]
    parts = [prim.lathe(prof, segments=32)]
    # Radial lugs (grip ribs used to turn the lid by hand)
    n_lug = 8
    for i in range(n_lug):
        lug = prim.box(0.11, 0.022, 0.03, center=(r_l * 0.62, 0.0, z0 + 0.135))
        parts.append(lug.rotated(0.0, 0.0, i * 360.0 / n_lug + 22.5))
    # Skirt grip blocks
    for i in range(16):
        g = prim.box(0.02, 0.03, 0.03, center=(r_l + 0.004, 0.0, z0 + 0.075))
        parts.append(g.rotated(0.0, 0.0, i * 22.5))
    return merge(*parts)


def build_stand(p, r, rng):
    """Return (meshes, material, z_tank)."""
    parts = []
    hb = p.altura_base
    if p.soporte == "murete_cruz":
        pad_t = 0.08
        leg_h = hb - pad_t
        span = r * 1.95
        parts.append(prim.box(span, 0.14, leg_h, center=(0.0, 0.0, 0.5 * leg_h)))
        parts.append(prim.box(0.14, span, leg_h, center=(0.0, 0.0, 0.5 * leg_h)))
        parts.append(prim.cylinder(r * 1.06, pad_t, segments=24, z0=leg_h))
        return parts, "concreto_aparente", hb
    if p.soporte == "murete_block":
        # Three parallel 12 cm block piers, coursed every 20 cm, under a cast slab 1.10 R × 2.3 R
        slab_t = 0.08
        leg_h = hb - slab_t
        side = r * 2.25
        n_c = max(1, int(round(leg_h / 0.20)))
        ch = leg_h / n_c
        for x in (-0.38 * side, 0.0, 0.38 * side):
            for c in range(n_c):
                # Course of blocks with mortar joint inset (1 cm)
                parts.append(prim.box(0.12, side - 0.06, ch - 0.01, center=(x, 0.0, c * ch + 0.5 * (ch - 0.01))))
                parts.append(prim.box(0.11, side - 0.07, 0.012, center=(x, 0.0, c * ch + ch - 0.006)))
        parts.append(prim.box(side, side, slab_t, center=(0.0, 0.0, leg_h + 0.5 * slab_t)))
        return parts, "block_pieza", hb
    if p.soporte == "base_plastica":
        # Moulded ring base with radial spokes (≈ Ø 1.10 R × 0.10 m)
        hpl = 0.10
        ro = r * 1.08
        parts.append(prim.tube(ro, ro - 0.05, hpl, segments=32))
        parts.append(prim.tube(r * 0.42, r * 0.36, hpl, segments=20))
        parts.append(prim.cylinder(0.08, hpl, segments=12))
        for i in range(8):
            sp = prim.box(ro - 0.04, 0.035, hpl * 0.85, center=(0.5 * (ro - 0.04), 0.0, 0.5 * hpl * 0.85))
            parts.append(sp.rotated(0.0, 0.0, i * 45.0))
        return parts, "plastico_negro", hpl
    if p.soporte == "herreria":
        w_sq = r * 1.52
        hw = 0.5 * w_sq
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                parts.append(prim.box(0.044, 0.044, hb, center=(sx * hw, sy * hw, 0.5 * hb)))
                parts.append(prim.box(0.12, 0.12, 0.006, center=(sx * hw, sy * hw, 0.003)))
        for sy in (-hw, hw):
            parts.append(prim.box(w_sq + 0.044, 0.044, 0.044, center=(0.0, sy, hb - 0.022)))
        for sx in (-hw, hw):
            parts.append(prim.box(0.044, w_sq + 0.044, 0.044, center=(sx, 0.0, hb - 0.022)))
        for i in range(-2, 3):
            parts.append(prim.box(w_sq, 0.025, 0.04, center=(0.0, i * 0.22 * hw, hb - 0.02)))
        z_tie = 0.32 * hb
        for sy in (-hw, hw):
            parts.append(prim.box(w_sq, 0.025, 0.025, center=(0.0, sy, z_tie)))
        for sx in (-hw, hw):
            parts.append(prim.box(0.025, w_sq, 0.025, center=(sx, 0.0, z_tie)))
        return parts, "acero_pintado_negro", hb
    parts.append(prim.cylinder(r * 0.96, 0.015, segments=16, z0=0.0))
    return parts, "concreto_aparente", 0.015


def pipe(a, b, radius, seg=10):
    return prim.rod([a, b], radius, sides=seg)


def build(p, rng):
    """Build the tank, its lid, plumbing and stand."""
    asm = Assembly()
    r, h_tank = tank_dimensions(p.capacidad)
    mat_body = {"negro": "plastico_negro", "beige": "plastico_beige", "azul": "plastico_azul"}[p.color]

    base_parts, base_mat, z_tank = build_stand(p, r, rng)
    asm.part("base", merge(*base_parts), base_mat)

    if p.modelo == "clasico":
        prof, z_lid, r_seat = classic_profile(r, h_tank)
        body = prim.lathe(prof, segments=40)
        lid = classic_lid(r_seat, z_lid)
    else:
        prof, z_lid, r_seat = ribbed_profile(r, h_tank)
        body = prim.lathe(prof, segments=24)
        r_l = r_seat + 0.025
        lid = merge(
            prim.lathe(
                [
                    (0.0, z_lid),
                    (r_l, z_lid),
                    (r_l, z_lid + 0.06),
                    (r_l * 0.92, z_lid + 0.075),
                    (r_l * 0.5, z_lid + 0.075),
                    (r_l * 0.45, z_lid + 0.092),
                    (0.0, z_lid + 0.092),
                ],
                segments=20,
            ),
            prim.box(r_l * 1.1, 0.025, 0.022, center=(0.0, 0.0, z_lid + 0.085)),
            prim.box(0.025, r_l * 1.1, 0.022, center=(0.0, 0.0, z_lid + 0.085)),
        )
    asm.part("cuerpo", body.translated(0.0, 0.0, z_tank), mat_body, parent="base")
    asm.part("tapa", lid.translated(0.0, 0.0, z_tank), mat_body, parent="cuerpo")

    pr = 0.0165  # 1/2" hydraulic pipe (Ø 21 mm outside → visual 33 mm with fittings)
    z_out = z_tank + 0.075
    if p.con_tuberia:
        x0 = r * 1.004
        xs = r + 0.09
        xv = r + 0.17
        z_top = z_tank + h_tank + 0.30
        pp = []
        # Bottom outlet fitting (multiconnector): flange, hex nut, short nipple
        pp.append(prim.cylinder(0.05, 0.012, segments=12).rotated(0.0, 90.0, 0.0).translated(x0 - 0.004, 0.0, z_out))
        pp.append(prim.cylinder(0.034, 0.03, segments=6).rotated(0.0, 90.0, 0.0).translated(x0 + 0.008, 0.0, z_out))
        pp.append(pipe((x0, 0.0, z_out), (xs, 0.0, z_out), pr))
        # Ball valve body and lever handle
        pp.append(prim.cylinder(0.026, 0.06, segments=10).rotated(0.0, 90.0, 0.0).translated(xs - 0.03, 0.0, z_out))
        pp.append(prim.box(0.015, 0.015, 0.03, center=(xs, 0.0, z_out + 0.035)))
        pp.append(prim.box(0.10, 0.02, 0.008, center=(xs + 0.03, 0.0, z_out + 0.052)))
        # Tee feeding the jarro de aire and the downcomer
        pp.append(pipe((xs, 0.0, z_out), (xv, 0.0, z_out), pr))
        pp.append(prim.box(0.05, 0.045, 0.05, center=(xv, 0.0, z_out)))
        pp.append(pipe((xv, 0.0, 0.0), (xv, 0.0, z_out), pr))
        # Jarro de aire: rises above the lid and turns down (gooseneck) to keep debris out
        pp.append(
            prim.rod(
                [(xv, 0.0, z_out), (xv, 0.0, z_top), (xv - 0.10, 0.0, z_top), (xv - 0.10, 0.0, z_top - 0.08)],
                pr * 0.9,
                sides=10,
                bend_radius=0.035,
            )
        )
        # Fill line with float-valve entry through the flat top annulus
        y_in = -0.06
        z_fill = z_tank + h_tank - LID_H + 0.12
        x_in = r * 0.74
        pp.append(
            prim.rod(
                [(xv + 0.03, y_in, 0.0), (xv + 0.03, y_in, z_fill), (x_in, y_in, z_fill), (x_in, y_in, z_fill - 0.10)],
                pr * 0.9,
                sides=10,
                bend_radius=0.04,
            )
        )
        # Overflow (rebosadero) stub just under the shoulder
        z_ov = z_tank + h_tank - LID_H - 0.20
        pp.append(prim.cylinder(0.02, 0.08, segments=10).rotated(90.0, 0.0, 0.0).translated(0.0, -r + 0.01, z_ov))
        asm.part("tuberia", merge(*pp), "plastico_blanco", parent="cuerpo")
    else:
        plug = prim.cylinder(0.034, 0.03, segments=6).rotated(0.0, 90.0, 0.0).translated(r, 0.0, z_out)
        asm.part("tuberia", plug, "plastico_blanco", parent="cuerpo")

    asm.socket("SOCKET_salida", (r + 0.17, 0.0, 0.0))
    asm.socket("SOCKET_tapa", (0.0, 0.0, z_tank + z_lid))
    return asm
