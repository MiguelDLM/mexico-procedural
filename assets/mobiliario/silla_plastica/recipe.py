# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Silla de plástico: classic Mexican monobloc chair (fiestas, fondas, patios, renta de mobiliario).

Modelled as a single injection-moulded polypropylene shell via signed-distance shapes with smooth
organic fillets (sdf.wall + sdf.slab + sdf.sweep + sdf.union) so armrests flow continuously from
the backrest down into the front legs, and backrest slots are cut directly into the curved shell."""

import math
from mxp.recipe import Params, Float, Int, Bool, Choice, Assembly, sdf, shapes, moulded

COLORS = ["blanco", "rojo", "azul", "verde", "amarillo", "naranja", "negro"]
COLOR_LABELS = {
    "blanco": ("Blanco", "White"),
    "rojo": ("Rojo", "Red"),
    "azul": ("Azul", "Blue"),
    "verde": ("Verde", "Green"),
    "amarillo": ("Amarillo", "Yellow"),
    "naranja": ("Naranja", "Orange"),
    "negro": ("Negro", "Black"),
}

PARAMS = Params(
    color=Choice("blanco", COLORS, label=("Color", "Colour"), option_labels=COLOR_LABELS),
    brazos=Bool(True, label=("Con brazos", "With arms")),
    n_ranuras=Int(3, min=2, max=6, label=("Ranuras del respaldo", "Backrest slots")),
    altura_asiento=Float(0.44, min=0.42, max=0.47, unit="m", label=("Altura del asiento", "Seat height")),
    inclinacion=Float(
        14.0,
        min=6.0,
        max=20.0,
        unit="deg",
        label=("Inclinación del respaldo (°)", "Backrest recline (°)"),
    ),
)

CELL = 0.0042           # fine surface-nets grid (>3 cells across wall thickness -> smooth edges)
T = 0.013               # wall thickness
HALF_W = 0.235          # side walls (x) at seat level
BACK_Y = 0.225          # back wall (y) at seat level, centre
FRONT_Y = -0.195        # front ends of the side walls
SIDE_STRAIGHT = 0.16    # side walls are straight up to this y, then curve into the back
BACK_H = 0.43           # backrest top above the seat
ARM_H = 0.215           # armrest above the seat
POST_W = 0.05           # width (along the wall) of the front posts / legs
FOOT_Z = T / 2 + 0.003
K_SEAT = 0.015          # smooth organic fillet radii
K_LEGS = 0.014


def plan_curve(arms=True):
    """U-shaped plan: left front -> back (superellipse) -> right front."""
    y_start = FRONT_Y if arms else 0.06
    pts = [(-HALF_W, y_start + i * (SIDE_STRAIGHT - y_start) / 6) for i in range(6)]
    n = 24
    for i in range(n + 1):
        phi = -math.pi / 2 + math.pi * i / n
        sx, cy = math.sin(phi), math.cos(phi)
        x = HALF_W * math.copysign(abs(sx) ** (2 / 3.2), sx)
        y = SIDE_STRAIGHT + (BACK_Y - SIDE_STRAIGHT) * abs(cy) ** (2 / 3.2)
        pts.append((x, y))
    pts += [(HALF_W, SIDE_STRAIGHT - i * (SIDE_STRAIGHT - y_start) / 6) for i in range(1, 7)]
    return pts


def arc_lengths(pts):
    s = [0.0]
    for a, b in zip(pts[:-1], pts[1:]):
        s.append(s[-1] + math.dist(a, b))
    return s


def top_profile(S, s_back0, sh, arms):
    """Unrolled top edge (s, z), mirrored about the backrest centre."""
    arm_z = sh + (ARM_H if arms else 0.008)
    back_z = sh + BACK_H
    half = S / 2
    rise0 = (s_back0 + 0.02) if arms else 0.02
    rise1 = half * (0.72 if arms else 0.55)
    r = 0.075 if arms else 0.0
    left = [(0.0, FOOT_Z if arms else sh - 0.004)]
    if arms:
        left.append((0.0, arm_z - r))
        left += [(r - r * math.cos(math.radians(a)), arm_z - r + r * math.sin(math.radians(a)))
                 for a in range(18, 90, 18)]
    n = 16
    for i in range(n + 1):
        s = r + (half - r) * i / n
        u = min(1.0, max(0.0, (s - rise0) / max(1e-5, rise1 - rise0)))
        u = u * u * u * (u * (6 * u - 15) + 10)
        arch = 0.032 * (1 - ((half - s) / max(1e-5, half - rise0)) ** 2) if s > rise0 else 0.0
        left.append((s, arm_z + (back_z - arm_z) * u + max(arch, 0.0)))
    right = [(S - s, z) for s, z in reversed(left[:-1])]
    return left + right


def bottom_profile(S, base, arms):
    """Unrolled bottom edge (s, z), left -> right."""
    if not arms:
        return [(0.0, base - 0.012), (S, base - 0.012)]
    r = 0.045
    left = [(0.0, FOOT_Z), (POST_W * 0.8, FOOT_Z), (POST_W * 1.15, base - r)]
    left += [(POST_W * 1.15 + r - r * math.cos(math.radians(a)), base - r + r * math.sin(math.radians(a)))
             for a in range(15, 91, 15)]
    right = [(S - s, z) for s, z in reversed(left)]
    return left + right


def holes(S, s_back0, sh, n, arms):
    out = []
    if arms:
        lo, hi = POST_W + 0.01, s_back0 + 0.10
        h = ARM_H - 0.075
        win = shapes.offset(shapes.rounded_rect(hi - lo, h, 0.045, 6), (lo + hi) / 2, sh + 0.025 + h / 2)
        out.append(win)
        out.append([(S - s, z) for s, z in reversed(win)])
    slot_w, gap = 0.030, 0.038
    v0, v1 = sh + 0.095, sh + BACK_H - 0.075
    span = n * slot_w + (n - 1) * gap
    for i in range(n):
        c = S / 2 - span / 2 + slot_w / 2 + i * (slot_w + gap)
        out.append(shapes.offset(shapes.rounded_rect(slot_w, v1 - v0, slot_w / 2 - 0.0005, 6), c, (v0 + v1) / 2))
    return out


def flange(S, s_back0, arms):
    """Top edge widened into a flat armrest along the sides, a rolled rim on the backrest."""
    side = 0.048 if arms else 0.018
    return [(0.0, side), (s_back0 - 0.02, side), (s_back0 + 0.12, 0.022), (S / 2, 0.020),
            (S - s_back0 - 0.12, 0.022), (S - s_back0 + 0.02, side), (S, side)]


def u_leg(top, foot, sx, hs=0.022):
    """U-channel leg, open towards the chair's inside, with a closed, slightly wider foot."""
    frac = 0.045 / (top[2] - foot[2])
    pre = tuple(foot[i] + (top[i] - foot[i]) * frac for i in range(3))
    sec = [(hs * 1.1, T, 0.006, 0.0), (hs * 0.9, T, 0.006, 0.0), (hs * 0.95, T, 0.006, 1.0)]
    g = (sx, 0.0, 0.0)
    return sdf.sweep([top, pre, foot], sec, [g, g, g], kind="U")


