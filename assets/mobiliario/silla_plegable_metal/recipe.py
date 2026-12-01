# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Silla plegable de metal: steel folding chair of parties and events.

Three parts joined by hinges about the X axis, so it can be folded, animated and simulated:
- marco_frontal (root): inverted-U tube (front legs → backrest posts) with the backrest plate;
- marco_trasero: U-tube of the rear legs with a low crossbar, pivoting where it crosses the front frame;
- asiento: pressed-steel seat pivoting on the front frame.
``plegado`` (0 = open, 1 = folded) drives both hinges. The kinematics are approximate: both hinges rotate
linearly with ``plegado`` instead of following the real seat/rear-frame linkage."""

import math
from mxp.recipe import Params, Float, Choice, Assembly, prim, shapes, merge, hinge

PARAMS = Params(
    color=Choice("cafe", ["cafe", "gris", "negro"], label=("Color", "Colour"),
                 option_labels={"cafe": ("Café", "Brown"), "gris": ("Gris", "Grey"), "negro": ("Negro", "Black")}),
    plegado=Float(0.0, min=0.0, max=1.0, label=("Plegado", "Folded")),
)

TUBE_R = 0.011                 # 22 mm (7/8") steel tube
X_F = 0.195                    # front frame tube centres (±x)
X_R = 0.222                    # rear frame tube centres, outside the front frame
F = (-0.21, 0.0)               # front foot (y, z)
T = (0.075, 0.80)              # top of the backrest posts (y, z)
R = (0.25, 0.0)                # rear foot (y, z)
S = (-0.17, 0.43)              # top bar of the rear frame, under the seat front (y, z)
SEAT_Z = 0.455                 # seat pivot height on the front frame
SEAT_FOLD = 85.0               # degrees the seat rotates when folded


def line_y(a, b, z):
    return a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1])


def intersect(a, b, c, d):
    """Intersection of lines ab and cd in the (y, z) plane."""
    x1, y1, x2, y2, x3, y3, x4, y4 = a[0], a[1], b[0], b[1], c[0], c[1], d[0], d[1]
    den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
    return x1 + t * (x2 - x1), y1 + t * (y2 - y1)


def angle(v):
    return math.degrees(math.atan2(v[1], v[0]))


def foot_cap(x, y):
    return prim.cylinder(TUBE_R * 1.25, 0.02, 10, z0=0.0).translated(x, y, 0.0)


def front_frame():
    path = [(-X_F, F[0], F[1] + 0.01), (-X_F, T[0], T[1]), (X_F, T[0], T[1]), (X_F, F[0], F[1] + 0.01)]
    tube = prim.rod(path, TUBE_R, sides=10, bend_radius=0.05, bend_segments=5)
    # backrest plate: bowed band following the slope of the posts
    dy, dz = T[0] - F[0], T[1] - F[1]
    ln = math.hypot(dy, dz)
    up = (0.0, dy / ln, dz / ln)
    z_mid = 0.685
    y_mid = line_y(F, T, z_mid)
    n = 12
    arc = [(-X_F + 2 * X_F * i / n, y_mid + 0.012 + 0.025 * (1 - ((-1 + 2 * i / n) ** 2)), z_mid) for i in range(n + 1)]
    plate = prim.sweep(arc, shapes.rect(0.15, 0.004), up=up)
    lip_top = prim.sweep([(x, y + 0.0, z) for x, y, z in arc], shapes.rect(0.012, 0.014), up=up)
    lip_top = lip_top.translated(0.0, up[1] * 0.075, up[2] * 0.075)
    caps = [foot_cap(sx * X_F, F[0]) for sx in (-1.0, 1.0)]
    mesh = merge(tube, plate, lip_top, caps)
    cols = [prim.rod([(sx * X_F, F[0], F[1]), (sx * X_F, T[0], T[1])], TUBE_R, sides=6) for sx in (-1.0, 1.0)]
    cols.append(merge(plate, lip_top))
    return mesh, cols


def rear_frame(p):
    path = [(-X_R, R[0], R[1] + 0.01), (-X_R, S[0], S[1]), (X_R, S[0], S[1]), (X_R, R[0], R[1] + 0.01)]
    tube = prim.rod(path, TUBE_R, sides=10, bend_radius=0.04, bend_segments=5)
    zc = 0.12
    yc = line_y(R, S, zc)
    cross = prim.rod([(-X_R, yc, zc), (X_R, yc, zc)], TUBE_R * 0.8, sides=8)
    # pivot rivets that join the rear frame to the front frame
    rivets = [prim.rod([(sx * (X_F - 0.004), p[0], p[1]), (sx * (X_R + 0.016), p[0], p[1])], 0.006, sides=8)
              for sx in (-1.0, 1.0)]
    caps = [foot_cap(sx * X_R, R[0]) for sx in (-1.0, 1.0)]
    mesh = merge(tube, cross, rivets, caps)
    cols = [prim.rod([(sx * X_R, R[0], R[1]), (sx * X_R, S[0], S[1])], TUBE_R, sides=6) for sx in (-1.0, 1.0)]
    cols.append(prim.rod([(-X_R, S[0], S[1]), (X_R, S[0], S[1])], TUBE_R, sides=6))
    return mesh, cols


def seat(q):
    w = 2 * (X_F - TUBE_R - 0.004)
    y0, y1 = -0.205, 0.175
    out = shapes.offset(shapes.rounded_rect(w, y1 - y0, 0.05, 4), 0.0, (y0 + y1) / 2)
    z_top = S[1] + TUBE_R + 0.004 + 0.020
    plate = prim.extrude(out, 0.004, z0=z_top - 0.004)
    skirt = prim.sweep([(x, y, z_top) for x, y in out], [(-0.022, -0.003), (0.0, -0.003), (0.0, 0.0), (-0.022, 0.0)],
                       closed=True)
    brackets = [prim.box(0.010, 0.05, 0.035, center=(sx * (w / 2 + 0.005), q[0], q[1])) for sx in (-1.0, 1.0)]
    return merge(plate, skirt, brackets)


def build(p, rng):
    asm = Assembly()
    mat = "acero_pintado_" + p.color
    pivot = intersect(F, T, R, S)                       # where the frames cross (y, z)
    q = (line_y(F, T, SEAT_Z), SEAT_Z)                  # seat pivot on the front frame
    rear_fold = angle((F[0] - pivot[0], F[1] - pivot[1])) - angle((R[0] - pivot[0], R[1] - pivot[1]))

    # When folding, the longer rear legs swing below the front feet; a real folded chair then rests on them,
    # so lift the whole chair by that amount.
    theta = math.radians(rear_fold * p.plegado)
    ry, rz = R[0] - pivot[0], R[1] - pivot[1]
    foot_z = pivot[1] + ry * math.sin(theta) + rz * math.cos(theta)
    lift = max(0.0, -foot_z + TUBE_R * 1.25 * abs(math.sin(theta)))   # tilted foot cap edge
    pivot = (pivot[0], pivot[1] + lift)
    q = (q[0], q[1] + lift)

    front, front_cols = front_frame()
    asm.part("marco_frontal", front, mat, at=(0.0, 0.0, lift), colliders=front_cols)

    rear, rear_cols = rear_frame((pivot[0], pivot[1] - lift))
    off = (0.0, -pivot[0], -(pivot[1] - lift))
    asm.part("marco_trasero", rear.translated(*off), mat, at=(0.0, pivot[0], pivot[1]),
             rot=(rear_fold * p.plegado, 0.0, 0.0), parent="marco_frontal",
             colliders=[c.translated(*off) for c in rear_cols],
             joint=hinge((1, 0, 0), min(rear_fold, 0.0), max(rear_fold, 0.0)))

    s = seat((q[0], q[1] - lift)).translated(0.0, -q[0], -(q[1] - lift))
    asm.part("asiento", s, mat, at=(0.0, q[0], q[1]), rot=(-SEAT_FOLD * p.plegado, 0.0, 0.0), parent="marco_frontal",
             joint=hinge((1, 0, 0), -SEAT_FOLD, 0.0))
    asm.socket("SOCKET_asiento", (0.0, -0.015, S[1] + TUBE_R + 0.024 + lift))
    return asm
