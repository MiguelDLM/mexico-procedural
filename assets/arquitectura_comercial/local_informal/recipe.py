# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Local informal: the ground-floor room of a house turned into a shop that serves through a barred window,
with a sheet-metal door, walls covered in advertising, vertical ice / water-jug freezers on the sidewalk, an
A-frame sign and, optionally, a canvas sign and a front shade (none by default).

Front facade on the plane y = 0 facing −Y, centred on x = 0; floor level with the sidewalk top (z = CURB).
"""

from mxp.recipe import Assembly, Bool, Choice, Float, Params, hinge, merge, prim

NEVERA = ["ninguna", "hielo", "garrafones", "refrescos"]
NEVERA_LABELS = {
    "ninguna": ("Ninguna", "None"),
    "hielo": ("Hielo", "Ice"),
    "garrafones": ("Garrafones", "Water jugs"),
    "refrescos": ("Refrescos", "Soft drinks"),
}

PARAMS = Params(
    ancho=Float(4.4, min=3.6, max=7.0, unit="m", label=("Frente", "Frontage")),
    fondo=Float(3.2, min=2.5, max=6.0, unit="m", label=("Fondo", "Depth")),
    alto=Float(2.80, min=2.40, max=3.40, unit="m", label=("Altura de muro", "Wall height")),
    acabado=Choice(
        "aplanado_pintado",
        [
            "aplanado_pintado",
            "aplanado_amarillo",
            "aplanado_azul",
            "aplanado_verde",
            "aplanado_rosa",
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
            "tabique_rojo": ("Tabique", "Brick"),
            "block_gris": ("Block", "Block"),
        },
    ),
    color_herreria=Choice(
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
    ventanilla=Bool(True, label=("Ventanilla de servicio", "Serving hatch")),
    vidrio=Bool(False, label=("Vidrio corredizo", "Sliding glass")),
    ventana_abierta=Float(1.0, min=0.0, max=1.0, label=("Apertura de la ventana", "Window opening")),
    con_puerta=Bool(True, label=("Puerta de lámina", "Sheet door")),
    puerta_abierta=Float(0.0, min=0.0, max=1.0, label=("Apertura de la puerta", "Door opening")),
    rotulos=Float(0.7, min=0.0, max=1.0, label=("Rótulos en muro", "Wall advertising")),
    paleta=Choice(
        "calida",
        ["calida", "fria", "viva"],
        label=("Paleta de rótulos", "Sign palette"),
        option_labels={"calida": ("Cálida", "Warm"), "fria": ("Fría", "Cool"), "viva": ("Viva", "Vivid")},
    ),
    nevera_1=Choice("refrescos", NEVERA, label=("Nevera 1", "Freezer 1"), option_labels=NEVERA_LABELS),
    nevera_2=Choice("ninguna", NEVERA, label=("Nevera 2", "Freezer 2"), option_labels=NEVERA_LABELS),
    neveras_abiertas=Float(0.0, min=0.0, max=1.0, label=("Puertas de neveras abiertas", "Freezer doors open")),
    caballete=Bool(True, label=("Letrero de caballete", "A-frame sign")),
    anuncio=Choice(
        "ninguno",
        ["ninguno", "pared", "bandera", "azotea"],
        label=("Anuncio de lona", "Canvas sign"),
        option_labels={
            "ninguno": ("Ninguno", "None"),
            "pared": ("Sobre el muro", "On the wall"),
            "bandera": ("Bandera", "Flag"),
            "azotea": ("Azotea", "Rooftop"),
        },
    ),
    color_anuncio=Choice(
        "roja",
        ["roja", "azul", "amarilla", "verde", "blanca"],
        label=("Color del anuncio", "Canvas sign colour"),
        option_labels={
            "roja": ("Roja", "Red"),
            "azul": ("Azul", "Blue"),
            "amarilla": ("Amarilla", "Yellow"),
            "verde": ("Verde", "Green"),
            "blanca": ("Blanca", "White"),
        },
    ),
    anuncio_encendido=Bool(False, label=("Anuncio encendido", "Sign lit")),
    toldo=Choice(
        "ninguno",
        ["ninguno", "retractil", "capota", "lona", "lamina", "marquesina"],
        label=("Techado al frente", "Front shade"),
        option_labels={
            "ninguno": ("Sin techado", "None"),
            "retractil": ("Enrollable", "Retractable"),
            "capota": ("Capota fija", "Fixed hood"),
            "lona": ("Lona fija", "Fixed canvas"),
            "lamina": ("Lámina", "Sheet roof"),
            "marquesina": ("Marquesina", "Concrete slab"),
        },
    ),
    extension=Float(1.0, min=0.0, max=1.0, label=("Extensión del toldo", "Awning extension")),
    color_toldo=Choice(
        "azul",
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
)

WALL = 0.15
# Outside stock: asset, width, depth, params
FREEZERS = {
    "hielo": ("maquina_hielo", 1.22, 0.76, {}),
    "garrafones": ("rack_garrafones", 0.68, 0.56, {"columnas": 2, "niveles": 4}),
    "refrescos": ("nevera_vertical", 0.78, 0.80, {"tipo": "refrescos", "color": "rojo"}),
}
CURB = 0.15
SIDEWALK = 1.60
SILL = 1.00
WIN_H = 1.00
DOOR_W = 0.95
DOOR_H = 2.05
FRAME = 0.05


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
    W, D = p.ancho, p.fondo
    hw = 0.5 * W
    top = CURB + p.alto
    parapet = 0.30
    margin = 0.20
    xd = hw - margin - 0.5 * DOOR_W if p.con_puerta else None
    win_w = 1.10
    xv = (xd - 0.5 * DOOR_W - 0.30 - 0.5 * win_w - FRAME) if p.con_puerta else hw - margin - 0.5 * win_w - FRAME
    ow = win_w + 2 * FRAME
    holes = [(xv - 0.5 * ow, xv + 0.5 * ow, CURB + SILL, CURB + SILL + WIN_H + FRAME)]
    if p.con_puerta:
        holes.append((xd - 0.5 * DOOR_W, xd + 0.5 * DOOR_W, CURB, CURB + DOOR_H))
    boxes = [
        prim.box(b[1] - b[0], WALL, b[3] - b[2], center=(0.5 * (b[0] + b[1]), 0.5 * WALL, 0.5 * (b[2] + b[3])))
        for b in wall_pieces(-hw, hw, CURB, top + parapet, holes)
    ]
    for s in (-1.0, 1.0):
        boxes.append(
            prim.box(WALL, D - WALL, p.alto, center=(s * (hw - 0.5 * WALL), 0.5 * (D + WALL), CURB + 0.5 * p.alto))
        )
    boxes.append(prim.box(W - 2 * WALL, WALL, p.alto, center=(0.0, D - 0.5 * WALL, CURB + 0.5 * p.alto)))
    asm.part("muros", merge(*boxes), p.acabado)
    slabs = [
        prim.box(W, D, CURB, center=(0.0, 0.5 * D, 0.5 * CURB)),
        prim.box(W, SIDEWALK, CURB, center=(0.0, -0.5 * SIDEWALK, 0.5 * CURB)),
        prim.box(W, D - WALL, 0.12, center=(0.0, 0.5 * (D + WALL), top + 0.06)),
        prim.box(W + 0.06, WALL + 0.06, 0.06, center=(0.0, 0.5 * WALL, top + parapet + 0.03)),
    ]
    asm.part("losas", merge(*slabs), "concreto_aparente", parent="muros")

    # Serving window
    asm.use(
        "ventana_atencion",
        name="ventana",
        at=(xv, 0.0, CURB + SILL - 0.09),
        parent="muros",
        params={
            "ancho": win_w,
            "alto": WIN_H,
            "ventanilla": p.ventanilla,
            "vidrio": p.vidrio,
            "abierta": p.ventana_abierta,
            "color": p.color_herreria,
            "reja": "barrotes",
        },
    )
    # Sheet door hinged on the right jamb, opening outwards
    if p.con_puerta:
        hx = xd + 0.5 * DOOR_W
        leaf = merge(
            prim.box(DOOR_W - 0.02, 0.04, DOOR_H - 0.02, center=(-0.5 * DOOR_W, -0.02, 0.5 * DOOR_H)),
            prim.box(DOOR_W - 0.16, 0.012, 0.50, center=(-0.5 * DOOR_W, -0.046, DOOR_H * 0.70)),
            prim.box(DOOR_W - 0.16, 0.012, 0.50, center=(-0.5 * DOOR_W, -0.046, DOOR_H * 0.28)),
            prim.box(0.04, 0.03, 0.14, center=(-DOOR_W + 0.09, -0.06, 0.5 * DOOR_H)),
        )
        asm.part(
            "puerta",
            leaf,
            "acero_pintado_" + p.color_herreria,
            at=(hx, 0.0, CURB),
            rot=(0.0, 0.0, 100.0 * p.puerta_abierta),
            parent="muros",
            joint=hinge((0.0, 0.0, 1.0), 0.0, 105.0),
        )
    # Advertising on the blank wall section and in the band above the openings
    left_w = (xv - 0.5 * ow) - (-hw) - 0.12
    if p.rotulos > 0.0:
        if left_w > 0.7:
            asm.use(
                "rotulos_muro",
                name="rotulos_lado",
                at=(-hw + 0.06 + 0.5 * left_w, -0.001, CURB),
                parent="muros",
                params={
                    "ancho": left_w,
                    "alto": CURB + 0 + p.alto - 0.2,
                    "densidad": p.rotulos,
                    "estilo": "mixto",
                    "paleta": p.paleta,
                },
            )
        band0 = CURB + max(DOOR_H, SILL + WIN_H + FRAME) + 0.15
        band_h = top + parapet - band0 - 0.04
        if p.anuncio != "pared" and band_h > 0.5:
            asm.use(
                "rotulos_muro",
                name="rotulos_alto",
                at=(0.0, -0.001, band0),
                parent="muros",
                params={
                    "ancho": W - 0.4,
                    "alto": band_h,
                    "densidad": p.rotulos * 0.8,
                    "estilo": "pintado",
                    "paleta": p.paleta,
                },
            )
    # Canvas sign
    if p.anuncio != "ninguno":
        sign = {
            "pared": ("pared", W - 0.5, 0.80, (0.0, -0.001, top - 0.05), 0.0),
            "bandera": ("bandera", 1.10, 0.75, (hw - 0.06, -0.001, top - 0.6), 0.0),
            "azotea": ("azotea", W - 1.0, 1.00, (0.0, 0.40, top + 0.12), 0.0),
        }[p.anuncio]
        asm.use(
            "anuncio_lona",
            name="anuncio",
            at=sign[3],
            parent="muros",
            params={
                "montaje": sign[0],
                "ancho": sign[1],
                "alto": sign[2],
                "color": p.color_anuncio,
                "encendido": p.anuncio_encendido,
                "lamparas": True,
            },
        )
    # Freezers and racks on the sidewalk, backs to the wall
    x = -hw + 0.30
    for i, kind in enumerate((p.nevera_1, p.nevera_2)):
        if kind == "ninguna":
            continue
        asset_id, width, depth, extra = FREEZERS[kind]
        params = dict(extra)
        if asset_id != "rack_garrafones":
            params["abierta"] = p.neveras_abiertas
        if asset_id in ("maquina_hielo", "nevera_vertical"):
            params["iluminado"] = p.anuncio_encendido
        x += 0.5 * width
        asm.use(asset_id, name="nevera", instance=i, at=(x, -depth - 0.04, CURB), parent="muros", params=params)
        x += 0.5 * width + 0.10
    if p.caballete:
        asm.use(
            "letrero_caballete",
            name="caballete",
            at=(xv + 0.35, -1.15, CURB),
            rot=(0.0, 0.0, -9.0),
            parent="muros",
            params={"color": "blanco", "color_franja": "azul"},
        )
    if p.toldo != "ninguno":
        asm.use(
            "toldo_local",
            name="toldo",
            at=(0.0, 0.0, CURB),
            parent="muros",
            params={
                "tipo": p.toldo,
                "ancho": W - 0.10,
                "vuelo": 1.2,
                "altura": 2.55,
                "extension": p.extension,
                "color": p.color_toldo,
                "postes": False,
            },
        )
    asm.socket("SOCKET_interior", (0.0, 0.5 * D, CURB))
    asm.socket("SOCKET_cliente", (xv, -1.2, CURB))
    return asm
