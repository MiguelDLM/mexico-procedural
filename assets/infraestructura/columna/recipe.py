# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Columna: the column orders found in Mexican colonial and republican architecture: tuscan, doric, ionic,
salomonic (twisted) and the baroque estípite. Plinth, moulded base, shaft (entasis, flutes or spiral twist) and a
capital with its abacus. Standing on z = 0, centred on x = y = 0; ``alto`` is the full height including base and
capital. Proportions follow the classical modules (shaft diameter D: tuscan 7 D, doric 8 D, ionic 9 D).
"""

import math

from mxp.recipe import Assembly, Bool, Choice, Float, Int, Params, merge, prim

PARAMS = Params(
    orden=Choice(
        "toscano",
        ["toscano", "dorico", "jonico", "salomonico", "estipite"],
        label=("Orden", "Order"),
        option_labels={
            "toscano": ("Toscano", "Tuscan"),
            "dorico": ("Dórico", "Doric"),
            "jonico": ("Jónico", "Ionic"),
            "salomonico": ("Salomónico", "Solomonic"),
            "estipite": ("Estípite barroco", "Baroque estipite"),
        },
    ),
    alto=Float(
        3.60,
        min=1.0,
        max=9.0,
        unit="m",
        label=("Altura total", "Total height"),
    ),
    diametro=Float(
        0.0,
        min=0.0,
        max=1.5,
        unit="m",
        label=("Diámetro del fuste (0 = por proporción)", "Shaft diameter (0 = by proportion)"),
    ),
    acanaladuras=Int(20, min=0, max=24, label=("Acanaladuras (0 = liso)", "Flutes (0 = plain)")),
    plinto=Bool(True, label=("Plinto cuadrado", "Square plinth")),
    segmentos=Int(48, min=16, max=96, label=("Segmentos", "Segments")),
)


def lathe_pts(profile, seg):
    return prim.lathe(profile, segments=seg)


def shaft(rb, rt, z0, z1, flutes, twist_turns, seg, lobes=0):
    """Loft of rings from z0 to z1: entasis (max swell at a third of the height), flutes or spiral lobes."""
    rings = []
    n = 14 if not twist_turns else 56
    ns = seg if not flutes else max(seg, 4 * flutes)
    for k in range(n + 1):
        t = k / n
        z = z0 + (z1 - z0) * t
        r = rb + (rt - rb) * t
        r *= 1.0 + 0.025 * math.sin(math.pi * min(1.0, t * 1.2))  # entasis
        ring = []
        for j in range(ns):
            a = 2.0 * math.pi * j / ns
            rr = r
            if flutes:
                g = abs(math.sin(0.5 * flutes * a))
                rr = r * (1.0 - 0.07 * (1.0 - g**0.45))
            if lobes:
                rr = r * (1.0 + 0.10 * math.cos(lobes * a - 2.0 * math.pi * twist_turns * t))
            ring.append((rr * math.cos(a), rr * math.sin(a), z))
        rings.append(ring)
    return prim.loft(rings, cap_start=True, cap_end=True)


def volute(cx, cy, cz, r0, turns, thick, side):
    """Flat spiral on the face of an ionic capital: a rod winding in the plane y = cy."""
    pts = []
    n = int(18 * turns)
    for k in range(n + 1):
        a = side * 2.0 * math.pi * turns * k / n
        r = r0 * (1.0 - 0.8 * k / n)
        pts.append((cx + r * math.cos(a), cy, cz + r * math.sin(a)))
    return prim.rod(pts, thick, sides=6)


def sq_ring(w, d, z):
    return [(-0.5 * w, -0.5 * d, z), (0.5 * w, -0.5 * d, z), (0.5 * w, 0.5 * d, z), (-0.5 * w, 0.5 * d, z)]


def build(p, rng):
    asm = Assembly()
    H = p.alto
    seg = p.segmentos
    if p.orden == "estipite":
        # Baroque estipite: stacked inverted pyramids, cube blocks and baluster vases, widest at the top of each part
        W = H * 0.16
        z = 0.0
        parts = []
        stack = (
            ("block", 1.0, 0.10),
            ("pyr", 0.70, 0.30),
            ("block", 1.0, 0.08),
            ("vase", 0.62, 0.22),
            ("pyr", 0.82, 0.24),
            ("block", 0.92, 0.08),
            ("vase", 0.55, 0.14),
            ("block", 1.15, 0.12),
        )
        total = sum(f for _, _, f in stack)
        for kind, wf, hf in stack:
            h = H * hf / total
            w = W * wf
            if kind == "block":
                parts.append(prim.box(w, w, h, center=(0.0, 0.0, z + 0.5 * h)))
            elif kind == "pyr":
                parts.append(prim.loft([sq_ring(0.35 * w, 0.35 * w, z), sq_ring(w, w, z + h)]))
            else:
                prof = [
                    (0.0, z),
                    (0.42 * w, z),
                    (0.55 * w, z + 0.25 * h),
                    (0.30 * w, z + 0.55 * h),
                    (0.50 * w, z + 0.85 * h),
                    (0.42 * w, z + h),
                    (0.0, z + h),
                ]
                parts.append(prim.lathe(prof, segments=20))
            z += h
        asm.part("base", parts[0], "cantera_rosa")
        asm.part("fuste", merge(*parts[1:]), "cantera_rosa", parent="base")
        asm.part(
            "capitel",
            prim.box(W * 1.4, W * 1.4, 0.05 * H, center=(0.0, 0.0, H - 0.025 * H)),
            "cantera_rosa",
            parent="base",
        )
        asm.socket("SOCKET_cima", (0.0, 0.0, H))
        return asm
    mod = {"toscano": 7.0, "dorico": 8.0, "jonico": 9.0, "salomonico": 9.0}[p.orden]
    # D from the total height: H = plinth + base + shaft (mod * D) + capital
    plinth = 0.0
    D = p.diametro if p.diametro > 0.0 else H / (mod + 0.9)
    r = 0.5 * D
    base_h = 0.5 * D
    cap_h = 0.42 * D if p.orden != "jonico" else 0.5 * D
    shaft_h = H - base_h - cap_h
    ped = []
    if p.plinto:
        ph = 0.18 * D
        plinth = ph
        ped.append(prim.box(2.1 * D, 2.1 * D, ph, center=(0.0, 0.0, 0.5 * ph)))
        shaft_h -= ph
    zb = plinth
    base = lathe_pts(
        [
            (0.0, zb),
            (1.45 * r, zb),
            (1.45 * r, zb + 0.10 * D),
            (1.30 * r, zb + 0.14 * D),
            (1.38 * r, zb + 0.22 * D),
            (1.38 * r, zb + 0.30 * D),
            (1.28 * r, zb + 0.34 * D),
            (1.12 * r, zb + 0.38 * D),
            (1.02 * r, zb + 0.40 * D),
            (1.0 * r, zb + base_h),
            (0.0, zb + base_h),
        ],
        seg,
    )
    asm.part("base", merge(*ped, base), "cantera_rosa")
    z0 = zb + base_h
    z1 = z0 + shaft_h
    flutes = 0 if p.orden in ("toscano", "salomonico") else p.acanaladuras
    turns = 5.0 if p.orden == "salomonico" else 0.0
    asm.part(
        "fuste", shaft(r, 0.82 * r, z0, z1, flutes, turns, seg, lobes=3 if turns else 0), "cantera_rosa", parent="base"
    )
    zc = z1
    cap = []
    if p.orden in ("toscano", "dorico"):
        cap.append(
            lathe_pts(
                [
                    (0.0, zc),
                    (0.82 * r, zc),
                    (0.82 * r, zc + 0.03 * D),
                    (0.90 * r, zc + 0.05 * D),
                    (0.82 * r, zc + 0.07 * D),
                    (0.95 * r, zc + 0.10 * D),
                    (1.20 * r, zc + 0.20 * D),
                    (1.30 * r, zc + 0.30 * D),
                    (1.30 * r, zc + 0.32 * D),
                    (0.0, zc + 0.32 * D),
                ],
                seg,
            )
        )
        cap.append(prim.box(2.7 * r, 2.7 * r, 0.10 * D, center=(0.0, 0.0, zc + 0.32 * D + 0.05 * D)))
    else:
        cap.append(
            lathe_pts(
                [
                    (0.0, zc),
                    (0.82 * r, zc),
                    (0.9 * r, zc + 0.06 * D),
                    (1.15 * r, zc + 0.14 * D),
                    (1.15 * r, zc + 0.26 * D),
                    (0.0, zc + 0.26 * D),
                ],
                seg,
            )
        )
        cap.append(prim.box(2.9 * r, 1.9 * r, 0.10 * D, center=(0.0, 0.0, zc + 0.31 * D)))  # abacus
        cap.append(prim.box(2.2 * r, 1.4 * r, 0.10 * D, center=(0.0, 0.0, zc + 0.40 * D)))
        if p.orden == "jonico":
            for sx in (-1.0, 1.0):
                for sy in (-1.0, 1.0):
                    cap.append(
                        volute(sx * 1.05 * r, sy * 0.95 * r, zc + 0.22 * D, 0.30 * D, 1.6, 0.012 * D + 0.005, sx)
                    )
                cap.append(
                    prim.cylinder(0.16 * D, 1.7 * r * 2 * 0.5, segments=12)
                    .rotated(90.0, 0.0, 0.0)
                    .translated(sx * 1.05 * r, 0.85 * r, zc + 0.22 * D)
                )
    asm.part("capitel", merge(*cap), "cantera_rosa", parent="base")
    asm.socket("SOCKET_cima", (0.0, 0.0, H))
    return asm