def build(p, rng):
    asm = Assembly()
    sh = p.altura_asiento
    plan = plan_curve(p.brazos)
    s = arc_lengths(plan)
    S, s_back0 = s[-1], s[5]
    base = sh - 0.012
    z_leg_top = base - 0.012  # strictly below the seat top surface so legs never poke through

    shell = sdf.wall(
        plan,
        top_profile(S, s_back0, sh, p.brazos),
        bottom_profile(S, base, p.brazos),
        T,
        base_z=base,
        holes=holes(S, s_back0, sh, p.n_ranuras, p.brazos),
        flange=flange(S, s_back0, p.brazos),
        recline=p.inclinacion,
        recline_y0=SIDE_STRAIGHT - 0.12,
        recline_y=BACK_Y - 0.02,
        side_lean=0.06,
        splay=0.06,
        splay_front=0.10 if p.brazos else 0.0,
    )

    y0, y1 = FRONT_Y - 0.01, BACK_Y
    seat = sdf.slab(
        None,
        sh - 0.015,
        sh,
        edge=0.007,
        dish=0.010,
        rect=(0.0, (y0 + y1) / 2, HALF_W, (y1 - y0) / 2, 0.10),
    )
    body = sdf.union([shell, seat], K_SEAT)

    legs = []
    for sx in (-1.0, 1.0):
        rx, ry = sx * (HALF_W - 0.045), SIDE_STRAIGHT + 0.01
        legs.append(u_leg((rx, ry, z_leg_top), (sx * 0.25, ry + 0.095, 0.009), sx))
        if not p.brazos:
            fx, fy = sx * (HALF_W - 0.045), FRONT_Y + 0.035
            legs.append(u_leg((fx, fy, z_leg_top), (sx * 0.25, fy - 0.065, 0.009), sx))
    body = sdf.union([body] + legs, K_LEGS)

    chair = sdf.mesh(body, CELL)
    pieces = sdf.partition(chair, [seat, shell] + legs)
    asm.part(
        "silla",
        chair,
        "plastico_" + p.color,
        colliders=pieces,
        fuse=moulded(voxel=0.0, fillet=0.0, target_tris=5000),
    )
    asm.socket("SOCKET_asiento", (0.0, 0.0, sh))
    return asm
