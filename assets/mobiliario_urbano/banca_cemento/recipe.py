# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Banca de cemento: the plastered masonry bench built against the facade of houses (very common in Yucatán
and the south-east): a moulded plinth, a body with an optional tiled front band, a seat slab with a rounded nosing
and, optionally, a low or high back. Seat front towards −Y, back against the wall at y = 0; sits on z = 0.
"""

from mxp.recipe import Assembly, Bool, Choice, Float, Params, merge, prim

PARAMS = Params(
    largo=Float(2.20, min=0.80, max=6.00, unit="m", label=("Largo", "Length")),
    fondo=Float(0.42, min=0.30, max=0.60, unit="m", label=("Fondo", "Depth")),
    alto=Float(0.45, min=0.35, max=0.55, unit="m", label=("Altura del asiento", "Seat height")),
    respaldo=Choice(
        "ninguno",
        ["ninguno", "bajo", "alto"],
        label=("Respaldo", "Back"),
        option_labels={
            "ninguno": ("Sin respaldo", "No back"),
            "bajo": ("Bajo (0.25 m)", "Low (0.25 m)"),
            "alto": ("Alto (0.55 m)", "High (0.55 m)"),
        },
    ),
    azulejos=Bool(True, label=("Franja de azulejos", "Tile band")),
    acabado=Choice(
        "aplanado_pintado",
        [
            "aplanado_pintado",
            "aplanado_amarillo",
            "aplanado_azul",
            "aplanado_rosa",
            "aplanado_terracota",
            "concreto_aparente",
        ],
        label=("Acabado", "Finish"),
        option_labels={
            "aplanado_pintado": ("Blanco", "White"),
            "aplanado_amarillo": ("Amarillo", "Yellow"),
            "aplanado_azul": ("Azul", "Blue"),
            "aplanado_rosa": ("Rosa mexicano", "Pink"),
            "aplanado_terracota": ("Terracota", "Terracotta"),
            "concreto_aparente": ("Cemento", "Bare cement"),
        },
    ),
)


def section(D, H, bh):
    """One watertight cross-section (u = distance from the wall, z): plinth, body, seat with nosing and the back."""
    pts = [
        (0.0, 0.0),
        (D, 0.0),
        (D, 0.07),
        (D - 0.03, 0.10),  # chamfered plinth
        (D - 0.045, 0.10),
        (D - 0.045, H - 0.10),  # body face
        (D - 0.005, H - 0.095),  # seat slab overhang
        (D + 0.005, H - 0.075),
        (D + 0.005, H - 0.03),
        (D - 0.015, H - 0.005),  # rounded nosing
        (D - 0.045, H),
    ]
    if bh > 0.0:
        pts += [(0.14, H), (0.14, H + bh - 0.05), (0.16, H + bh - 0.05), (0.16, H + bh), (0.0, H + bh)]
    else:
        pts += [(0.0, H)]
    return pts


def build(p, rng):
    asm = Assembly()
    L, D, H = p.largo, p.fondo, p.alto
    bh = {"ninguno": 0.0, "bajo": 0.25, "alto": 0.55}[p.respaldo]
    # One solid: the section extruded along the length (the long axis ends up along X, the wall at y = 0)
    body = prim.extrude(section(D, H, bh), L, z0=-0.5 * L).rotated(90.0, 0.0, -90.0)
    parts = [body]
    if p.respaldo == "alto":
        for s in (-1.0, 1.0):  # end piers that frame a high back
            parts.append(prim.box(0.16, 0.20, bh + 0.10, center=(s * (0.5 * L - 0.08), -0.10, H + 0.5 * (bh + 0.10))))
            parts.append(prim.box(0.22, 0.26, 0.05, center=(s * (0.5 * L - 0.08), -0.13, H + bh + 0.125)))
    asm.part("cuerpo", merge(*parts), p.acabado)
    if p.azulejos:
        tiles, tiles2 = [], []
        n = max(2, int((L - 0.2) / 0.15))
        w = (L - 0.2) / n
        yface = -(D - 0.045) - 0.004
        for k in range(n):
            x = -0.5 * L + 0.1 + (k + 0.5) * w
            (tiles if k % 2 == 0 else tiles2).append(prim.box(w - 0.012, 0.008, 0.14, center=(x, yface, 0.5 * H)))
        asm.part("azulejos", merge(*tiles), "acero_pintado_azul", parent="cuerpo")
        asm.part("azulejos_claro", merge(*tiles2), "senal_blanco", parent="cuerpo")
    asm.socket("SOCKET_asiento", (0.0, -0.5 * D, H))
    return asm
