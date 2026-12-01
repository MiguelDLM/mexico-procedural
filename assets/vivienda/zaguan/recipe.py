# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Zaguán / portón: Mexican steel driveway gate between two posts.

Leaves of rectangular tube (PTR) frames with typical infills: plain sheet with stiffeners, embossed
multi-panel sheet, square bars with spear tips, sheet below and bars with scrolls (roleos) above, or
horizontal slats. Swing (one or two leaves) or sliding on a ground rail with wheels; optional
pedestrian door cut into the first leaf; optional arched top (copete). The gate spans X centred on the
origin, street side towards −Y; leaves open inwards (+Y).
"""

import math

from mxp.recipe import Assembly, Choice, Float, Int, Params, hinge, merge, prim, shapes, slider

PARAMS = Params(
    ancho=Float(3.0, min=1.8, max=6.0, unit="m", label=("Ancho libre", "Clear width")),
    alto=Float(2.30, min=1.80, max=3.20, unit="m", label=("Altura", "Height")),
    diseno=Choice(
        "multipanel",
        ["lamina_lisa", "multipanel", "barrotes_lanzas", "lamina_roleos", "duela"],
        label=("Diseño", "Design"),
        option_labels={
            "lamina_lisa": ("Lámina lisa con refuerzos", "Plain sheet with stiffeners"),
            "multipanel": ("Lámina multipanel troquelada", "Embossed multi-panel sheet"),
            "barrotes_lanzas": ("Barrotes con lanzas", "Bars with spear tips"),
            "lamina_roleos": ("Lámina abajo, roleos arriba", "Sheet below, scrolls above"),
            "duela": ("Duela horizontal", "Horizontal slats"),
        },
    ),
    apertura=Choice(
        "abatible",
        ["abatible", "corrediza"],
        label=("Apertura", "Opening"),
        option_labels={
            "abatible": ("Abatible (bisagras)", "Swing"),
            "corrediza": ("Corrediza (riel y rodajas)", "Sliding (rail and wheels)"),
        },
    ),
    n_hojas=Int(2, min=1, max=2, label=("Número de hojas", "Number of leaves")),
    peatonal=Int(1, min=0, max=1, label=("Puerta peatonal integrada", "Built-in pedestrian door")),
    arco=Float(0.0, min=0.0, max=0.45, unit="m", label=("Flecha del copete en arco", "Arched top rise")),
    color=Choice(
        "negro",
        ["negro", "blanco", "cafe", "verde", "gris", "rojo"],
        label=("Color", "Colour"),
        option_labels={
            "negro": ("Negro", "Black"),
            "blanco": ("Blanco", "White"),
            "cafe": ("Café", "Brown"),
            "verde": ("Verde", "Green"),
            "gris": ("Gris primer", "Grey primer"),
            "rojo": ("Rojo óxido", "Oxide red"),
        },
    ),
    abierto=Float(0.0, min=0.0, max=1.0, label=("Apertura mostrada", "Shown open fraction")),
)

MAT = {
    "negro": "acero_pintado_negro",
    "blanco": "acero_pintado_blanco",
    "cafe": "acero_pintado_cafe",
    "verde": "acero_pintado_verde",
    "gris": "acero_pintado_gris",
    "rojo": "acero_pintado_rojo",
}

POST = 0.10  # PTR 4" posts
FR_W, FR_D = 0.05, 0.025  # PTR 2" × 1" leaf frame
BAR = 0.0127  # 1/2" square bar
GAP = 0.012
CLEAR = 0.03


def rail_x(x0, x1, z, w=FR_W, d=FR_D):
    return prim.box(x1 - x0, d, w, center=(0.5 * (x0 + x1), 0.0, z))


def stile(x, z0, z1, w=FR_W, d=FR_D):
    return prim.box(w, d, z1 - z0, center=(x, 0.0, 0.5 * (z0 + z1)))


def make_top(p):
    """Top edge height of the gate at asset x (parabolic arch over the clear width)."""
    hw = 0.5 * p.ancho

    def top(x):
        t = clamp_f(x / hw, -1.0, 1.0)
        return p.alto + p.arco * (1.0 - t * t)

    return top


def clamp_f(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def sheet(x0, x1, z0, top, steps=8, t=0.003, y=0.0):
    """Sheet panel under an arbitrary top curve, extruded through Y."""
    prof = [(x0, z0), (x1, z0)]
    for i in range(steps + 1):
        x = x1 - (x1 - x0) * i / steps
        prof.append((x, top(x)))
    return prim.extrude(prof, t).rotated(90.0, 0.0, 0.0).translated(0.0, y + 0.5 * t, 0.0)


def top_rail(x0, x1, top, steps=8):
    if all(abs(top(x0 + (x1 - x0) * i / steps) - top(x0)) < 1e-6 for i in range(steps + 1)):
        return rail_x(x0, x1, top(x0) - 0.5 * FR_W)
    pts = [(x0 + (x1 - x0) * i / steps, 0.0, top(x0 + (x1 - x0) * i / steps) - 0.5 * FR_W) for i in range(steps + 1)]
    return prim.sweep(pts, shapes.rect(FR_D, FR_W), up=(0.0, 1.0, 0.0))


def scroll(cx, cz, r0, turns, sign, start_deg):
    """Flat-bar scroll (roleo): logarithmic-ish spiral in the XZ plane."""
    pts = []
    n = int(18 * turns) + 2
    for i in range(n):
        t = i / (n - 1)
        a = math.radians(start_deg) + sign * 2.0 * math.pi * turns * t
        r = r0 * (1.0 - 0.78 * t)
        pts.append((cx + r * math.cos(a), 0.0, cz + r * math.sin(a)))
    return prim.sweep(pts, shapes.rect(0.012, 0.0055), up=(0.0, 1.0, 0.0))


def spear(x, z):
    prof = [(0.0, 0.0), (0.011, 0.0), (0.011, 0.012), (0.022, 0.03), (0.0, 0.085)]
    return prim.lathe(prof, segments=4).rotated(0.0, 0.0, 45.0).translated(x, 0.0, z)


def infill(p, x0, x1, z0, top, rng):
    """Fill the rectangle x0..x1 from z0 up to top(x) with the chosen design (asset coordinates)."""
    out = []
    w = x1 - x0
    if w <= 0.02:
        return out
    d = p.diseno
    z_split = 0.58 * p.alto
    if d in ("lamina_lisa", "multipanel"):
        out.append(sheet(x0, x1, z0, top))
        if d == "lamina_lisa":
            # Back stiffeners (1" PTR) at thirds, visible from inside
            for f in (0.36, 0.68):
                out.append(prim.box(w, 0.025, 0.025, center=(0.5 * (x0 + x1), 0.016, z0 + f * (top(x0) - z0))))
        else:
            cols = max(1, int(round(w / 0.42)))
            hmin = min(top(x0), top(x1)) - z0
            rows = max(2, int(round(hmin / 0.48)))
            cw, rh = w / cols, hmin / rows
            for i in range(cols):
                for j in range(rows):
                    cx = x0 + (i + 0.5) * cw
                    cz = z0 + (j + 0.5) * rh
                    out.append(prim.box(cw - 0.08, 0.010, rh - 0.10, center=(cx, -0.004, cz)))
                    out.append(prim.box(cw - 0.13, 0.006, rh - 0.15, center=(cx, -0.011, cz)))
    elif d == "duela":
        z = z0 + 0.02
        while z < top(0.5 * (x0 + x1)) - 0.08:
            out.append(
                prim.box(w, 0.012, 0.085, center=(0.5 * (x0 + x1), 0.0, z + 0.0425)).rotated_axis(
                    (1.0, 0.0, 0.0), -8.0, (0.5 * (x0 + x1), 0.0, z + 0.0425)
                )
            )
            z += 0.10
        if top(x0) - z > 0.03:
            out.append(sheet(x0, x1, z, top))
    elif d == "barrotes_lanzas":
        n = max(1, int(w / 0.12))
        for i in range(n):
            x = x0 + (i + 0.5) * w / n
            zt = top(x) + 0.06
            out.append(prim.box(BAR, BAR, zt - z0, center=(x, 0.0, 0.5 * (z0 + zt))))
            out.append(spear(x, zt))
        # Mid rail with collars and a lower kick plate
        out.append(rail_x(x0, x1, z0 + 0.12, w=0.04))
        out.append(rail_x(x0, x1, min(top(x0), top(x1)) - 0.25, w=0.03, d=0.02))
    else:  # lamina_roleos
        zs = min(z_split, min(top(x0), top(x1)) - 0.25)
        out.append(sheet(x0, x1, z0, lambda x: zs))
        out.append(rail_x(x0, x1, zs + 0.012, w=0.025))
        n = max(1, int(w / 0.20))
        for i in range(n):
            x = x0 + (i + 0.5) * w / n
            out.append(prim.box(BAR, BAR, top(x) - zs, center=(x, 0.0, 0.5 * (zs + top(x)))))
        # Pairs of C-scrolls between bars at mid height of the upper section
        h_up = min(top(x0), top(x1)) - zs
        rr = min(0.085, 0.42 * w / max(1, n), 0.22 * h_up)
        for i in range(n - 1):
            xm = x0 + (i + 1.0) * w / n
            zc = zs + 0.5 * h_up
            out.append(scroll(xm, zc + rr, rr, 1.1, 1.0, 270.0))
            out.append(scroll(xm, zc - rr, rr, 1.1, -1.0, 90.0))
    return out


def leaf_frame(x0, x1, z0, top):
    return [
        rail_x(x0, x1, z0 + 0.5 * FR_W),
        top_rail(x0, x1, top),
        stile(x0 + 0.5 * FR_W, z0, top(x0)),
        stile(x1 - 0.5 * FR_W, z0, top(x1)),
    ]


def hinges(x, z0, z1):
    out = []
    for f in (0.12, 0.5, 0.88):
        z = z0 + f * (z1 - z0)
        out.append(prim.cylinder(0.014, 0.12, segments=8, z0=z - 0.06).translated(x, 0.0, 0.0))
    return out


def build(p, rng):
    asm = Assembly()
    W, H = p.ancho, p.alto
    hw = 0.5 * W
    top = make_top(p)
    mat = MAT[p.color]
    sliding = p.apertura == "corrediza"

    # Posts (PTR 4") with caps; sliding gates add the ground rail and a top guide on the closing post
    posts = []
    for s in (-1.0, 1.0):
        x = s * (hw + 0.5 * POST)
        hp = H + 0.12
        posts.append(prim.box(POST, POST, hp, center=(x, 0.0, 0.5 * hp)))
        posts.append(prim.box(POST + 0.02, POST + 0.02, 0.012, center=(x, 0.0, hp + 0.006)))
        posts.append(prim.box(0.25, 0.25, 0.006, center=(x, 0.0, 0.003)))
    if sliding:
        rail_len = 2.0 * W + 0.3 if p.n_hojas == 1 else 2.0 * W
        x_r = (hw - 0.5 * rail_len) if p.n_hojas == 1 else 0.0
        rail = prim.extrude([(-0.02, 0.0), (0.02, 0.0), (0.0, 0.02)], rail_len).rotated(90.0, 0.0, 90.0)
        posts.append(rail.translated(x_r - 0.5 * rail_len, 0.0, 0.0))
        posts.append(prim.box(rail_len, 0.06, 0.004, center=(x_r, 0.0, 0.002)))
    asm.part("postes", merge(*posts), mat)

    n = p.n_hojas
    leaf_w = (W - (n + 1) * GAP) / n
    z0 = CLEAR
    for i in range(n):
        x0 = -hw + GAP + i * (leaf_w + GAP)
        x1 = x0 + leaf_w
        r = rng.child(f"hoja{i}")
        parts = leaf_frame(x0, x1, z0, top)
        door = []
        if p.peatonal and i == 0:
            dw = max(0.50, min(0.90, leaf_w - 0.30))
            dx0 = x1 - FR_W - 0.08 - dw if n == 2 else x0 + 0.5 * (leaf_w - dw)
            dx1 = dx0 + dw
            dz1 = min(2.05, min(top(dx0), top(dx1)) - 0.20)
            parts += infill(p, x0 + FR_W, dx0, z0 + FR_W, lambda x: top(x) - FR_W, r)
            parts += infill(p, dx1, x1 - FR_W, z0 + FR_W, lambda x: top(x) - FR_W, r)
            parts += infill(p, dx0, dx1, dz1, lambda x: top(x) - FR_W, r)
            parts.append(rail_x(dx0, dx1, dz1 - 0.5 * FR_W))
            parts.append(stile(dx0 - 0.5 * FR_W, z0, dz1))
            parts.append(stile(dx1 + 0.5 * FR_W, z0, dz1))
            # Pedestrian door: own frame and infill, hinged on its left edge, opens inwards
            g = 0.006
            ex0, ex1, ez0, ez1 = dx0 + g, dx1 - g, z0 + g, dz1 - FR_W - g
            door += leaf_frame(ex0, ex1, ez0, lambda x, zt=ez1: zt)
            door += infill(p, ex0 + FR_W, ex1 - FR_W, ez0 + FR_W, lambda x, zt=ez1 - FR_W: zt, r)
            door += hinges(ex0, ez0, ez1)
            door.append(prim.box(0.06, 0.03, 0.16, center=(ex1 - 0.08, -0.03, ez0 + 1.0)))  # lock box
            door.append(prim.box(0.12, 0.02, 0.02, center=(ex1 - 0.12, -0.06, ez0 + 0.95)))  # handle
            door_mesh = merge(*door).translated(-ex0, 0.0, 0.0)
        else:
            parts += infill(p, x0 + FR_W, x1 - FR_W, z0 + FR_W, lambda x: top(x) - FR_W, r)
        # Hardware: hinges on the post side, lock and handle at the meeting edge, drop bolt on leaf 2
        if sliding:
            for xw in (x0 + 0.18, x1 - 0.18):
                parts.append(
                    prim.cylinder(0.045, 0.025, segments=12).rotated(90.0, 0.0, 0.0).translated(xw, 0.0125, 0.045)
                )
        else:
            hx = x0 if i == 0 else x1
            parts += hinges(hx, z0, top(hx))
        if n == 1 or i == 0:
            parts.append(prim.box(0.10, 0.04, 0.18, center=(x1 - 0.09, -0.03, z0 + 1.05)))
            parts.append(prim.box(0.03, 0.06, 0.03, center=(x1 - 0.09, -0.07, z0 + 1.0)))
        if n == 2 and i == 1:
            parts.append(prim.cylinder(0.008, 0.45, segments=6, z0=-0.02).translated(x0 + 0.08, -0.03, z0))
            parts.append(prim.box(0.03, 0.03, 0.06, center=(x0 + 0.08, -0.03, z0 + 0.35)))

        if sliding:
            mesh = merge(*parts).translated(-x0, 0.0, 0.0)
            dirn = -1.0 if i == 0 else 1.0
            travel = leaf_w + GAP
            at = (x0 + dirn * p.abierto * travel, 0.0, 0.0)
            door_at, door_rot = (ex0 + dirn * p.abierto * travel, 0.0, 0.0) if door else None, 0.0
            asm.part("hoja", mesh, mat, at=at, instance=i, parent="postes", joint=slider((dirn, 0.0, 0.0), 0.0, travel))
        else:
            hx = x0 if i == 0 else x1
            mesh = merge(*parts).translated(-hx, 0.0, 0.0)
            sgn = 1.0 if i == 0 else -1.0
            ang = sgn * 95.0 * p.abierto
            lo, hi = (0.0, 100.0) if i == 0 else (-100.0, 0.0)
            asm.part(
                "hoja",
                mesh,
                mat,
                at=(hx, 0.0, 0.0),
                rot=(0.0, 0.0, ang),
                instance=i,
                parent="postes",
                joint=hinge((0.0, 0.0, 1.0), lo, hi),
            )
            if door:
                # The door rides on the (possibly opened) leaf: rotate its hinge point about the leaf hinge
                a = math.radians(ang)
                dx = ex0 - hx
                door_at, door_rot = (hx + dx * math.cos(a), dx * math.sin(a), 0.0), ang
        if door:
            asm.part(
                "puerta_peatonal",
                door_mesh,
                mat,
                at=door_at,
                rot=(0.0, 0.0, door_rot),
                parent="hoja_01",
                joint=hinge((0.0, 0.0, 1.0), 0.0, 100.0),
            )
    asm.socket("SOCKET_paso", (0.0, -0.6, 0.0))
    return asm
