# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Casa yucateca: the single-storey street-front house of Yucatán: a high flat facade with two tall barred windows
and a central double door under a moulded cornice and parapet, bright lime-wash colour, a cement bench against
the facade and, on the sides, the dry-stone lot wall (albarrada). Bench, grilles, cornice and wall come from other
assets through ``[[uses]]``. Front on the plane y = 0 facing −Y, centred on x = 0; the sidewalk top is z = 0.15.
"""

from mxp.recipe import Assembly, Bool, Choice, Float, Params, hinge, merge, prim

PARAMS = Params(
    ancho=Float(7.0, min=5.0, max=12.0, unit="m", label=("Frente", "Frontage")),
    fondo=Float(8.0, min=4.0, max=14.0, unit="m", label=("Fondo", "Depth")),
    alto=Float(4.3, min=3.5, max=5.5, unit="m", label=("Altura de fachada", "Facade height")),
    acabado=Choice(
        "aplanado_rosa",
        [
            "aplanado_rosa",
            "aplanado_amarillo",
            "aplanado_azul",
            "aplanado_verde",
            "aplanado_pintado",
            "aplanado_terracota",
        ],
        label=("Color a la cal", "Lime-wash colour"),
        option_labels={
            "aplanado_rosa": ("Rosa mexicano", "Pink"),
            "aplanado_amarillo": ("Amarillo", "Yellow"),
            "aplanado_azul": ("Azul", "Blue"),
            "aplanado_verde": ("Verde", "Green"),
            "aplanado_pintado": ("Blanco", "White"),
            "aplanado_terracota": ("Terracota", "Terracotta"),
        },
    ),
    puerta_abierta=Float(0.0, min=0.0, max=1.0, label=("Apertura del portón", "Door opening")),
    banca=Choice(
        "dos",
        ["ninguna", "una", "dos"],
        label=("Bancas de cemento", "Cement benches"),
        option_labels={"ninguna": ("Ninguna", "None"), "una": ("Una", "One"), "dos": ("Dos (una por lado)", "Two")},
    ),
    albarrada=Bool(True, label=("Albarrada a los lados", "Dry-stone side walls")),
    longitud_albarrada=Float(4.0, min=1.0, max=12.0, unit="m", label=("Longitud de albarrada", "Side wall length")),
)

CURB = 0.15
WALL = 0.40
DOOR_W = 1.80
DOOR_H = 3.00
WIN_W = 1.20
WIN_H = 2.10
SILL = 0.80
FRAME = 0.14


SURROUND = [(0.0, 0.0), (0.04, 0.0), (0.04, 0.08), (0.055, 0.09), (0.055, 0.10), (0.02, 0.14), (0.0, 0.14)]


def surround(x0, x1, z0, z1, door):
    """Continuous moulding around an opening (mitred at the corners); doors have no sill bar."""
    if door:
        path = [(x1, 0.0, z0), (x1, 0.0, z1), (x0, 0.0, z1), (x0, 0.0, z0)]
        return prim.sweep(path, SURROUND, up=(0.0, -1.0, 0.0))
    path = [(x0, 0.0, z0), (x1, 0.0, z0), (x1, 0.0, z1), (x0, 0.0, z1)]
    return prim.sweep(path, SURROUND, closed=True, caps=False, up=(0.0, -1.0, 0.0))


def wall_pieces(x0, x1, z0, z1, holes):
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
    wx = 0.5 * W - 1.2 - 0.5 * WIN_W  # window axes at ±wx
    holes = [(-0.5 * DOOR_W, 0.5 * DOOR_W, CURB, CURB + DOOR_H)]
    for s in (-1.0, 1.0):
        holes.append(
            (
                s * (0.5 * W - 1.2 - 0.5 * WIN_W) - 0.5 * WIN_W,
                s * (0.5 * W - 1.2 - 0.5 * WIN_W) + 0.5 * WIN_W,
                CURB + SILL,
                CURB + SILL + WIN_H,
            )
        )
    boxes = [
        prim.box(b[1] - b[0], WALL, b[3] - b[2], center=(0.5 * (b[0] + b[1]), 0.5 * WALL, 0.5 * (b[2] + b[3])))
        for b in wall_pieces(-hw, hw, CURB, top, holes)
    ]
    for s in (-1.0, 1.0):
        boxes.append(
            prim.box(WALL, D - WALL, H - 0.8, center=(s * (hw - 0.5 * WALL), 0.5 * (D + WALL), CURB + 0.5 * (H - 0.8)))
        )
    boxes.append(prim.box(W - 2 * WALL, WALL, H - 0.8, center=(0.0, D - 0.5 * WALL, CURB + 0.5 * (H - 0.8))))
    asm.part("muros", merge(*boxes), p.acabado)
    asm.part(
        "losas",
        merge(
            prim.box(W, D, CURB, center=(0.0, 0.5 * D, 0.5 * CURB)),
            prim.box(W + 3.0, 2.2, CURB, center=(0.0, -1.1, 0.5 * CURB)),
            prim.box(W - 2 * WALL, D - WALL, 0.14, center=(0.0, 0.5 * (D + WALL), CURB + H - 0.8 + 0.07)),
        ),
        "concreto_aparente",
        parent="muros",
    )
    # Frames (white), pilasters, plinth, and a parapet with a moulded cornice
    trim = []
    for h in holes:
        x0, x1, z0, z1 = h
        trim.append(surround(x0, x1, z0, z1, z0 <= CURB + 0.01))
        if z0 > CURB + 0.3:
            trim.append(prim.box(x1 - x0 + 0.36, 0.10, 0.06, center=(0.5 * (x0 + x1), -0.05, z0 - 0.17)))
    for s in (-1.0, 1.0):
        trim.append(prim.box(0.30, 0.06, H, center=(s * (hw - 0.15), -0.03, CURB + 0.5 * H)))
    trim.append(prim.box(W, 0.06, 0.45, center=(0.0, -0.03, CURB + 0.225)))
    asm.part("marcos", merge(*trim), "aplanado_pintado", parent="muros")
    # Double carriage door, hinged at the sides, opening inwards
    ang = 95.0 * p.puerta_abierta
    for i, s in enumerate((-1.0, 1.0)):
        d = -s
        lw = 0.5 * DOOR_W
        leaf = merge(
            prim.box(lw - 0.02, 0.06, DOOR_H - 0.02, center=(d * 0.5 * lw, 0.0, 0.5 * DOOR_H)),
            *[prim.box(lw - 0.20, 0.02, 0.55, center=(d * 0.5 * lw, -0.04, 0.4 + 0.75 * k)) for k in range(4)],
        )
        asm.part(
            "porton",
            leaf,
            "madera_viga",
            at=(s * 0.5 * DOOR_W, 0.15, CURB),
            rot=(0.0, 0.0, s * ang),
            instance=i,
            parent="muros",
            joint=hinge((0.0, 0.0, 1.0), 0.0 if s > 0 else -100.0, 100.0 if s > 0 else 0.0),
        )
    # Windows: barred grilles from herreria_ventana
    for i, s in enumerate((-1.0, 1.0)):
        asm.use(
            "herreria_ventana",
            name="reja",
            instance=i,
            at=(s * wx, 0.0, CURB + SILL),
            parent="muros",
            params={"ancho": WIN_W, "alto": WIN_H, "color": "negro", "patron": "barrotes"},
        )
    # Moulded cornice crowning the facade
    asm.use(
        "entablamento",
        name="cornisa",
        at=(0.0, -0.03, top - 0.35),
        parent="muros",
        params={
            "forma": "recto",
            "largo": W + 0.2,
            "alto": 0.55,
            "dentellones": False,
            "inscripcion": False,
            "piedra": "aplanado_pintado",
        },
    )
    # Benches against the facade and dry-stone lot walls
    if p.banca != "ninguna":
        xs = (-0.5 * W + 0.9 + 0.0,) if p.banca == "una" else (-wx, wx)
        for i, x in enumerate(xs):
            asm.use(
                "banca_cemento",
                name="banca",
                instance=i,
                at=(x, 0.0, CURB),
                parent="muros",
                params={
                    "largo": 2.0,
                    "acabado": "aplanado_pintado" if p.acabado != "aplanado_pintado" else "aplanado_azul",
                    "azulejos": True,
                },
            )
    if p.albarrada:
        for i, s in enumerate((-1.0, 1.0)):
            L = p.longitud_albarrada
            asm.use(
                "muro_piedra",
                name="albarrada",
                instance=i,
                at=(s * (hw + 0.5 * L), 0.5 * 0.55, CURB),
                parent="muros",
                params={"tipo": "albarrada", "longitud": L, "altura": 1.2},
            )
    asm.socket("SOCKET_entrada", (0.0, -1.2, CURB))
    asm.socket("SOCKET_interior", (0.0, 0.5 * D, CURB))
    return asm
