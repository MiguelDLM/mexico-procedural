# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Rack de garrafones: storage racks for 20 L water jugs lying on their sides with the neck towards the front,
as found in purified-water shops and corner stores: tubular steel cradles (orange, tilted slightly towards the
neck) or blue stackable plastic modules. Front on the plane y = 0 facing −Y; the rack stands at z = 0 and is
centred on x = 0, extending towards +Y.
"""

from mxp.recipe import Assembly, Choice, Float, Int, Params, merge, prim, shapes

PARAMS = Params(
    tipo=Choice(
        "tubular",
        ["tubular", "modular"],
        label=("Tipo", "Type"),
        option_labels={
            "tubular": ("Tubular de acero", "Steel tube"),
            "modular": ("Módulos de plástico", "Plastic modules"),
        },
    ),
    columnas=Int(2, min=1, max=4, label=("Columnas", "Columns")),
    niveles=Int(4, min=1, max=5, label=("Niveles", "Levels")),
    llenado=Float(0.85, min=0.0, max=1.0, label=("Llenado", "Fill level")),
    tapa=Choice(
        "naranja",
        ["naranja", "azul", "blanco", "verde"],
        label=("Color de tapa", "Cap colour"),
        option_labels={
            "naranja": ("Naranja", "Orange"),
            "azul": ("Azul", "Blue"),
            "blanco": ("Blanco", "White"),
            "verde": ("Verde", "Green"),
        },
    ),
    plastico=Choice(
        "azul",
        ["azul", "claro"],
        label=("Plástico del garrafón", "Jug plastic"),
        option_labels={"azul": ("Azulado", "Blue tint"), "claro": ("Transparente ámbar", "Clear amber")},
    ),
)

CELL_W = 0.355  # modular rack: two jugs across 0.71 m
PITCH = 0.336  # level spacing (measured on a plastic rack: 1.68 m for five levels)
LEN = 0.433  # jug length lying down
TILT = 3.0  # steel racks: the neck sits lower than the base
PROFILE = [
    (0.0, 0.0),
    (0.100, 0.0),
    (0.119, 0.012),
    (0.125, 0.040),
    (0.117, 0.055),
    (0.117, 0.080),
    (0.122, 0.090),
    (0.122, 0.110),
    (0.116, 0.135),
    (0.116, 0.265),
    (0.122, 0.278),
    (0.122, 0.300),
    (0.108, 0.324),
    (0.070, 0.337),
    (0.036, 0.352),
    (0.027, 0.372),
    (0.027, 0.400),
    (0.0325, 0.404),
    (0.0325, 0.412),
    (0.027, 0.416),
    (0.027, 0.433),
    (0.0, 0.433),
]
R = 0.125


def plate(width, cells_x, cells_z, hole, thick, chamfer):
    """Front/back plate of the modular rack in the xz plane (y = 0): bars around octagonal holes."""
    cell = width / cells_x
    height = cells_z * PITCH
    gz = PITCH - hole
    gx = cell - hole
    parts = [
        prim.box(width, thick, 0.5 * gz, center=(0.0, 0.0, 0.25 * gz)),
        prim.box(width, thick, 0.5 * gz, center=(0.0, 0.0, height - 0.25 * gz)),
    ]
    for k in range(1, cells_z):
        parts.append(prim.box(width, thick, gz, center=(0.0, 0.0, k * PITCH)))
    for k in range(cells_x + 1):
        x = -0.5 * width + k * cell
        if k in (0, cells_x):
            sgn = 1.0 if k == 0 else -1.0
            parts.append(prim.box(0.5 * gx, thick, height, center=(x + sgn * 0.25 * gx, 0.0, 0.5 * height)))
        else:
            parts.append(prim.box(gx, thick, height, center=(x, 0.0, 0.5 * height)))
    for i in range(cells_x):
        for j in range(cells_z):
            cx = -0.5 * width + (i + 0.5) * cell
            cz = (j + 0.5) * PITCH
            for sx in (-1.0, 1.0):
                for sz in (-1.0, 1.0):
                    tri = shapes.ccw([(0.0, 0.0), (-sx * chamfer, 0.0), (0.0, -sz * chamfer)])
                    wedge = prim.extrude(tri, thick, z0=-0.5 * thick).rotated(90.0, 0.0, 0.0)
                    parts.append(wedge.translated(cx + sx * 0.5 * hole, 0.0, cz + sz * 0.5 * hole))
    return parts


def build(p, rng):
    asm = Assembly()
    r = rng.child("llenado")
    nc, nl = p.columnas, p.niveles
    jug = prim.lathe(PROFILE, segments=16)
    cap = prim.lathe([(0.0, 0.0), (0.0345, 0.0), (0.0345, 0.032), (0.030, 0.036), (0.0, 0.036)], segments=10)
    jugs, caps, frame = [], [], []
    if p.tipo == "modular":
        cell = CELL_W
        W = nc * cell
        depth = 0.39
        H = nl * PITCH
        t = 0.03
        for y in (0.5 * t, depth - 0.5 * t):
            frame += [m.translated(0.0, y, 0.0) for m in plate(W, nc, nl, 0.29, t, 0.08)]
        for sx in (-0.5 * W + 0.5 * t, 0.5 * W - 0.5 * t):
            for k in range(nl + 1):
                frame.append(prim.box(t, depth, 0.05, center=(sx, 0.5 * depth, min(max(k * PITCH, 0.025), H - 0.025))))
        for k in range(1, nc):
            x = -0.5 * W + k * cell
            for j in range(nl + 1):
                frame.append(prim.box(0.02, depth, 0.04, center=(x, 0.5 * depth, min(max(j * PITCH, 0.02), H - 0.02))))
        for lv in range(nl):
            for c in range(nc):
                if r.chance(1.0 - p.llenado):
                    continue
                cx = -0.5 * W + (c + 0.5) * cell
                zc = (lv + 0.5) * PITCH - 0.012
                y0 = depth - 0.03
                jugs.append(jug.rotated(90.0, 0.0, 0.0).translated(cx, y0, zc))
                caps.append(cap.translated(0.0, 0.0, 0.404).rotated(90.0, 0.0, 0.0).translated(cx, y0, zc))
        asm.part("estructura", merge(*frame), "plastico_azul")
    else:
        cell = 0.30
        W = nc * cell + 0.06
        depth = LEN + 0.06
        H = 0.16 + nl * PITCH
        for lv in range(nl):
            z = 0.10 + lv * PITCH + 0.5 * PITCH
            for c in range(nc):
                cx = -0.5 * W + 0.03 + (c + 0.5) * cell
                for sx in (-0.10, 0.10):
                    frame.append(
                        prim.rod([(cx + sx, 0.0, z - 0.14 - 0.02), (cx + sx, depth, z - 0.14 + 0.02)], 0.008, sides=6)
                    )
                if r.chance(1.0 - p.llenado):
                    continue
                zc = z - 0.14 + R + 0.012
                y0 = LEN + 0.02
                jugs.append(jug.rotated(90.0 + TILT, 0.0, 0.0).translated(cx, y0, zc))
                caps.append(cap.translated(0.0, 0.0, 0.404).rotated(90.0 + TILT, 0.0, 0.0).translated(cx, y0, zc))
        for sx in (-0.5 * W + 0.015, 0.5 * W - 0.015):
            for sy in (0.015, depth - 0.015):
                frame.append(prim.box(0.03, 0.03, H, center=(sx, sy, 0.5 * H)))
        for k in range(1, nc):
            x = -0.5 * W + 0.015 + k * (W - 0.03) / nc
            for sy in (0.015, depth - 0.015):
                frame.append(prim.box(0.025, 0.025, H, center=(x, sy, 0.5 * H)))
        for lv in range(nl + 1):
            z = 0.10 + lv * PITCH
            for sy in (0.015, depth - 0.015):
                frame.append(prim.box(W, 0.02, 0.02, center=(0.0, sy, z)))
            for sx in (-0.5 * W + 0.015, 0.5 * W - 0.015):
                frame.append(prim.box(0.02, depth, 0.02, center=(sx, 0.5 * depth, z)))
        asm.part("estructura", merge(*frame), "acero_pintado_naranja")
    empty = prim.box(0.01, 0.01, 0.01, center=(0.0, depth, 0.2))
    asm.part("garrafones", merge(*jugs) if jugs else empty, "pet_garrafon_" + p.plastico, parent="estructura")
    asm.part("tapas", merge(*caps) if caps else empty, "plastico_" + p.tapa, parent="estructura")
    asm.socket("SOCKET_frente", (0.0, -0.7, 0.0))
    return asm
