# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Herrería de ventana: Mexican window security grille (protección) with optional sliding window.

Patterns: vertical bars, square grid, diamonds, bars with scrolls, half-sun over bars and colonial bars
with collars. Flat-bar perimeter frame with wall anchors. The grille lies in the XZ plane, street side
towards −Y, bottom centre of the opening at the origin.
"""

import math

from mxp.recipe import Assembly, Choice, Float, Int, Params, merge, prim, shapes

PARAMS = Params(
    ancho=Float(1.50, min=0.40, max=3.00, unit="m", label=("Ancho del vano", "Opening width")),
    alto=Float(1.20, min=0.40, max=2.20, unit="m", label=("Alto del vano", "Opening height")),
    patron=Choice(
        "roleos",
        ["barrotes", "cuadricula", "rombos", "roleos", "medio_sol", "colonial"],
        label=("Patrón", "Pattern"),
        option_labels={
            "barrotes": ("Barrotes verticales", "Vertical bars"),
            "cuadricula": ("Cuadrícula", "Square grid"),
            "rombos": ("Rombos", "Diamonds"),
            "roleos": ("Barrotes con roleos", "Bars with scrolls"),
            "medio_sol": ("Medio sol", "Half sun"),
            "colonial": ("Colonial con anillos", "Colonial bars with collars"),
        },
    ),
    separacion=Float(0.12, min=0.08, max=0.20, unit="m", label=("Separación de barrotes", "Bar spacing")),
    color=Choice(
        "negro",
        ["negro", "blanco", "cafe", "verde"],
        label=("Color", "Colour"),
        option_labels={
            "negro": ("Negro", "Black"),
            "blanco": ("Blanco", "White"),
            "cafe": ("Café", "Brown"),
            "verde": ("Verde", "Green"),
        },
    ),
    ventana=Int(1, min=0, max=1, label=("Ventana corrediza de aluminio", "Sliding aluminium window")),
    salida=Float(0.0, min=0.0, max=0.25, unit="m", label=("Salida (protección tipo jaula)", "Box-out depth")),
)

MAT = {
    "negro": "acero_pintado_negro",
    "blanco": "acero_pintado_blanco",
    "cafe": "acero_pintado_cafe",
    "verde": "acero_pintado_verde",
}
SQ = 0.0127  # 1/2" square bar
FB_W, FB_T = 0.0254, 0.0048  # 1" × 3/16" flat bar frame


def vbar(x, z0, z1, y=0.0):
    return prim.box(SQ, SQ, z1 - z0, center=(x, y, 0.5 * (z0 + z1)))


def hbar(x0, x1, z, y=0.0, s=SQ):
    return prim.box(x1 - x0, s, s, center=(0.5 * (x0 + x1), y, z))


def bar_between(a, b, y=0.0, s=SQ):
    dx, dz = b[0] - a[0], b[1] - a[1]
    ln = math.sqrt(dx * dx + dz * dz)
    ang = math.degrees(math.atan2(dz, dx))
    m = prim.box(ln, s, s, center=(0.0, 0.0, 0.0)).rotated(0.0, -ang, 0.0)
    return m.translated(0.5 * (a[0] + b[0]), y, 0.5 * (a[1] + b[1]))


def flat_curve(pts, y=0.0):
    return prim.sweep([(x, y, z) for x, z in pts], shapes.rect(0.012, 0.0055), up=(0.0, 1.0, 0.0))


def scroll_pts(cx, cz, r0, turns, sign, start_deg):
    pts = []
    n = int(12 * turns) + 2
    for i in range(n):
        t = i / (n - 1)
        a = math.radians(start_deg) + sign * 2.0 * math.pi * turns * t
        r = r0 * (1.0 - 0.78 * t)
        pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return pts


def build(p, rng):
    asm = Assembly()
    W, H = p.ancho, p.alto
    hw = 0.5 * W
    y = -0.03 - p.salida  # grille plane in front of the window frame
    g = []
    # Perimeter flat-bar frame and anchors (uñas) into the reveal
    g.append(prim.box(W, FB_T, FB_W, center=(0.0, y, 0.5 * FB_W)))
    g.append(prim.box(W, FB_T, FB_W, center=(0.0, y, H - 0.5 * FB_W)))
    g.append(prim.box(FB_W, FB_T, H, center=(-hw + 0.5 * FB_W, y, 0.5 * H)))
    g.append(prim.box(FB_W, FB_T, H, center=(hw - 0.5 * FB_W, y, 0.5 * H)))
    for sx in (-1.0, 1.0):
        for f in (0.2, 0.8):
            g.append(
                prim.box(0.03, 0.08 + p.salida, 0.006, center=(sx * (hw - 0.012), y + 0.5 * (0.08 + p.salida), f * H))
            )
    if p.salida > 0.01:
        # Box-out: side and top returns of bars back to the wall
        for sx in (-1.0, 1.0):
            for z in (0.15 * H, 0.5 * H, 0.85 * H):
                g.append(prim.box(SQ, p.salida, SQ, center=(sx * (hw - 0.012), y + 0.5 * p.salida, z)))
        g.append(prim.box(W, p.salida, 0.003, center=(0.0, y + 0.5 * p.salida, H - 0.0015)))

    x0, x1, z0, z1 = -hw + FB_W, hw - FB_W, FB_W, H - FB_W
    iw, ih = x1 - x0, z1 - z0
    n = max(2, int(round(iw / p.separacion)))
    xs = [x0 + (i + 0.5) * iw / n for i in range(n)]
    pat = p.patron
    if pat in ("barrotes", "roleos", "colonial"):
        for x in xs:
            g.append(vbar(x, z0, z1, y))
        if pat == "barrotes":
            for f in (0.33, 0.67):
                g.append(hbar(x0, x1, z0 + f * ih, y, s=0.006))
        elif pat == "colonial":
            for x in xs:
                for f in (0.18, 0.5, 0.82):
                    g.append(prim.cylinder(0.014, 0.03, segments=8, z0=z0 + f * ih - 0.015).translated(x, y, 0.0))
            g.append(hbar(x0, x1, z0 + 0.5 * ih, y, s=0.008))
        else:
            # Two bands of C-scroll pairs between bars
            rr = min(0.42 * iw / n, 0.06)
            for zc in (z0 + 0.25 * ih, z0 + 0.75 * ih):
                for i in range(n - 1):
                    xm = 0.5 * (xs[i] + xs[i + 1])
                    g.append(flat_curve(scroll_pts(xm, zc + rr, rr, 1.1, 1.0, 270.0), y))
                    g.append(flat_curve(scroll_pts(xm, zc - rr, rr, 1.1, -1.0, 90.0), y))
                g.append(hbar(x0, x1, zc, y, s=0.006))
    elif pat == "cuadricula":
        nz = max(2, int(round(ih / p.separacion)))
        for x in xs:
            g.append(vbar(x, z0, z1, y))
        for j in range(nz):
            g.append(hbar(x0, x1, z0 + (j + 0.5) * ih / nz, y + SQ))
    elif pat == "rombos":
        # Diagonal lattice clipped to the frame
        step = p.separacion * 1.6
        k = int((iw + ih) / step) + 2
        for i in range(-k, k + 1):
            c = x0 + i * step
            for sgn in (1.0, -1.0):
                # Line x = c + sgn (z − z0), clipped to the inner rectangle
                lo = z0 + (x0 - c) if sgn > 0 else z0 + c - x1
                hi = z0 + (x1 - c) if sgn > 0 else z0 + c - x0
                za, zb = max(lo, z0), min(hi, z1)
                if zb - za > 0.02:
                    a = (c + sgn * (za - z0), za)
                    b = (c + sgn * (zb - z0), zb)
                    g.append(bar_between(a, b, y + (SQ if sgn > 0 else 0.0), s=0.010))
    else:  # medio_sol: bars below, half sun with rays in the upper band
        z_band = z0 + 0.62 * ih
        for x in xs:
            g.append(vbar(x, z0, z_band, y))
        g.append(hbar(x0, x1, z_band, y, s=0.016))
        r_out = min(0.5 * iw, z1 - z_band) - 0.01
        r_in = 0.32 * r_out
        arc = [(r_out * math.cos(math.pi * i / 16), z_band + r_out * math.sin(math.pi * i / 16)) for i in range(17)]
        g.append(flat_curve(arc, y))
        hub = [(r_in * math.cos(math.pi * i / 10), z_band + r_in * math.sin(math.pi * i / 10)) for i in range(11)]
        g.append(flat_curve(hub, y))
        nr = 9
        for i in range(1, nr):
            a = math.pi * i / nr
            g.append(
                bar_between(
                    (r_in * math.cos(a), z_band + r_in * math.sin(a)),
                    (r_out * math.cos(a), z_band + r_out * math.sin(a)),
                    y,
                    s=0.010,
                )
            )
        # Corner fill bars outside the sun
        for x in xs:
            if abs(x) > r_out + 0.02:
                g.append(vbar(x, z_band, z1, y))
    asm.part("proteccion", merge(*g), MAT[p.color])

    if p.ventana:
        # Two-leaf sliding aluminium window in the opening (frame 2" series)
        v = []
        fy = 0.03
        v.append(prim.box(W, 0.06, 0.04, center=(0.0, fy, 0.02)))
        v.append(prim.box(W, 0.06, 0.04, center=(0.0, fy, H - 0.02)))
        v.append(prim.box(0.04, 0.06, H, center=(-hw + 0.02, fy, 0.5 * H)))
        v.append(prim.box(0.04, 0.06, H, center=(hw - 0.02, fy, 0.5 * H)))
        lw = 0.5 * (W - 0.08) + 0.02
        for cx, cy in ((-hw + 0.04 + 0.5 * lw, fy - 0.012), (hw - 0.04 - 0.5 * lw, fy + 0.012)):
            v.append(prim.box(lw, 0.02, 0.035, center=(cx, cy, 0.06)))
            v.append(prim.box(lw, 0.02, 0.035, center=(cx, cy, H - 0.06)))
            v.append(prim.box(0.035, 0.02, H - 0.12, center=(cx - 0.5 * lw + 0.0175, cy, 0.5 * H)))
            v.append(prim.box(0.035, 0.02, H - 0.12, center=(cx + 0.5 * lw - 0.0175, cy, 0.5 * H)))
        asm.part("ventana", merge(*v), "aluminio_liso", parent="proteccion")
        glass = []
        for cx, cy in ((-hw + 0.04 + 0.5 * lw, fy - 0.012), (hw - 0.04 - 0.5 * lw, fy + 0.012)):
            glass.append(prim.box(lw - 0.06, 0.006, H - 0.18, center=(cx, cy, 0.5 * H)))
        asm.part("vidrio", merge(*glass), "vidrio_claro", parent="ventana")
    asm.socket("SOCKET_vano", (0.0, 0.0, 0.0))
    return asm
