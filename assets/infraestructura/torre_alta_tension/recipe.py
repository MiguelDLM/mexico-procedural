# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Torre de alta tensión: Mexican tapered lattice steel transmission tower (115/230/400 kV)
with concrete foundation piers, X-braced body, crossarms, shield-wire peaks, and suspension
insulator strings."""

import math
from mxp.recipe import Params, Choice, Assembly, prim, merge

PARAMS = Params(
    tension=Choice(
        "230kv",
        ["115kv", "230kv", "400kv"],
        label=("Nivel de tensión", "Voltage class"),
        option_labels={
            "115kv": ("115 kV (24 m)", "115 kV (24 m)"),
            "230kv": ("230 kV (32 m)", "230 kV (32 m)"),
            "400kv": ("400 kV (40 m)", "400 kV (40 m)"),
        },
    ),
    circuitos=Choice(
        "doble",
        ["sencillo", "doble"],
        label=("Circuitos", "Circuits"),
        option_labels={"sencillo": ("Circuito sencillo", "Single circuit"), "doble": ("Doble circuito", "Double circuit")},
    ),
)

SPECS = {
    "115kv": (24.0, 2.2, 0.55, 2.8, 1.4),
    "230kv": (32.0, 3.0, 0.70, 3.8, 2.1),
    "400kv": (40.0, 4.0, 0.85, 5.0, 2.8),
}


def beam(p0, p1, w):
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    if length < 1e-6:
        return None
    mx, my, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]), 0.5 * (p0[2] + p1[2])
    pitch = -math.degrees(math.asin(max(-1.0, min(1.0, dz / length))))
    yaw = math.degrees(math.atan2(dy, dx))
    return prim.box(length, w, w).rotated(0.0, pitch, yaw).translated(mx, my, mz)


def add_crossarm(parts, ins_parts, z, half_w, arm_span, arm_h, ins_len, sides):
    """Add tapered lattice crossarm(s) at height z with hanging insulator strings."""
    for s in sides:
        x_in = s * half_w
        x_out = s * (half_w + arm_span)
        for sy in (-half_w * 0.85, half_w * 0.85):
            b_top = beam((x_in, sy, z + arm_h), (x_out, 0.0, z), 0.07)
            b_bot = beam((x_in, sy, z), (x_out, 0.0, z), 0.08)
            if b_top:
                parts.append(b_top)
            if b_bot:
                parts.append(b_bot)
        # Hanging insulator string
        ins_parts.append(prim.cylinder(0.08, ins_len, segments=8, z0=z - ins_len).translated(x_out, 0.0, 0.0))
        ins_parts.append(prim.cylinder(0.14, 0.06, segments=8, z0=z - 0.4 * ins_len).translated(x_out, 0.0, 0.0))
        ins_parts.append(prim.cylinder(0.14, 0.06, segments=8, z0=z - 0.8 * ins_len).translated(x_out, 0.0, 0.0))


def build(p, rng):
    asm = Assembly()
    h, r_bot, r_top, arm_span, ins_len = SPECS[p.tension]
    parts, cols, ins_parts = [], [], []

    z_waist = 0.25 * h
    z_cage = 0.58 * h
    z_top = h - 2.5

    def half_width(z):
        if z <= z_waist:
            t = z / z_waist
            return r_bot + (0.48 * r_bot - r_bot) * t
        t = (z - z_waist) / (z_top - z_waist)
        return 0.48 * r_bot + (r_top - 0.48 * r_bot) * t

    # Concrete foundation piers + lower collision hull
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(prim.box(0.55, 0.55, 0.50, center=(sx * r_bot, sy * r_bot, 0.25)))
    cols.append(prim.box(2.2 * r_bot, 2.2 * r_bot, z_waist, center=(0.0, 0.0, 0.5 * z_waist)))
    cols.append(prim.box(2.2 * r_top + 2.0 * arm_span, 2.2 * r_top, h - z_waist,
                         center=(0.0, 0.0, 0.5 * (z_waist + h))))

    # Lattice tower bays
    n_bays = 10
    zs = [0.40 + i * (z_top - 0.40) / n_bays for i in range(n_bays + 1)]
    for i in range(n_bays):
        z0, z1 = zs[i], zs[i + 1]
        w0, w1 = half_width(z0), half_width(z1)
        leg_t = 0.12 if i < 3 else 0.09
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                b = beam((sx * w0, sy * w0, z0), (sx * w1, sy * w1, z1), leg_t)
                if b:
                    parts.append(b)
        # X-bracing on all 4 faces
        for sy in (-1.0, 1.0):
            b1 = beam((-w0, sy * w0, z0), (w1, sy * w1, z1), 0.05)
            b2 = beam((w0, sy * w0, z0), (-w1, sy * w1, z1), 0.05)
            bh = beam((-w1, sy * w1, z1), (w1, sy * w1, z1), 0.055)
            for b in (b1, b2, bh):
                if b:
                    parts.append(b)
        for sx in (-1.0, 1.0):
            b1 = beam((sx * w0, -w0, z0), (sx * w1, w1, z1), 0.05)
            b2 = beam((sx * w0, w0, z0), (sx * w1, -w1, z1), 0.05)
            bh = beam((sx * w1, -w1, z1), (sx * w1, w1, z1), 0.055)
            for b in (b1, b2, bh):
                if b:
                    parts.append(b)

    # Shield-wire peak (pico de hilo de guarda)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b = beam((sx * r_top, sy * r_top, z_top), (0.0, 0.0, h), 0.07)
            if b:
                parts.append(b)

    # Crossarms (3 tiers for double circuit, 2 tiers staggered for single circuit)
    tiers = [z_cage, 0.5 * (z_cage + z_top), z_top - 0.4]
    if p.circuitos == "doble":
        for tz in tiers:
            add_crossarm(parts, ins_parts, tz, half_width(tz), arm_span, 1.25, ins_len, (-1.0, 1.0))
    else:
        add_crossarm(parts, ins_parts, tiers[0], half_width(tiers[0]), arm_span, 1.25, ins_len, (-1.0,))
        add_crossarm(parts, ins_parts, tiers[1], half_width(tiers[1]), arm_span, 1.25, ins_len, (1.0,))
        add_crossarm(parts, ins_parts, tiers[2], half_width(tiers[2]), arm_span, 1.25, ins_len, (-1.0,))

    asm.socket("SOCKET_guarda", (0.0, 0.0, h))
    asm.part("estructura", merge(*parts), "lamina_galvanizada", colliders=cols)
    asm.part("aisladores", merge(*ins_parts), "plastico_blanco", parent="estructura")
    return asm
