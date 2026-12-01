# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tienda departamental con módulo bancario: the wide low store of an electronics / credit retail chain with a
bank branch bolted on the side: two entrances, two big blank sign bands in two palette colours, glass doors,
window displays, an ATM niche and a pylon sign. Brand-free. Front on the plane y = 0 facing −Y, centred on
x = 0, floor level with the sidewalk top.
"""

from mxp.recipe import Assembly, Bool, Choice, Float, Params, hinge, merge, prim

PARAMS = Params(
    ancho=Float(24.0, min=14.0, max=40.0, unit="m", label=("Frente", "Frontage")),
    fondo=Float(30.0, min=12.0, max=50.0, unit="m", label=("Fondo", "Depth")),
    alto=Float(6.0, min=4.5, max=9.0, unit="m", label=("Altura", "Height")),
    banco=Float(0.30, min=0.15, max=0.45, label=("Proporción del módulo bancario", "Bank module share")),
    puerta_abierta=Float(0.0, min=0.0, max=1.0, label=("Apertura de puertas", "Door opening")),
    color_tienda=Choice(
        "amarillo",
        ["amarillo", "rojo", "azul", "verde", "naranja"],
        label=("Color de la tienda", "Store colour"),
        option_labels={
            "amarillo": ("Amarillo", "Yellow"),
            "rojo": ("Rojo", "Red"),
            "azul": ("Azul", "Blue"),
            "verde": ("Verde", "Green"),
            "naranja": ("Naranja", "Orange"),
        },
    ),
    color_banco=Choice(
        "verde",
        ["verde", "azul", "rojo", "gris"],
        label=("Color del banco", "Bank colour"),
        option_labels={
            "verde": ("Verde", "Green"),
            "azul": ("Azul", "Blue"),
            "rojo": ("Rojo", "Red"),
            "gris": ("Gris", "Grey"),
        },
    ),
    iluminado=Bool(False, label=("Anuncios iluminados", "Lit signs")),
    pilon=Bool(True, label=("Pilón", "Pylon sign")),
)

CURB = 0.15
SIDEWALK = 3.0
WALL = 0.30


def wall_pieces(x0, x1, z0, z1, holes):
    """Boxes (x0, x1, z0, z1) filling the rectangle minus the rectangular ``holes``."""
    xs = sorted({x0, x1, *[h[0] for h in holes], *[h[1] for h in holes]})
    out = []
    for xa, xb in zip(xs, xs[1:]):
        if xb - xa < 1e-4:
            continue
        cuts = sorted((h[2], h[3]) for h in holes if h[0] <= xa + 1e-6 and h[1] >= xb - 1e-6)
        z = z0
        for ca, cb in cuts:
            if ca > z:
                out.append((xa, xb, z, ca))
            z = max(z, cb)
        if z < z1:
            out.append((xa, xb, z, z1))
    return out


def build(p, rng):
    asm = Assembly()
    W, D, H = p.ancho, p.fondo, p.alto
    hw = 0.5 * W
    top = CURB + H
    wb = round(W * p.banco, 2)  # bank module width on the right
    xs = hw - wb  # boundary between store and bank
    cs = "acero_pintado_" + p.color_tienda
    cb = "acero_pintado_" + p.color_banco
    door_w, door_h = 2.0, 2.5
    # Store entrance (double glass doors) and display windows; bank entrance and ATM niche
    holes = [
        (-0.5 * door_w + 0.5 * (xs - hw), 0.5 * door_w + 0.5 * (xs - hw), CURB, CURB + door_h),
        (-hw + 1.2, -hw + 4.2, CURB + 0.8, CURB + 2.8),
        (xs - 4.2, xs - 1.2, CURB + 0.8, CURB + 2.8),
        (xs + 0.5 * wb - 0.9, xs + 0.5 * wb + 0.9, CURB, CURB + door_h),
        (xs + 0.6, xs + 2.0, CURB + 0.9, CURB + 2.3),
    ]
    holes = [h for h in holes if h[0] > -hw + 0.1 and h[1] < hw - 0.1]
    boxes = [
        prim.box(b[1] - b[0], WALL, b[3] - b[2], center=(0.5 * (b[0] + b[1]), 0.5 * WALL, 0.5 * (b[2] + b[3])))
        for b in wall_pieces(-hw, hw, CURB, top, holes)
    ]
    for s in (-1.0, 1.0):
        boxes.append(prim.box(WALL, D - WALL, H, center=(s * (hw - 0.5 * WALL), 0.5 * (D + WALL), CURB + 0.5 * H)))
    boxes.append(prim.box(W - 2 * WALL, WALL, H, center=(0.0, D - 0.5 * WALL, CURB + 0.5 * H)))
    asm.part("muros", merge(*boxes), "aplanado_pintado")
    asm.part(
        "losas",
        merge(
            prim.box(W, D, CURB, center=(0.0, 0.5 * D, 0.5 * CURB)),
            prim.box(W, SIDEWALK, CURB, center=(0.0, -0.5 * SIDEWALK, 0.5 * CURB)),
            prim.box(W, D - WALL, 0.2, center=(0.0, 0.5 * (D + WALL), top + 0.1)),
            prim.box(W + 0.1, 0.2, 0.3, center=(0.0, 0.1, top + 0.15)),
        ),
        "concreto_aparente",
        parent="muros",
    )
    # Colour fields and sign bands
    band_h = 1.5
    zb = top - 0.2 - 0.5 * band_h - 0.3
    store_w = xs + hw
    asm.part(
        "campo_tienda",
        merge(
            prim.box(store_w - 0.2, 0.05, 1.0, center=(-hw + 0.5 * store_w, -0.025, CURB + 3.3)),
            prim.box(store_w - 0.2, 0.05, 0.4, center=(-hw + 0.5 * store_w, -0.025, CURB + 0.2)),
        ),
        cs,
        parent="muros",
    )
    asm.part(
        "campo_banco",
        merge(
            prim.box(wb - 0.2, 0.05, 1.0, center=(xs + 0.5 * wb, -0.025, CURB + 3.3)),
            prim.box(wb - 0.2, 0.05, 0.4, center=(xs + 0.5 * wb, -0.025, CURB + 0.2)),
        ),
        cb,
        parent="muros",
    )
    lit = "acrilico_luminoso" if p.iluminado else "plastico_blanco"
    asm.part(
        "anuncio_tienda",
        prim.box(store_w - 2.0, 0.08, band_h, center=(-hw + 0.5 * store_w, -0.06, zb)),
        lit,
        parent="muros",
    )
    asm.part(
        "anuncio_banco", prim.box(wb - 1.2, 0.08, band_h * 0.8, center=(xs + 0.5 * wb, -0.06, zb)), lit, parent="muros"
    )
    asm.part(
        "marcos_anuncio",
        merge(
            prim.box(store_w - 1.8, 0.10, 0.10, center=(-hw + 0.5 * store_w, -0.06, zb + 0.5 * band_h + 0.05)),
            prim.box(store_w - 1.8, 0.10, 0.10, center=(-hw + 0.5 * store_w, -0.06, zb - 0.5 * band_h - 0.05)),
            prim.box(wb - 1.0, 0.10, 0.10, center=(xs + 0.5 * wb, -0.06, zb + 0.4 * band_h + 0.05)),
            prim.box(wb - 1.0, 0.10, 0.10, center=(xs + 0.5 * wb, -0.06, zb - 0.4 * band_h - 0.05)),
        ),
        "acero_pintado_negro",
        parent="muros",
    )
    # Glass of every opening
    glass, frames = [], []
    for h in holes:
        x0, x1, z0, z1 = h
        glass.append(prim.box(x1 - x0 - 0.1, 0.02, z1 - z0 - 0.1, center=(0.5 * (x0 + x1), 0.12, 0.5 * (z0 + z1))))
        for z in (z0, z1):
            frames.append(prim.box(x1 - x0, 0.10, 0.08, center=(0.5 * (x0 + x1), 0.10, z)))
        for x in (x0, x1, 0.5 * (x0 + x1)):
            frames.append(prim.box(0.08, 0.10, z1 - z0, center=(x, 0.10, 0.5 * (z0 + z1))))
    asm.part("vidrios", merge(*glass), "vidrio_vitrina", parent="muros")
    asm.part("marcos", merge(*frames), "aluminio_liso", parent="muros")
    # Hinged door leaves for the two entrances
    ang = 95.0 * p.puerta_abierta
    ents = [h for h in holes if h[3] - h[2] >= door_h - 0.01]
    for i, h in enumerate(ents):
        x0, x1 = h[0], h[1]
        lw = 0.5 * (x1 - x0) - 0.02
        for j, s in enumerate((-1.0, 1.0)):
            d = -s
            leaf = merge(
                prim.box(lw, 0.05, 0.08, center=(d * 0.5 * lw, 0.0, 0.04)),
                prim.box(lw, 0.05, 0.08, center=(d * 0.5 * lw, 0.0, door_h - 0.12)),
                prim.box(0.07, 0.05, door_h - 0.1, center=(0.0, 0.0, 0.5 * (door_h - 0.1))),
                prim.box(0.07, 0.05, door_h - 0.1, center=(d * (lw - 0.035), 0.0, 0.5 * (door_h - 0.1))),
            )
            asm.part(
                "puerta",
                leaf,
                "aluminio_liso",
                at=(0.5 * (x0 + x1) + s * (0.5 * (x1 - x0) - 0.01), 0.0, CURB),
                rot=(0.0, 0.0, -s * ang),
                instance=2 * i + j,
                parent="muros",
                joint=hinge((0.0, 0.0, 1.0), -100.0 if s > 0 else 0.0, 0.0 if s > 0 else 100.0),
            )
    # ATM niche: recessed box with a screen and keypad
    atm = [
        prim.box(0.9, 0.35, 1.5, center=(xs + 1.3, 0.28, CURB + 1.3)),
        prim.box(0.7, 0.04, 0.35, center=(xs + 1.3, 0.08, CURB + 1.6)),
    ]
    asm.part("cajero", merge(*atm), "acero_pintado_gris", parent="muros")
    asm.part(
        "marquesina",
        merge(
            prim.box(W - 1.0, 1.4, 0.16, center=(0.0, -0.7, CURB + 3.45)),
            prim.box(W - 1.0, 0.08, 0.30, center=(0.0, -1.4, CURB + 3.52)),
        ),
        "aplanado_pintado",
        parent="muros",
    )
    if p.pilon:
        asm.use(
            "anuncio_lona",
            name="pilon",
            at=(-hw + 1.0, -2.0, CURB),
            parent="muros",
            params={
                "montaje": "poste",
                "ancho": 1.6,
                "alto": 2.2,
                "alto_poste": 5.0,
                "color": "amarilla" if p.color_tienda in ("amarillo", "naranja") else "azul",
                "doble_cara": True,
                "encendido": p.iluminado,
                "lamparas": True,
            },
        )
    asm.socket("SOCKET_interior", (0.0, 0.5 * D, CURB))
    asm.socket("SOCKET_banqueta", (0.0, -1.5, CURB))
    return asm
