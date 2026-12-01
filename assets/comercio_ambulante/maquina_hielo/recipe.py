# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Máquina de hielo en bolsa: the wide bagged-ice merchandiser freezer used outside shops (also called nevera de
hielo): a low insulated cabinet on casters with one big side-hinged door, a recessed vertical handle, a narrower
light box on top, wrapped in a vinyl skin. Front on the plane y = 0 facing −Y; centred on x = 0, standing at z = 0.
"""

from mxp.recipe import Assembly, Bool, Choice, Float, Params, hinge, merge, prim

PARAMS = Params(
    ancho=Float(1.22, min=0.90, max=1.60, unit="m", label=("Ancho", "Width")),
    fondo=Float(0.76, min=0.60, max=0.95, unit="m", label=("Fondo", "Depth")),
    alto=Float(1.72, min=1.40, max=2.00, unit="m", label=("Alto del gabinete", "Cabinet height")),
    abierta=Float(0.0, min=0.0, max=1.0, label=("Apertura de la puerta", "Door opening")),
    llenado=Float(0.9, min=0.0, max=1.0, label=("Llenado", "Stock level")),
    envoltura=Choice(
        "azul_hielo",
        ["azul_hielo", "blanco", "rojo", "gris"],
        label=("Envoltura", "Wrap"),
        option_labels={
            "azul_hielo": ("Azul hielo", "Ice blue"),
            "blanco": ("Blanco", "White"),
            "rojo": ("Rojo", "Red"),
            "gris": ("Gris", "Grey"),
        },
    ),
    letrero=Bool(True, label=("Caja de luz superior", "Header light box")),
    iluminado=Bool(False, label=("Encendida", "Lit")),
)

T = 0.06
CASTER = 0.09


def build(p, rng):
    asm = Assembly()
    W, D, H = p.ancho, p.fondo, p.alto
    hw = 0.5 * W
    wrap = {
        "azul_hielo": "vinil_hielo",
        "blanco": "acero_pintado_blanco",
        "rojo": "acero_pintado_rojo",
        "gris": "acero_pintado_gris",
    }[p.envoltura]
    r = rng.child("hielo")
    z0 = CASTER
    shell = [
        prim.box(W, T, H, center=(0.0, D - 0.5 * T, z0 + 0.5 * H)),
        prim.box(T, D, H, center=(-hw + 0.5 * T, 0.5 * D, z0 + 0.5 * H)),
        prim.box(T, D, H, center=(hw - 0.5 * T, 0.5 * D, z0 + 0.5 * H)),
        prim.box(W, D, T, center=(0.0, 0.5 * D, z0 + H - 0.5 * T)),
        prim.box(W, D, 0.16, center=(0.0, 0.5 * D, z0 + 0.08)),  # base with the compressor
    ]
    for sx in (-1.0, 1.0):
        for sy in (0.10, D - 0.10):
            shell.append(prim.cylinder(0.03, CASTER, segments=10).translated(sx * (hw - 0.10), sy, 0.0))
    asm.part("cuerpo", merge(*shell), wrap)
    asm.part(
        "rejilla",
        merge(*[prim.box(0.60, 0.010, 0.012, center=(-0.25 * W, -0.003, z0 + 0.03 + k * 0.032)) for k in range(4)]),
        "acero_pintado_negro",
        parent="cuerpo",
    )
    # Bagged ice on three wire shelves
    inner = W - 2 * T
    zlo, zhi = z0 + 0.16, z0 + H - T
    levels = 3
    pitch = (zhi - zlo) / levels
    shelves, bags = [], []
    for k in range(levels):
        z = zlo + k * pitch
        if k > 0:
            shelves.append(prim.box(inner, D - T - 0.04, 0.012, center=(0.0, 0.5 * (D + 0.04 - T), z)))
        cols = max(1, int(inner / 0.36))
        for c in range(cols):
            for d in range(2):
                if r.chance(1.0 - p.llenado):
                    continue
                for layer in range(max(1, int((pitch - 0.03) / 0.085))):
                    bags.append(
                        prim.box(
                            inner / cols - 0.02,
                            0.34,
                            0.078,
                            center=(-0.5 * inner + (c + 0.5) * inner / cols, 0.28 + d * 0.36, z + 0.05 + layer * 0.082),
                        ).rotated(0.0, 0.0, r.uniform(-3.0, 3.0))
                    )
    asm.part("estantes", merge(*shelves), "acero_cromado", parent="cuerpo")
    asm.part(
        "bolsas",
        merge(*bags) if bags else prim.box(0.01, 0.01, 0.01, center=(0.0, D - 0.1, zlo + 0.01)),
        "plastico_blanco",
        parent="cuerpo",
    )
    top = z0 + H
    if p.letrero:
        hh, hwid = 0.30, 0.74 * W
        asm.part(
            "caja_luz",
            prim.box(hwid, D * 0.5, hh, center=(0.0, 0.25 * D + 0.02, top + 0.5 * hh)),
            wrap,
            parent="cuerpo",
        )
        asm.part(
            "anuncio",
            prim.box(hwid - 0.06, 0.012, hh - 0.05, center=(0.0, 0.014, top + 0.5 * hh)),
            "acrilico_luminoso" if p.iluminado else "plastico_blanco",
            parent="caja_luz",
        )
        top += hh
    # One big door hinged on the right; handle recess on the left edge
    dh = H - 0.16 - 0.02
    dz = z0 + 0.17
    dw = W - 0.02
    leaf = merge(
        prim.box(dw, 0.05, dh, center=(-0.5 * dw, -0.0, 0.5 * dh)),
        prim.box(0.035, 0.012, dh * 0.8, center=(-dw + 0.06, -0.030, 0.5 * dh)),  # edge strip
    )
    face = prim.box(dw - 0.04, 0.006, dh - 0.04, center=(-0.5 * dw, -0.028, 0.5 * dh))
    handle = prim.box(0.05, 0.03, 0.34, center=(-dw + 0.09, -0.04, 0.5 * dh))
    ang = 105.0 * p.abierta
    at = (hw - 0.01, -0.0, dz)
    asm.part(
        "puerta",
        leaf,
        "acero_pintado_gris",
        at=at,
        rot=(0.0, 0.0, ang),
        parent="cuerpo",
        joint=hinge((0.0, 0.0, 1.0), 0.0, 110.0),
    )
    asm.part("vinil", face, wrap, at=at, rot=(0.0, 0.0, ang), parent="puerta")
    asm.part("manija", handle, "acero_pintado_negro", at=at, rot=(0.0, 0.0, ang), parent="puerta")
    asm.socket("SOCKET_frente", (0.0, -0.9, 0.0))
    asm.socket("SOCKET_letrero", (0.0, 0.0, top))
    return asm
