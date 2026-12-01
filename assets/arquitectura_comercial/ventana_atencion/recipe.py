# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Ventana de atención: the small barred window through which informal shops serve customers. Steel frame set in
the wall thickness, welded grille (optionally with a small serving hatch and a hinged sheet flap that folds out
into a counter), optional sliding glass behind the grille and an outside ledge.

Wall plane y = 0 (outer face, facing −Y), wall thickness 0.15 towards +Y; centred on x = 0. The sill top is at
z = 0.09 so that the outside ledge hangs down to the ground plane (place it at sill height − 0.09).
"""

from mxp.recipe import Assembly, Bool, Choice, Float, Params, hinge, merge, prim, slider

PARAMS = Params(
    ancho=Float(1.10, min=0.60, max=2.20, unit="m", label=("Ancho", "Width")),
    alto=Float(1.00, min=0.60, max=1.50, unit="m", label=("Alto", "Height")),
    reja=Choice(
        "barrotes",
        ["barrotes", "cuadricula", "rombos"],
        label=("Reja", "Grille"),
        option_labels={
            "barrotes": ("Barrotes", "Bars"),
            "cuadricula": ("Cuadrícula", "Grid"),
            "rombos": ("Rombos", "Diamonds"),
        },
    ),
    ventanilla=Bool(
        True,
        label=("Ventanilla de servicio", "Serving hatch"),
    ),
    vidrio=Bool(False, label=("Vidrio corredizo", "Sliding glass")),
    abierta=Float(1.0, min=0.0, max=1.0, label=("Apertura (tapa / vidrio)", "Opening (flap / glass)")),
    repisa=Bool(True, label=("Repisa exterior", "Outside ledge")),
    color=Choice(
        "negro",
        ["negro", "blanco", "verde", "azul", "cafe", "rojo", "gris"],
        label=("Color de herrería", "Ironwork colour"),
        option_labels={
            "negro": ("Negro", "Black"),
            "blanco": ("Blanco", "White"),
            "verde": ("Verde", "Green"),
            "azul": ("Azul", "Blue"),
            "cafe": ("Café", "Brown"),
            "rojo": ("Rojo", "Red"),
            "gris": ("Gris", "Grey"),
        },
    ),
)

WALL = 0.15
BAR = 0.016
Z0 = 0.09  # sill ledge hangs below the sill; the lowest point sits at z = 0


def build(p, rng):
    asm = Assembly()
    W, H = p.ancho, p.alto
    hw = 0.5 * W
    mat = "acero_pintado_" + p.color
    fw = 0.05
    # Frame in the wall thickness + sill
    frame = [
        prim.box(W + 2 * fw, WALL, fw, center=(0.0, 0.5 * WALL, H + 0.5 * fw)),
        prim.box(fw, WALL, H + 2 * fw, center=(-hw - 0.5 * fw, 0.5 * WALL, 0.5 * H)),
        prim.box(fw, WALL, H + 2 * fw, center=(hw + 0.5 * fw, 0.5 * WALL, 0.5 * H)),
        prim.box(W + 2 * fw, WALL + 0.06, 0.04, center=(0.0, 0.5 * (WALL - 0.06), -0.02)),
    ]
    asm.part("marco", merge(*frame), mat, at=(0.0, 0.0, Z0))

    # Grille in front of the frame (y = −0.025)
    gy = -0.025
    az0 = 0.30 * H
    aw = min(0.52, W - 0.30)
    ah = 0.38
    hatch = bool(p.ventanilla)
    bars = []
    # perimeter
    for z in (0.5 * BAR, H - 0.5 * BAR):
        bars.append(prim.box(W, BAR * 1.4, BAR * 1.4, center=(0.0, gy, z)))
    for x in (-hw + 0.5 * BAR, hw - 0.5 * BAR):
        bars.append(prim.box(BAR * 1.4, BAR * 1.4, H, center=(x, gy, 0.5 * H)))
    n = max(2, int(W / 0.12))
    for k in range(1, n):
        x = -hw + k * W / n
        inside = hatch and abs(x) < 0.5 * aw + 0.02
        if p.reja == "rombos":
            # diagonal pair instead of vertical bar
            pass
        if inside:
            bars.append(prim.box(BAR, BAR, az0 - BAR, center=(x, gy, 0.5 * (az0 - BAR))))
            top0 = az0 + ah + BAR
            bars.append(prim.box(BAR, BAR, H - top0, center=(x, gy, 0.5 * (H + top0))))
        elif p.reja != "rombos":
            bars.append(prim.box(BAR, BAR, H, center=(x, gy, 0.5 * H)))
    if p.reja == "cuadricula":
        for k in range(1, 5):
            z = k * H / 5
            if hatch and az0 - 0.05 < z < az0 + ah + 0.05:
                continue
            bars.append(prim.box(W, BAR, BAR, center=(0.0, gy, z)))
    elif p.reja == "barrotes":
        for z in (0.30 * H * 0.0 + 0.22 * H, 0.82 * H):
            if hatch and az0 - 0.03 < z < az0 + ah + 0.03:
                continue
            bars.append(prim.box(W, BAR, BAR, center=(0.0, gy, z)))
    else:
        step = 0.20
        k = -int(H / step)
        while k * step < W:
            for sgn in (1.0, -1.0):
                x0, x1 = -hw + k * step, -hw + k * step + sgn * H
                if sgn == 1.0:
                    pts = [(x0, 0.0), (x1, H)]
                else:
                    pts = [(x0 + H * 0.0, 0.0), (x0 - H, H)]
                # clip to the window rectangle
                (xa, za), (xb, zb) = pts
                t0, t1 = 0.0, 1.0
                for lim in ((-hw + BAR, hw - BAR),):
                    if xb != xa:
                        ta, tb = (lim[0] - xa) / (xb - xa), (lim[1] - xa) / (xb - xa)
                        lo_t, hi_t = min(ta, tb), max(ta, tb)
                        t0, t1 = max(t0, lo_t), min(t1, hi_t)
                if t1 - t0 > 0.02:
                    bars.append(
                        prim.rod(
                            [
                                (xa + (xb - xa) * t0, gy, za + (zb - za) * t0),
                                (xa + (xb - xa) * t1, gy, za + (zb - za) * t1),
                            ],
                            0.007,
                            sides=5,
                        )
                    )
            k += 1
    if hatch:
        # frame of the hatch
        for z in (az0, az0 + ah):
            bars.append(prim.box(aw + 0.04, BAR * 1.4, BAR * 1.4, center=(0.0, gy, z)))
        for x in (-0.5 * aw - 0.02, 0.5 * aw + 0.02):
            bars.append(prim.box(BAR * 1.4, BAR * 1.4, ah, center=(x, gy, az0 + 0.5 * ah)))
    # padlock hasp
    bars.append(prim.box(0.05, 0.02, 0.07, center=(hw - 0.10, gy - 0.012, 0.5 * H)))
    asm.part("reja", merge(*bars), mat, at=(0.0, 0.0, Z0), parent="marco")

    if hatch:
        fl = p.abierta
        flap = merge(
            prim.box(aw + 0.07, 0.012, ah + 0.05, center=(0.0, 0.0, 0.5 * (ah + 0.05))),
            prim.box(0.02, 0.02, 0.07, center=(0.0, -0.012, ah + 0.06)),
        )
        asm.part(
            "tapa",
            flap,
            "lamina_galvanizada",
            at=(0.0, gy - 0.02, Z0 + az0 - 0.02),
            rot=(90.0 * fl, 0.0, 0.0),
            parent="reja",
            joint=hinge((1.0, 0.0, 0.0), 0.0, 95.0),
        )
    if p.vidrio:
        pw = 0.5 * W + 0.02
        pane = merge(
            prim.box(pw, 0.03, 0.03, center=(0.0, 0.0, 0.015)),
            prim.box(pw, 0.03, 0.03, center=(0.0, 0.0, H - 0.015 - 0.04)),
            prim.box(0.03, 0.03, H - 0.04, center=(-0.5 * pw + 0.015, 0.0, 0.5 * (H - 0.04))),
            prim.box(0.03, 0.03, H - 0.04, center=(0.5 * pw - 0.015, 0.0, 0.5 * (H - 0.04))),
        )
        glass = prim.box(pw - 0.05, 0.006, H - 0.10, center=(0.0, 0.0, 0.5 * (H - 0.04)))
        x_fixed, x_slide = 0.5 * pw - 0.01, -0.5 * pw + 0.01
        shift = p.abierta * (W * 0.5 - 0.06)
        asm.part("hoja_fija", pane, "aluminio_liso", at=(x_fixed, 0.07, Z0 + 0.02), parent="marco")
        asm.part("vidrio_fijo", glass, "vidrio_claro", at=(x_fixed, 0.07, Z0 + 0.02), parent="hoja_fija")
        asm.part(
            "hoja",
            pane,
            "aluminio_liso",
            at=(x_slide + shift, 0.10, Z0 + 0.02),
            parent="marco",
            joint=slider((1.0, 0.0, 0.0), 0.0, W * 0.5 - 0.06),
        )
        asm.part("vidrio", glass, "vidrio_claro", at=(x_slide + shift, 0.10, Z0 + 0.02), parent="hoja")
    if p.repisa:
        led = [
            prim.box(W + 0.14, 0.24, 0.045, center=(0.0, -0.12 - 0.02, -0.0225)),
            prim.box(W + 0.14, 0.03, 0.04, center=(0.0, -0.26, -0.065)),
        ]
        asm.part("repisa", merge(*led), "concreto_aparente", parent="marco", at=(0.0, 0.0, Z0))
    asm.socket("SOCKET_cliente", (0.0, -0.6, Z0))
    asm.socket("SOCKET_servicio", (0.0, 0.5, Z0))
    return asm
