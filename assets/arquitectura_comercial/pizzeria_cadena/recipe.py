# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Pizzería de cadena: the small two-tone franchise take-away building of a pizza chain: glass storefront with a
glass door and a short canopy, a tall coloured parapet carrying a big blank sign panel, rooftop units and an
optional pylon sign. Brand-free: the sign faces are blank slots in a chosen palette. Front on the plane y = 0
facing −Y, centred on x = 0; sidewalk strip in front, floor level with its top.
"""

from mxp.recipe import Assembly, Bool, Choice, Float, Params, hinge, merge, prim

PARAMS = Params(
    ancho=Float(8.5, min=6.0, max=14.0, unit="m", label=("Frente", "Frontage")),
    fondo=Float(9.0, min=6.0, max=16.0, unit="m", label=("Fondo", "Depth")),
    alto=Float(3.6, min=3.0, max=5.0, unit="m", label=("Altura de planta baja", "Ground floor height")),
    puerta_abierta=Float(0.0, min=0.0, max=1.0, label=("Apertura de la puerta", "Door opening")),
    principal=Choice(
        "naranja",
        ["naranja", "rojo", "azul", "verde", "amarillo"],
        label=("Color principal", "Main colour"),
        option_labels={
            "naranja": ("Naranja", "Orange"),
            "rojo": ("Rojo", "Red"),
            "azul": ("Azul", "Blue"),
            "verde": ("Verde", "Green"),
            "amarillo": ("Amarillo", "Yellow"),
        },
    ),
    iluminado=Bool(False, label=("Anuncio iluminado", "Lit sign")),
    pilon=Bool(True, label=("Anuncio de pilón", "Pylon sign")),
)

CURB = 0.15
SIDEWALK = 2.0
WALL = 0.25
DOOR_W = 1.10
DOOR_H = 2.20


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
    parapet = 2.2
    paint = "acero_pintado_" + p.principal
    # Storefront: wide glazed opening with the door at the right
    gx0, gx1 = -hw + 0.8, hw - 0.8
    holes = [(gx0, gx1, CURB + 0.20, CURB + 2.90)]
    boxes = [
        prim.box(b[1] - b[0], WALL, b[3] - b[2], center=(0.5 * (b[0] + b[1]), 0.5 * WALL, 0.5 * (b[2] + b[3])))
        for b in wall_pieces(-hw, hw, CURB, top + parapet, holes)
    ]
    for s in (-1.0, 1.0):
        boxes.append(
            prim.box(
                WALL,
                D - WALL,
                top - CURB + 0.6,
                center=(s * (hw - 0.5 * WALL), 0.5 * (D + WALL), CURB + 0.5 * (top - CURB + 0.6)),
            )
        )
    boxes.append(
        prim.box(W - 2 * WALL, WALL, top - CURB + 0.6, center=(0.0, D - 0.5 * WALL, CURB + 0.5 * (top - CURB + 0.6)))
    )
    asm.part("muros", merge(*boxes), "aplanado_pintado")
    asm.part(
        "losas",
        merge(
            prim.box(W, D, CURB, center=(0.0, 0.5 * D, 0.5 * CURB)),
            prim.box(W, SIDEWALK, CURB, center=(0.0, -0.5 * SIDEWALK, 0.5 * CURB)),
            prim.box(W, D - WALL, 0.15, center=(0.0, 0.5 * (D + WALL), top + 0.075)),
            prim.box(W + 0.08, 0.14, 0.10, center=(0.0, 0.07, top + parapet + 0.05)),
        ),
        "concreto_aparente",
        parent="muros",
    )
    # Coloured parapet face and a darker band
    asm.part(
        "fachada_color",
        merge(
            prim.box(W - 0.2, 0.04, parapet - 0.25, center=(0.0, -0.02, top + 0.5 * (parapet - 0.25) + 0.05)),
            prim.box(W - 0.2, 0.05, 0.12, center=(0.0, -0.025, top - 0.06)),
        ),
        paint,
        parent="muros",
    )
    sw, sh = W * 0.62, parapet * 0.62
    sz = top + 0.05 + 0.5 * (parapet - 0.25)
    asm.part(
        "anuncio",
        prim.box(sw, 0.06, sh, center=(0.0, -0.07, sz)),
        "acrilico_luminoso" if p.iluminado else "plastico_blanco",
        parent="muros",
    )
    asm.part(
        "marco_anuncio",
        merge(
            *[prim.box(sw + 0.16, 0.08, 0.08, center=(0.0, -0.07, sz + s * (0.5 * sh + 0.04))) for s in (-1.0, 1.0)],
            *[prim.box(0.08, 0.08, sh, center=(s * (0.5 * sw + 0.04), -0.07, sz)) for s in (-1.0, 1.0)],
        ),
        "acero_pintado_negro",
        parent="muros",
    )
    # Glazing: mullions and one pane per bay (the door bay is its own hinged leaf)
    bays = 4
    glass, frames = [], []
    door_x0 = gx1 - DOOR_W - 0.05
    z0, z1 = CURB + 0.20, CURB + 2.90
    for k in range(bays + 1):
        x = gx0 + k * (door_x0 - gx0) / bays
        frames.append(prim.box(0.06, 0.08, z1 - z0, center=(x, 0.06, 0.5 * (z0 + z1))))
    for z in (z0, CURB + 0.90, z1 - 0.06, CURB + DOOR_H + 0.1):
        frames.append(prim.box(gx1 - gx0, 0.08, 0.06, center=(0.5 * (gx0 + gx1), 0.06, z)))
    for k in range(bays):
        xa = gx0 + k * (door_x0 - gx0) / bays
        xb = gx0 + (k + 1) * (door_x0 - gx0) / bays
        glass.append(prim.box(xb - xa - 0.06, 0.012, z1 - z0 - 0.12, center=(0.5 * (xa + xb), 0.06, 0.5 * (z0 + z1))))
    glass.append(
        prim.box(
            DOOR_W + 0.05,
            0.012,
            z1 - CURB - DOOR_H - 0.2,
            center=(door_x0 + 0.5 * (DOOR_W + 0.05), 0.06, 0.5 * (z1 + CURB + DOOR_H + 0.1)),
        )
    )
    frames.append(prim.box(0.06, 0.08, z1 - z0, center=(gx1, 0.06, 0.5 * (z0 + z1))))
    asm.part("marcos", merge(*frames), "aluminio_liso", parent="muros")
    asm.part("vitrinas", merge(*glass), "vidrio_vitrina", parent="muros")
    leaf = merge(
        prim.box(DOOR_W - 0.02, 0.05, 0.08, center=(0.5 * (DOOR_W - 0.02), 0.0, 0.04)),
        prim.box(DOOR_W - 0.02, 0.05, 0.08, center=(0.5 * (DOOR_W - 0.02), 0.0, DOOR_H - 0.04)),
        prim.box(0.08, 0.05, DOOR_H, center=(0.04, 0.0, 0.5 * DOOR_H)),
        prim.box(0.08, 0.05, DOOR_H, center=(DOOR_W - 0.06, 0.0, 0.5 * DOOR_H)),
        prim.box(0.03, 0.04, 0.45, center=(DOOR_W - 0.12, -0.05, 0.5 * DOOR_H)),
    )
    leaf_glass = prim.box(DOOR_W - 0.2, 0.012, DOOR_H - 0.2, center=(0.5 * (DOOR_W - 0.02), 0.0, 0.5 * DOOR_H))
    at = (door_x0 + 0.02, 0.06, CURB + 0.20)
    ang = -95.0 * p.puerta_abierta
    asm.part(
        "puerta",
        leaf,
        "aluminio_liso",
        at=at,
        rot=(0.0, 0.0, ang),
        parent="muros",
        joint=hinge((0.0, 0.0, 1.0), -100.0, 0.0),
    )
    asm.part("vidrio_puerta", leaf_glass, "vidrio_vitrina", at=at, rot=(0.0, 0.0, ang), parent="puerta")
    # Canopy over the storefront
    asm.part(
        "marquesina",
        merge(
            prim.box(W - 0.6, 1.0, 0.10, center=(0.0, -0.5, CURB + 3.15)),
            prim.box(W - 0.6, 0.06, 0.25, center=(0.0, -1.0, CURB + 3.20)),
        ),
        paint,
        parent="muros",
    )
    # Rooftop equipment
    units = []
    for x in (-0.3 * W, 0.0, 0.25 * W):
        units.append(prim.box(1.2, 1.0, 0.8, center=(x, 0.6 * D, top + 0.15 + 0.4)))
        units.append(prim.cylinder(0.35, 0.05, segments=12, z0=top + 0.15 + 0.8).translated(x, 0.6 * D, 0.0))
    asm.part("equipos", merge(*units), "acero_pintado_gris", parent="muros")
    if p.pilon:
        asm.use(
            "anuncio_lona",
            name="pilon",
            at=(-hw + 0.6, -1.4, CURB),
            parent="muros",
            params={
                "montaje": "poste",
                "ancho": 1.1,
                "alto": 1.6,
                "alto_poste": 3.2,
                "color": "roja" if p.principal in ("rojo", "naranja") else "azul",
                "doble_cara": True,
                "encendido": p.iluminado,
                "lamparas": True,
            },
        )
    asm.socket("SOCKET_interior", (0.0, 0.5 * D, CURB))
    asm.socket("SOCKET_banqueta", (0.0, -1.0, CURB))
    asm.socket("SOCKET_anuncio", (0.0, -0.10, sz))
    return asm
