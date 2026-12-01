# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Nevera vertical comercial: the tall display freezer outside shops, used for soft drinks or 20 L water jugs
(garrafones); bagged ice is ``maquina_hielo``. One or two hinged doors, optional back-lit header box,
wire shelves and stock.

Front on the plane y = 0 facing −Y; the cabinet stands on its feet at z = 0, centred on x = 0.
"""

from mxp.recipe import Assembly, Bool, Choice, Float, Int, Params, hinge, merge, prim

PARAMS = Params(
    tipo=Choice(
        "refrescos",
        ["garrafones", "refrescos"],
        label=("Contenido", "Contents"),
        option_labels={
            "garrafones": ("Garrafones de agua", "Water jugs"),
            "refrescos": ("Refrescos", "Soft drinks"),
        },
    ),
    puertas=Int(1, min=1, max=2, label=("Puertas", "Doors")),
    ancho=Float(0.78, min=0.60, max=1.40, unit="m", label=("Ancho", "Width")),
    alto=Float(2.00, min=1.70, max=2.20, unit="m", label=("Alto", "Height")),
    fondo=Float(0.80, min=0.60, max=0.95, unit="m", label=("Fondo", "Depth")),
    abierta=Float(0.0, min=0.0, max=1.0, label=("Apertura de puertas", "Door opening")),
    llenado=Float(0.85, min=0.0, max=1.0, label=("Llenado", "Stock level")),
    color=Choice(
        "blanco",
        ["blanco", "azul", "rojo", "gris", "verde"],
        label=("Color del gabinete", "Cabinet colour"),
        option_labels={
            "blanco": ("Blanco", "White"),
            "azul": ("Azul", "Blue"),
            "rojo": ("Rojo", "Red"),
            "gris": ("Gris", "Grey"),
            "verde": ("Verde", "Green"),
        },
    ),
    letrero=Bool(True, label=("Caja de luz superior", "Header light box")),
    iluminado=Bool(False, label=("Encendida", "Lit")),
)

T = 0.05
FOOT = 0.10
GRILLE = 0.26


def lathe_body(profile, seg):
    return prim.lathe(profile, segments=seg)


def build(p, rng):
    asm = Assembly()
    W, D, H = p.ancho, p.fondo, p.alto
    hw = 0.5 * W
    body_mat = "acero_pintado_" + p.color
    r = rng.child("stock")
    solid = False

    shell = [
        prim.box(W, T, H - FOOT, center=(0.0, D - 0.5 * T, 0.5 * (H + FOOT))),  # back
        prim.box(T, D, H - FOOT, center=(-hw + 0.5 * T, 0.5 * D, 0.5 * (H + FOOT))),
        prim.box(T, D, H - FOOT, center=(hw - 0.5 * T, 0.5 * D, 0.5 * (H + FOOT))),
        prim.box(W, D, T, center=(0.0, 0.5 * D, H - 0.5 * T)),  # top
        prim.box(W, D, T, center=(0.0, 0.5 * D, FOOT + GRILLE + 0.5 * T)),  # floor of the cabinet
        prim.box(W, 0.03, GRILLE, center=(0.0, 0.015, FOOT + 0.5 * GRILLE)),  # condenser plinth
    ]
    for s in (-1.0, 1.0):
        for fy in (0.07, D - 0.07):
            shell.append(prim.box(0.06, 0.06, FOOT, center=(s * (hw - 0.05), fy, 0.5 * FOOT)))
    asm.part("cuerpo", merge(*shell), body_mat)
    # Ventilation grille on the plinth
    slats = [
        prim.box(W - 0.14, 0.012, 0.012, center=(0.0, -0.004, FOOT + 0.04 + k * 0.035))
        for k in range(int((GRILLE - 0.07) / 0.035) + 1)
    ]
    asm.part("rejilla", merge(*slats), "acero_pintado_negro", parent="cuerpo")

    # Wire shelves and stock
    z_lo, z_hi = FOOT + GRILLE + T, H - T
    levels = {"garrafones": 3, "refrescos": 5}[p.tipo]
    pitch = (z_hi - z_lo) / levels
    inner = W - 2 * T
    shelves, stock = [], []
    for k in range(levels):
        z = z_lo + k * pitch
        if k > 0:
            shelves.append(prim.box(inner, D - T - 0.03, 0.012, center=(0.0, 0.5 * (D + 0.03 - T), z)))
            shelves.append(prim.box(inner, 0.02, 0.05, center=(0.0, 0.04, z + 0.02)))
        zb = z + 0.006
        if p.tipo == "garrafones":
            prof = [
                (0.0, 0.0), (0.100, 0.0), (0.119, 0.012), (0.125, 0.040), (0.117, 0.055), (0.117, 0.080),
                (0.122, 0.090), (0.122, 0.110), (0.116, 0.135), (0.116, 0.265), (0.122, 0.278), (0.122, 0.300),
                (0.108, 0.324), (0.070, 0.337), (0.036, 0.352), (0.027, 0.372), (0.027, 0.433), (0.0, 0.433),
            ]
            jug = lathe_body(prof, 12)
            cols = max(1, int(inner / 0.27))
            for c in range(cols):
                for d in range(max(1, int((D - 0.15) / 0.29))):
                    if r.chance(1.0 - p.llenado):
                        continue
                    stock.append(jug.translated(-0.5 * inner + (c + 0.5) * inner / cols, 0.20 + d * 0.29, zb))
        else:
            prof = [
                (0.0, 0.0),
                (0.030, 0.0),
                (0.033, 0.02),
                (0.033, 0.14),
                (0.022, 0.19),
                (0.013, 0.22),
                (0.013, 0.25),
                (0.0, 0.25),
            ]
            bottle = lathe_body(prof, 6)
            cols = max(1, int((inner - 0.04) / 0.075))
            for c in range(cols):
                for d in range(max(1, int((D - 0.15) / 0.075))):
                    if r.chance(1.0 - p.llenado):
                        continue
                    stock.append(bottle.translated(-0.5 * (cols - 1) * 0.075 + c * 0.075, 0.12 + d * 0.075, zb))
    if shelves:
        asm.part("estantes", merge(*shelves), "acero_cromado", parent="cuerpo")
    if not stock:
        stock = [prim.box(0.01, 0.01, 0.01, center=(0.0, D - 0.1, z_lo + 0.01))]
    mat_stock = {"garrafones": "pet_garrafon_azul", "refrescos": "vidrio_ambar"}[p.tipo]
    asm.part("producto", merge(*stock), mat_stock, parent="cuerpo")

    # Header light box
    top = H
    if p.letrero:
        hh = 0.26
        asm.part(
            "caja_luz",
            prim.box(W, D * 0.55, hh, center=(0.0, 0.5 * D * 0.55 + 0.02, top + 0.5 * hh)),
            body_mat,
            parent="cuerpo",
        )
        asm.part(
            "anuncio",
            prim.box(W - 0.06, 0.012, hh - 0.05, center=(0.0, 0.02 - 0.006, top + 0.5 * hh)),
            "acrilico_luminoso" if p.iluminado else "plastico_blanco",
            parent="caja_luz",
        )
        top += hh

    # Doors
    n = p.puertas
    dh = H - FOOT - GRILLE - 0.02
    dz = FOOT + GRILLE + 0.01
    dw = (W - 0.01) / n
    ang = 105.0 * p.abierta
    for i in range(n):
        left = i == 0
        d = 1.0 if left else -1.0  # direction from the hinge towards the door centre
        hx = -hw + 0.005 if left else hw - 0.005
        y0 = -0.045
        bar = 0.055
        parts = [
            prim.box(dw, 0.045, bar, center=(d * 0.5 * dw, 0.0225, bar * 0.5)),
            prim.box(dw, 0.045, bar, center=(d * 0.5 * dw, 0.0225, dh - bar * 0.5)),
            prim.box(bar, 0.045, dh, center=(d * 0.5 * bar, 0.0225, 0.5 * dh)),
            prim.box(bar, 0.045, dh, center=(d * (dw - 0.5 * bar), 0.0225, 0.5 * dh)),
        ]
        if solid:
            parts.append(prim.box(dw - 0.04, 0.036, dh - 0.04, center=(d * 0.5 * dw, 0.022, 0.5 * dh)))
            gl = prim.box(0.30, 0.008, 0.38, center=(d * 0.5 * dw, -0.004, dh * 0.68))
        else:
            gl = prim.box(dw - 2 * bar + 0.01, 0.01, dh - 2 * bar + 0.01, center=(d * 0.5 * dw, 0.02, 0.5 * dh))
        sgn = -1.0 if left else 1.0
        lo, hi = (-110.0, 0.0) if left else (0.0, 110.0)
        at = (hx, y0 + 0.045, dz)
        rot = (0.0, 0.0, sgn * ang)
        name = f"puerta_{i + 1:02d}"
        asm.part(
            "puerta",
            merge(*parts),
            body_mat,
            at=at,
            rot=rot,
            instance=i,
            parent="cuerpo",
            joint=hinge((0.0, 0.0, 1.0), lo, hi),
        )
        asm.part("vidrio", gl, "vidrio_vitrina", at=at, rot=rot, instance=i, parent=name)
        hxh = d * (dw - 0.5 * bar - 0.02) if n == 1 else d * (dw - 0.5 * bar)
        asm.part(
            "manija",
            prim.box(0.025, 0.03, 0.34, center=(hxh * 1.0 if n == 1 else d * (dw - 0.045), -0.03, 0.5 * dh)),
            "acero_cromado",
            at=at,
            rot=rot,
            instance=i,
            parent=name,
        )
    asm.socket("SOCKET_frente", (0.0, -0.9, 0.0))
    asm.socket("SOCKET_letrero", (0.0, -0.01, top))
    return asm
