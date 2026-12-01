# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Local comercial de barrio: shopfront module with one to three openings, roller shutters, shade and a blank
sign panel, over its own strip of sidewalk. Shutters and canopy come from other assets through ``[[uses]]``.

Front facade on the plane y = 0 facing −Y, centred on x = 0; the shop floor is level with the sidewalk top.
"""

from mxp.recipe import Assembly, Bool, Choice, Float, Int, Params, merge, prim

PARAMS = Params(
    ancho=Float(4.0, min=2.5, max=10.0, unit="m", label=("Frente", "Frontage")),
    fondo=Float(4.0, min=2.5, max=8.0, unit="m", label=("Fondo", "Depth")),
    alto_vano=Float(2.50, min=2.20, max=3.20, unit="m", label=("Alto de los vanos", "Opening height")),
    n_vanos=Int(1, min=1, max=3, label=("Número de vanos", "Openings")),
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
    apertura_3=Float(0.0, min=0.0, max=1.0, label=("Apertura vano 3", "Opening 3 open fraction")),
    caja=Bool(True, label=("Caja cubre rollo", "Roll hood")),
    color_cortina=Choice(
        "galvanizada",
        ["galvanizada", "blanco", "gris", "rojo", "verde", "azul", "cafe", "negro"],
        label=("Color de cortina", "Shutter colour"),
        option_labels={
            "galvanizada": ("Galvanizada", "Galvanised"),
            "blanco": ("Blanco", "White"),
            "gris": ("Gris", "Grey"),
            "rojo": ("Rojo", "Red"),
            "verde": ("Verde", "Green"),
            "azul": ("Azul", "Blue"),
            "cafe": ("Café", "Brown"),
            "negro": ("Negro", "Black"),
        },
    ),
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
    vuelo=Float(1.10, min=0.50, max=1.60, unit="m", label=("Vuelo del techado", "Shade projection")),
    postes=Bool(False, label=("Postes en el tejabán", "Posts under sheet roof")),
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

WALL = 0.15
PIER = 0.22
CURB = 0.15
SIDEWALK = 1.60


def build(p, rng):
    asm = Assembly()
    W, D, Hv = p.ancho, p.fondo, p.alto_vano
    hw = 0.5 * W
    top = CURB + Hv + 1.35
    ceiling = CURB + Hv + 0.75
    n = p.n_vanos
    vw = (W - (n + 1) * PIER) / n
    walls = []
    for i in range(n + 1):
        x = -hw + 0.5 * PIER + i * (vw + PIER)
        walls.append(prim.box(PIER, WALL, Hv, center=(x, 0.5 * WALL, CURB + 0.5 * Hv)))
    walls.append(prim.box(W, WALL, top - CURB - Hv, center=(0.0, 0.5 * WALL, 0.5 * (top + CURB + Hv))))
    for s in (-1.0, 1.0):
        walls.append(
            prim.box(
                WALL, D - WALL, ceiling - CURB, center=(s * (hw - 0.5 * WALL), 0.5 * (D + WALL), 0.5 * (ceiling + CURB))
            )
        )
    walls.append(prim.box(W - 2 * WALL, WALL, ceiling - CURB, center=(0.0, D - 0.5 * WALL, 0.5 * (ceiling + CURB))))
    asm.part("muros", merge(*walls), p.acabado)
    slabs = [
        prim.box(W, D, CURB, center=(0.0, 0.5 * D, 0.5 * CURB)),
        prim.box(W, SIDEWALK, CURB, center=(0.0, -0.5 * SIDEWALK, 0.5 * CURB)),
        prim.box(W, D - WALL, 0.12, center=(0.0, 0.5 * (D + WALL), ceiling + 0.06)),
        prim.box(W + 0.06, WALL + 0.06, 0.07, center=(0.0, 0.5 * WALL, top + 0.035)),  # coping
    ]
    asm.part("losas", merge(*slabs), "concreto_aparente", parent="muros")
    # Painted dado on the piers and the sign frame
    dado = []
    for i in range(n + 1):
        x = -hw + 0.5 * PIER + i * (vw + PIER)
        side = 0.0 if 0 < i < n else (-0.03 if i == 0 else 0.03)
        dado.append(prim.box(PIER - 0.06, 0.008, 0.80, center=(x + side, -0.004, CURB + 0.40)))
    sw, sh = W - 0.30, 0.62
    zs = CURB + Hv + 0.88
    for z in (zs - 0.5 * sh - 0.02, zs + 0.5 * sh + 0.02):
        dado.append(prim.box(sw + 0.08, 0.05, 0.035, center=(0.0, -0.025, z)))
    for s in (-1.0, 1.0):
        dado.append(prim.box(0.035, 0.05, sh + 0.04, center=(s * (0.5 * sw + 0.022), -0.025, zs)))
    asm.part("detalle", merge(*dado), "acero_pintado_cafe", parent="muros")
    asm.part(
        "anuncio", prim.box(sw, 0.025, sh, center=(0.0, -0.014, zs)), "acero_pintado_" + p.color_anuncio, parent="muros"
    )

    openings = (p.apertura_1, p.apertura_2, p.apertura_3)
    for i in range(n):
        x = -hw + PIER + 0.5 * vw + i * (vw + PIER)
        asm.use(
            "cortina_metalica",
            name="cortina",
            instance=i,
            at=(x, 0.02, CURB),
            parent="muros",
            params={
                "ancho": vw,
                "alto": Hv,
                "tipo": p.tipo_cortina,
                "apertura": openings[i],
                "caja": p.caja,
                "color": p.color_cortina,
            },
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
                "vuelo": p.vuelo,
                "altura": Hv + 0.42,
                "extension": p.extension,
                "color": p.color_toldo,
                "postes": p.postes,
            },
        )
    asm.socket("SOCKET_interior", (0.0, 0.5 * D, CURB))
    asm.socket("SOCKET_banqueta", (0.0, -0.8, CURB))
    asm.socket("SOCKET_anuncio", (0.0, -0.03, zs))
    return asm
