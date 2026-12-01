# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Negocio de barrio: rosticería, carnicería or tienda de abarrotes set up inside a ``local_comercial``.

Equipment comes from other assets through ``[[uses]]``; counters, shelves and goods are built here. Sidewalk
equipment is only put out while at least one shutter is open.
"""

import math

from mxp.recipe import Assembly, Bool, Choice, Float, Int, Params, merge, prim

PARAMS = Params(
    giro=Choice(
        "rosticeria",
        ["rosticeria", "carniceria", "abarrotes"],
        label=("Giro", "Trade"),
        option_labels={
            "rosticeria": ("Rosticería / pollo asado", "Rotisserie"),
            "carniceria": ("Carnicería y carnitas", "Butcher"),
            "abarrotes": ("Tienda de abarrotes", "Grocery"),
        },
    ),
    ancho=Float(4.5, min=3.5, max=8.0, unit="m", label=("Frente", "Frontage")),
    fondo=Float(4.0, min=3.5, max=8.0, unit="m", label=("Fondo", "Depth")),
    n_vanos=Int(1, min=1, max=2, label=("Número de vanos", "Openings")),
    tipo_cortina=Choice(
        "pecho_paloma",
        ["pecho_paloma", "tira_plana", "perforada", "tubular", "tijera"],
        label=("Tipo de cortina", "Shutter type"),
        option_labels={
            "pecho_paloma": ("Pecho de paloma", "Bellied slat"),
            "tira_plana": ("Tira plana", "Flat slat"),
            "perforada": ("Perforada", "Slotted"),
            "tubular": ("Tubular", "Tubular grille"),
            "tijera": ("Reja de tijera", "Scissor grille"),
        },
    ),
    apertura_1=Float(1.0, min=0.0, max=1.0, label=("Apertura vano 1", "Opening 1 open fraction")),
    apertura_2=Float(0.5, min=0.0, max=1.0, label=("Apertura vano 2", "Opening 2 open fraction")),
    toldo=Choice(
        "retractil",
        ["ninguno", "retractil", "capota", "lona", "lamina", "marquesina"],
        label=("Techado al frente", "Front shade"),
        option_labels={
            "ninguno": ("Ninguno", "None"),
            "retractil": ("Enrollable", "Retractable"),
            "capota": ("Capota fija", "Fixed hood"),
            "lona": ("Lona fija", "Fixed canvas"),
            "lamina": ("Lámina", "Sheet roof"),
            "marquesina": ("Marquesina", "Concrete slab"),
        },
    ),
    extension=Float(1.0, min=0.0, max=1.0, label=("Extensión del toldo enrollable", "Awning extension")),
    nevera=Choice(
        "ninguna",
        ["ninguna", "hielo", "garrafones", "refrescos"],
        label=("Nevera vertical afuera", "Outside freezer"),
        option_labels={
            "ninguna": ("Ninguna", "None"),
            "hielo": ("Hielo", "Ice"),
            "garrafones": ("Garrafones", "Water jugs"),
            "refrescos": ("Refrescos", "Soft drinks"),
        },
    ),
    caballete=Bool(
        False,
        label=("Letrero de caballete", "A-frame sign"),
    ),
    anuncio=Choice(
        "ninguno",
        ["ninguno", "bandera", "azotea"],
        label=("Anuncio de lona", "Canvas sign"),
        option_labels={"ninguno": ("Ninguno", "None"), "bandera": ("Bandera", "Flag"), "azotea": ("Azotea", "Rooftop")},
    ),
    rotulos=Float(0.0, min=0.0, max=1.0, label=("Rótulos en el muro lateral", "Side wall advertising")),
    color_toldo=Choice(
        "roja",
        ["roja", "verde", "azul", "amarilla", "blanca"],
        label=("Color de lona", "Canvas colour"),
        option_labels={
            "roja": ("Roja", "Red"),
            "verde": ("Verde", "Green"),
            "azul": ("Azul", "Blue"),
            "amarilla": ("Amarilla", "Yellow"),
            "blanca": ("Blanca", "White"),
        },
    ),
    acabado=Choice(
        "aplanado_amarillo",
        [
            "aplanado_pintado",
            "aplanado_amarillo",
            "aplanado_azul",
            "aplanado_verde",
            "aplanado_rosa",
            "aplanado_terracota",
            "tabique_rojo",
            "block_gris",
        ],
        label=("Acabado de muros", "Wall finish"),
        option_labels={
            "aplanado_pintado": ("Blanco", "White"),
            "aplanado_amarillo": ("Amarillo", "Yellow"),
            "aplanado_azul": ("Azul", "Blue"),
            "aplanado_verde": ("Verde", "Green"),
            "aplanado_rosa": ("Rosa mexicano", "Pink"),
            "aplanado_terracota": ("Terracota", "Terracotta"),
            "tabique_rojo": ("Tabique", "Brick"),
            "block_gris": ("Block", "Block"),
        },
    ),
    color_anuncio=Choice(
        "blanco",
        ["blanco", "amarillo", "rojo", "azul", "verde"],
        label=("Fondo del anuncio", "Sign background"),
        option_labels={
            "blanco": ("Blanco", "White"),
            "amarillo": ("Amarillo", "Yellow"),
            "rojo": ("Rojo", "Red"),
            "azul": ("Azul", "Blue"),
            "verde": ("Verde", "Green"),
        },
    ),
)

CURB = 0.15
# Outside stock: asset, width, depth, params
FREEZERS = {
    "hielo": ("maquina_hielo", 1.22, 0.76, {}),
    "garrafones": ("rack_garrafones", 0.68, 0.56, {"columnas": 2, "niveles": 4}),
    "refrescos": ("nevera_vertical", 0.78, 0.80, {"tipo": "refrescos", "color": "rojo"}),
}


def counter(x, y, w, parts, wood):
    parts.append(prim.box(w, 0.50, 0.90, center=(x, y, CURB + 0.45)))
    wood.append(prim.box(w + 0.08, 0.60, 0.04, center=(x, y, CURB + 0.92)))
    wood.append(prim.box(w - 0.10, 0.012, 0.52, center=(x, y - 0.256, CURB + 0.46)))


def shelving(x, y, length, depth, along_y, levels, r, parts, goods):
    """Open shelf unit against a wall, stocked with boxes and jars in three colours."""
    for k in range(levels):
        z = CURB + 0.25 + k * 0.42
        size = (depth, length, 0.025) if along_y else (length, depth, 0.025)
        parts.append(prim.box(size[0], size[1], size[2], center=(x, y, z)))
        pos = -0.5 * length + 0.05
        while pos < 0.5 * length - 0.12:
            w = r.uniform(0.07, 0.16)
            h = r.uniform(0.10, 0.30)
            c = (x, y + pos + 0.5 * w) if along_y else (x + pos + 0.5 * w, y)
            g = r.integers(0, 2)
            if r.chance(0.35):
                goods[g].append(prim.cylinder(0.45 * w, h, segments=8, z0=z + 0.012).translated(c[0], c[1], 0.0))
            else:
                bx = (depth * 0.7, w * 0.9) if along_y else (w * 0.9, depth * 0.7)
                goods[g].append(prim.box(bx[0], bx[1], h, center=(c[0], c[1], z + 0.012 + 0.5 * h)))
            pos += w + 0.015
    for s in (-0.5, 0.0, 0.5):
        c = (x, y + s * length) if along_y else (x + s * length, y)
        parts.append(prim.box(0.03, 0.03, 0.42 * levels, center=(c[0], c[1], CURB + 0.21 * levels)))


def build(p, rng):
    asm = Assembly()
    W, D = p.ancho, p.fondo
    hw = 0.5 * W
    parts, wood, goods = [], [], [[], [], []]
    r = rng.child("surtido")
    open_front = p.apertura_1 > 0.35 or (p.n_vanos == 2 and p.apertura_2 > 0.35)
    colours = ("plastico_rojo", "plastico_amarillo", "plastico_verde")
    uses = []
    if p.giro == "rosticeria":
        counter(hw - 1.05, 1.45, 1.40, parts, wood)
        for k in range(9):
            g = k % 3
            goods[g].append(
                prim.cylinder(0.055, 0.11 + 0.03 * g, segments=10, z0=CURB + 0.94).translated(
                    hw - 1.6 + 0.13 * k, 1.40, 0.0
                )
            )
        shelving(0.0, D - 0.33, W - 0.6, 0.26, False, 4, r, parts, goods)
        uses.append(("rosticero", "rosticero", (-hw + 0.98, 0.55, CURB), {"ancho": 1.45}))
        if open_front:
            uses.append(("asador_carbon", "asador", (hw - 0.92, -0.80, CURB), {"ancho": 1.30, "pollos": 10}))
    elif p.giro == "carniceria":
        length = min(2.5, W - 1.7)
        uses.append(("vitrina_carnicera", "vitrina", (-hw + 0.30 + 0.5 * length, 0.95, CURB), {"largo": length}))
        uses.append(("tronco_carnicero", "tronco", (hw - 0.85, 2.40, CURB), {}))
        colours = ("carne_roja", "carne_grasa", "carne_roja")
        zr = CURB + 2.15
        parts.append(prim.rod([(-hw + 0.15, D - 0.60, zr), (hw - 0.15, D - 0.60, zr)], 0.018, sides=8))
        n = int((W - 0.8) / 0.34)
        for k in range(n):
            x = -hw + 0.4 + k * 0.34
            parts.append(
                prim.rod(
                    [
                        (x, D - 0.60, zr),
                        (x, D - 0.60, zr - 0.10),
                        (x + 0.03, D - 0.60, zr - 0.13),
                        (x + 0.04, D - 0.60, zr - 0.10),
                    ],
                    0.006,
                    sides=5,
                )
            )
            ln = r.uniform(0.30, 0.65)
            cut = prim.lathe(
                [(0.0, 0.0), (0.06, 0.06 * ln), (0.11, 0.45 * ln), (0.08, 0.8 * ln), (0.0, ln)], segments=8
            ).scaled(1.0, 0.55, 1.0)
            goods[k % 3].append(cut.translated(x, D - 0.60, zr - 0.11 - ln))
        counter(hw - 0.75, D - 0.50, 0.90, parts, wood)
        if open_front:
            uses.append(("cazo_carnitas", "cazo", (hw - 0.75, -0.80, CURB), {"diametro": 0.75}))
    else:
        counter(-0.22 * W, 1.15, 0.40 * W, parts, wood)
        shelving(0.0, D - 0.33, W - 0.6, 0.30, False, 5, r, parts, goods)
        for s in (-1.0, 1.0):
            shelving(s * (hw - 0.32), 0.5 * (D + 0.9), D - 1.9, 0.28, True, 5, r, parts, goods)
        if open_front:
            for k, x in enumerate((hw - 0.50, hw - 1.05)):
                # Open slatted fruit crate
                for dz in (0.05, 0.15, 0.25):
                    for sy in (-0.17, 0.17):
                        wood.append(prim.box(0.48, 0.015, 0.075, center=(x, -0.45 + sy, CURB + dz)))
                    for sx in (-0.23, 0.23):
                        wood.append(prim.box(0.015, 0.34, 0.075, center=(x + sx, -0.45, CURB + dz)))
                wood.append(prim.box(0.46, 0.34, 0.02, center=(x, -0.45, CURB + 0.27)))
                for _ in range(22):
                    fruit = prim.lathe(
                        [(0.0, -0.045), (0.04, -0.025), (0.047, 0.01), (0.025, 0.04), (0.0, 0.042)], segments=8
                    )
                    goods[k + r.integers(0, 1)].append(
                        fruit.translated(
                            x + r.uniform(-0.19, 0.19),
                            -0.45 + r.uniform(-0.13, 0.13),
                            CURB + 0.33 + r.uniform(-0.01, 0.04) * math.cos(r.uniform(0.0, 1.0)),
                        )
                    )

    asm.part("mobiliario", merge(*parts), "acero_pintado_blanco" if p.giro != "carniceria" else "acero_inoxidable")
    asm.part("cubiertas", merge(*wood), "madera_cimbra", parent="mobiliario")
    for k in range(3):
        mesh = merge(*goods[k]) if goods[k] else prim.box(0.01, 0.01, 0.01, center=(0.0, D - 0.3, CURB + 0.01))
        asm.part("productos", mesh, colours[k], instance=k, parent="mobiliario")
    asm.use(
        "local_comercial",
        name="local",
        parent="mobiliario",
        params={
            "ancho": W,
            "fondo": D,
            "n_vanos": p.n_vanos,
            "tipo_cortina": p.tipo_cortina,
            "apertura_1": p.apertura_1,
            "apertura_2": p.apertura_2,
            "toldo": p.toldo,
            "extension": p.extension,
            "color_toldo": p.color_toldo,
            "acabado": p.acabado,
            "color_anuncio": p.color_anuncio,
        },
    )
    for asset_id, name, at, params in uses:
        asm.use(asset_id, name=name, at=at, params=params, parent="mobiliario")
    if p.nevera != "ninguna":
        asset_id, width, depth, extra = FREEZERS[p.nevera]
        asm.use(
            asset_id,
            name="nevera",
            at=(-hw + 0.30 + 0.5 * width, -depth - 0.04, CURB),
            parent="mobiliario",
            params=extra,
        )
    if p.caballete:
        asm.use(
            "letrero_caballete",
            name="caballete",
            at=(0.0, -1.20, CURB),
            rot=(0.0, 0.0, 8.0),
            parent="mobiliario",
            params={},
        )
    if p.anuncio == "bandera":
        asm.use(
            "anuncio_lona",
            name="anuncio",
            at=(hw - 0.06, -0.001, CURB + 3.0),
            parent="mobiliario",
            params={"montaje": "bandera", "ancho": 1.1, "alto": 0.75, "color": p.color_toldo},
        )
    elif p.anuncio == "azotea":
        asm.use(
            "anuncio_lona",
            name="anuncio",
            at=(0.0, 0.4, CURB + 4.15),
            parent="mobiliario",
            params={"montaje": "azotea", "ancho": W - 1.0, "alto": 1.0, "color": p.color_toldo},
        )
    if p.rotulos > 0.0:
        asm.use(
            "rotulos_muro",
            name="rotulos",
            at=(-hw - 0.001, 0.5 * D, CURB),
            rot=(0.0, 0.0, -90.0),
            parent="mobiliario",
            params={"ancho": D - 0.4, "alto": 3.0, "densidad": p.rotulos, "estilo": "mixto"},
        )
    asm.socket("SOCKET_cliente", (0.0, -1.2, CURB))
    return asm
