# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Fachada colonial de pueblo mágico: a two-storey street front with a wooden carriage door and barred windows
on the ground floor, wrought-iron balconies with tall doors upstairs, white painted frames and a cornice. The
balconies come from ``balcon_herreria``. Front on the plane y = 0 facing −Y, centred on x = 0, ground on z = 0.
"""

from mxp.recipe import Assembly, Choice, Float, Int, Params, hinge, merge, prim

PARAMS = Params(
    vanos=Int(3, min=2, max=6, label=("Ejes de vanos", "Bays")),
    ancho_eje=Float(2.8, min=2.2, max=4.0, unit="m", label=("Ancho de cada eje", "Bay width")),
    alto_piso=Float(3.6, min=3.0, max=4.5, unit="m", label=("Alto de cada piso", "Storey height")),
    acabado=Choice(
        "aplanado_rojo",
        ["aplanado_rojo", "aplanado_amarillo", "aplanado_pintado", "aplanado_azul", "aplanado_terracota"],
        label=("Color de muro", "Wall colour"),
        option_labels={
            "aplanado_rojo": ("Rojo", "Red"),
            "aplanado_amarillo": ("Amarillo", "Yellow"),
            "aplanado_pintado": ("Blanco", "White"),
            "aplanado_azul": ("Azul", "Blue"),
            "aplanado_terracota": ("Terracota", "Terracotta"),
        },
    ),
    puerta_abierta=Float(0.0, min=0.0, max=1.0, label=("Apertura del portón", "Door opening")),
    balcon_estilo=Choice(
        "volutas",
        ["liso", "volutas", "rombos"],
        label=("Barandal de balcones", "Balcony railing"),
        option_labels={"liso": ("Liso", "Plain"), "volutas": ("Volutas", "Scrolls"), "rombos": ("Rombos", "Diamonds")},
    ),
)

WALL = 0.45
FRAME = 0.12
DOOR_W = 1.60
DOOR_H = 2.90
WIN_W = 1.20
WIN_H = 1.70
SILL = 0.95
UP_W = 1.10
UP_H = 2.60


def holes_for(p):
    W, S = p.ancho_eje, p.alto_piso
    out = []
    n = p.vanos
    mid = n // 2
    for i in range(n):
        cx = -0.5 * n * W + (i + 0.5) * W
        if i == mid:
            out.append((cx - 0.5 * DOOR_W, cx + 0.5 * DOOR_W, 0.0, DOOR_H))
        else:
            out.append((cx - 0.5 * WIN_W, cx + 0.5 * WIN_W, SILL, SILL + WIN_H))
        out.append((cx - 0.5 * UP_W, cx + 0.5 * UP_W, S + 0.15, S + 0.15 + UP_H))
    return out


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
    n, W, S = p.vanos, p.ancho_eje, p.alto_piso
    total = n * W
    hw = 0.5 * total
    top = 2 * S + 0.3
    holes = holes_for(p)
    boxes = [
        prim.box(b[1] - b[0], WALL, b[3] - b[2], center=(0.5 * (b[0] + b[1]), 0.5 * WALL, 0.5 * (b[2] + b[3])))
        for b in wall_pieces(-hw, hw, 0.0, top, holes)
    ]
    boxes.append(prim.box(total, WALL * 0.9, 0.0001 + 0.05, center=(0.0, 0.5 * WALL, S + 0.075)))  # floor line
    asm.part("muros", merge(*boxes), p.acabado)
    trim = []
    for h in holes:
        x0, x1, z0, z1 = h
        trim.append(surround(x0, x1, z0, z1, z0 < 0.01))
        if z0 > 0.5 and z0 < S:  # window sill
            trim.append(prim.box(x1 - x0 + 0.36, 0.10, 0.06, center=(0.5 * (x0 + x1), -0.05, z0 - 0.17)))
    trim.append(prim.box(total + 0.1, 0.10, 0.20, center=(0.0, -0.05, S + 0.1)))  # string course
    for s in (-1.0, 1.0):
        trim.append(prim.box(0.22, 0.06, top, center=(s * (hw - 0.11), -0.03, 0.5 * top)))  # corner pilasters
    asm.part("marcos", merge(*trim), "aplanado_pintado", parent="muros")
    asm.part("zocalo", prim.box(total, 0.04, 0.60, center=(0.0, -0.02, 0.30)), "piedra_caliza", parent="muros")
    # Ground floor: carriage door (two leaves) and window grilles
    mid = n // 2
    cx = -0.5 * n * W + (mid + 0.5) * W
    ang = 95.0 * p.puerta_abierta
    for i, s in enumerate((-1.0, 1.0)):
        d = -s
        lw = 0.5 * DOOR_W
        leaf = merge(
            prim.box(lw - 0.02, 0.06, DOOR_H - 0.02, center=(d * 0.5 * lw, 0.0, 0.5 * DOOR_H)),
            *[prim.box(lw - 0.20, 0.02, 0.5, center=(d * 0.5 * lw, -0.04, 0.5 + 0.7 * k)) for k in range(4)],
        )
        asm.part(
            "porton",
            leaf,
            "madera_viga",
            at=(cx + s * 0.5 * DOOR_W, 0.12, 0.0),
            rot=(0.0, 0.0, -s * ang),
            instance=i,
            parent="muros",
            joint=hinge((0.0, 0.0, 1.0), -100.0 if s > 0 else 0.0, 0.0 if s > 0 else 100.0),
        )
    bars = []
    for i in range(n):
        if i == mid:
            continue
        x = -0.5 * n * W + (i + 0.5) * W
        for k in range(9):
            bars.append(
                prim.box(
                    0.02,
                    0.02,
                    WIN_H,
                    center=(x - 0.5 * WIN_W + 0.06 + k * (WIN_W - 0.12) / 8, -0.05, SILL + 0.5 * WIN_H),
                )
            )
        for z in (SILL + 0.45, SILL + 1.15):
            bars.append(prim.box(WIN_W, 0.02, 0.02, center=(x, -0.05, z)))
    asm.part(
        "rejas",
        merge(*bars) if bars else prim.box(0.01, 0.01, 0.01, center=(0.0, 0.0, 1.0)),
        "acero_pintado_negro",
        parent="muros",
    )
    # Upstairs: tall balcony doors (louvred shutters) and balconies
    shut = []
    for i in range(n):
        x = -0.5 * n * W + (i + 0.5) * W
        for s in (-1.0, 1.0):
            shut.append(
                prim.box(
                    0.5 * UP_W - 0.02, 0.04, UP_H - 0.04, center=(x + s * 0.25 * UP_W, 0.12, S + 0.15 + 0.5 * UP_H)
                )
            )
    asm.part("postigos", merge(*shut), "madera_viga", parent="muros")
    for i in range(n):
        x = -0.5 * n * W + (i + 0.5) * W
        asm.use(
            "balcon_herreria",
            name="balcon",
            instance=i,
            at=(x, -0.0, S - 0.15),
            parent="muros",
            params={"ancho": UP_W + 0.5, "vuelo": 0.60, "estilo": p.balcon_estilo, "color": "negro", "piso": "cantera"},
        )
    asm.use(
        "entablamento",
        name="cornisa",
        at=(0.0, -0.03, top - 0.35),
        parent="muros",
        params={
            "forma": "recto",
            "largo": total + 0.2,
            "alto": 0.55,
            "dentellones": True,
            "inscripcion": False,
            "piedra": "aplanado_pintado",
        },
    )
    asm.socket("SOCKET_calle", (0.0, -1.5, 0.0))
    return asm
