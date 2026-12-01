# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Rótulos de muro: the crowd of advertising found on shop walls: large painted fields with a blank white
panel, enamelled sheet plates (rectangular and round), hanging vinyl banners and pasted paper notices. Only
colour and blank slots, no brands. Laid out without overlaps from the seed.

Wall plane y = 0, faces −Y; centred on x = 0, lowest point at z = 0.
"""

from mxp.recipe import Assembly, Choice, Float, Params, merge, prim

PARAMS = Params(
    ancho=Float(3.0, min=0.5, max=8.0, unit="m", label=("Ancho de muro", "Wall width")),
    alto=Float(2.6, min=0.5, max=4.0, unit="m", label=("Alto de la zona", "Zone height")),
    densidad=Float(0.6, min=0.0, max=1.0, label=("Densidad", "Density")),
    estilo=Choice(
        "mixto",
        ["mixto", "pintado", "placas", "mantas"],
        label=("Estilo", "Style"),
        option_labels={
            "mixto": ("Mixto", "Mixed"),
            "pintado": ("Pintado a mano", "Hand-painted"),
            "placas": ("Placas de lámina", "Sheet plates"),
            "mantas": ("Mantas y papeles", "Banners and notices"),
        },
    ),
    paleta=Choice(
        "calida",
        ["calida", "fria", "viva"],
        label=("Paleta", "Palette"),
        option_labels={"calida": ("Cálida", "Warm"), "fria": ("Fría", "Cool"), "viva": ("Viva", "Vivid")},
    ),
)

FIELD = {
    "calida": ("acero_pintado_rojo", "acero_pintado_amarillo", "acero_pintado_negro"),
    "fria": ("acero_pintado_azul", "acero_pintado_verde", "acero_pintado_gris"),
    "viva": ("acero_pintado_rojo", "acero_pintado_azul", "acero_pintado_amarillo"),
}
BANNER = {
    "calida": ("lona_roja", "lona_amarilla", "lona_blanca"),
    "fria": ("lona_azul", "lona_verde", "lona_blanca"),
    "viva": ("lona_roja", "lona_azul", "lona_amarilla"),
}


def place(placed, w, h, r, sw, sh, z_min=0.35):
    """Random free spot for an sw × sh rectangle inside the wall zone, or None; records it in ``placed``."""
    xa, xb = -0.5 * w + 0.5 * sw + 0.08, 0.5 * w - 0.5 * sw - 0.08
    za, zb = z_min + 0.5 * sh, h - 0.5 * sh - 0.05
    if xb < xa or zb < za:
        return None
    for _ in range(40):
        x = r.uniform(xa, xb)
        z = r.uniform(za, zb)
        box = (x - 0.5 * sw - 0.07, x + 0.5 * sw + 0.07, z - 0.5 * sh - 0.07, z + 0.5 * sh + 0.07)
        if all(box[1] < o[0] or box[0] > o[1] or box[3] < o[2] or box[2] > o[3] for o in placed):
            placed.append(box)
            return x, z
    return None


def build(p, rng):
    asm = Assembly()
    W, H = p.ancho, p.alto
    r = rng.child("rotulos")
    placed = []
    field = [[], [], []]
    banner = [[], [], []]
    white, steel, paper = [], [], []
    kinds = {
        "mixto": ("pintado", "placa", "redonda", "manta", "papel"),
        "pintado": ("pintado", "pintado", "papel"),
        "placas": ("placa", "redonda", "placa", "papel"),
        "mantas": ("manta", "papel", "papel", "manta"),
    }[p.estilo]
    n = int(p.densidad * W * H * 1.1)
    if p.densidad > 0.0:
        n = max(n, 1)
    # Painted dado along the foot of the wall
    if p.estilo in ("mixto", "pintado") and p.densidad > 0.0 and H > 1.8:
        field[2].append(prim.box(W, 0.006, 0.85, center=(0.0, -0.003, 0.425)))
        field[0].append(prim.box(W, 0.008, 0.07, center=(0.0, -0.004, 0.885)))
    for _ in range(n):
        kind = r.choice(kinds)
        k = r.integers(0, 2)
        k2 = (k + 1) % 3
        if kind == "pintado":
            sw, sh = r.uniform(1.0, 1.7), r.uniform(0.55, 0.95)
            pos = place(placed, W, H, r, sw, sh, 0.9)
            if pos is None:
                continue
            x, z = pos
            field[k].append(prim.box(sw, 0.010, sh, center=(x, -0.005, z)))
            white.append(prim.box(sw - 0.14, 0.013, sh - 0.14, center=(x, -0.0065, z)))
            field[k2].append(prim.box(sw - 0.14, 0.015, 0.14 * sh, center=(x, -0.0075, z - 0.5 * sh + 0.15)))
        elif kind == "placa":
            sw, sh = r.uniform(0.40, 0.60), r.uniform(0.28, 0.42)
            pos = place(placed, W, H, r, sw, sh)
            if pos is None:
                continue
            x, z = pos
            field[k].append(prim.box(sw, 0.012, sh, center=(x, -0.006, z)))
            white.append(prim.box(sw - 0.06, 0.015, sh - 0.06, center=(x, -0.0075, z)))
            for sx in (-1.0, 1.0):
                for sz in (-1.0, 1.0):
                    steel.append(
                        prim.cylinder(0.008, 0.02, segments=6)
                        .rotated(90.0, 0.0, 0.0)
                        .translated(x + sx * (0.5 * sw - 0.02), -0.012, z + sz * (0.5 * sh - 0.02))
                    )
        elif kind == "redonda":
            d = r.uniform(0.34, 0.50)
            pos = place(placed, W, H, r, d, d)
            if pos is None:
                continue
            x, z = pos
            field[k].append(prim.cylinder(0.5 * d, 0.012, segments=24).rotated(90.0, 0.0, 0.0).translated(x, 0.0, z))
            white.append(
                prim.cylinder(0.5 * d - 0.035, 0.015, segments=24).rotated(90.0, 0.0, 0.0).translated(x, 0.0, z)
            )
        elif kind == "manta":
            sw, sh = r.uniform(1.1, 2.0), r.uniform(0.45, 0.75)
            pos = place(placed, W, H, r, sw, sh, 1.2)
            if pos is None:
                continue
            x, z = pos
            banner[k].append(prim.box(sw, 0.006, sh, center=(x, -0.025, z)))
            banner[k2].append(prim.box(sw * 0.7, 0.008, 0.28 * sh, center=(x, -0.027, z)))
            steel.append(
                prim.rod([(x - 0.5 * sw, -0.03, z + 0.5 * sh), (x + 0.5 * sw, -0.03, z + 0.5 * sh)], 0.008, sides=6)
            )
            for sx in (-1.0, 1.0):
                steel.append(
                    prim.rod(
                        [(x + sx * 0.5 * sw, 0.0, z + 0.5 * sh + 0.05), (x + sx * 0.5 * sw, -0.03, z + 0.5 * sh)],
                        0.004,
                        sides=4,
                    )
                )
        else:
            sw, sh = r.uniform(0.18, 0.26), r.uniform(0.24, 0.34)
            pos = place(placed, W, H, r, sw, sh)
            if pos is None:
                continue
            x, z = pos
            paper.append(prim.box(sw, 0.003, sh, center=(x, -0.0015, z)).rotated(0.0, r.uniform(-4.0, 4.0), 0.0))
    asm.part(
        "herrajes",
        merge(*steel) if steel else prim.box(0.01, 0.002, 0.01, center=(0.0, -0.001, 0.3)),
        "acero_pintado_negro",
    )
    for i in range(3):
        m = merge(*field[i]) if field[i] else prim.box(0.01, 0.002, 0.01, center=(0.0, -0.001, 0.3))
        asm.part("fondo", m, FIELD[p.paleta][i], instance=i, parent="herrajes")
    asm.part(
        "blanco",
        merge(*white) if white else prim.box(0.01, 0.002, 0.01, center=(0.0, -0.001, 0.3)),
        "senal_blanco",
        parent="herrajes",
    )
    asm.part(
        "papeles",
        merge(*paper) if paper else prim.box(0.01, 0.002, 0.01, center=(0.0, -0.001, 0.3)),
        "plastico_blanco",
        parent="herrajes",
    )
    for i in range(3):
        m = merge(*banner[i]) if banner[i] else prim.box(0.01, 0.002, 0.01, center=(0.0, -0.001, 0.3))
        asm.part("mantas", m, BANNER[p.paleta][i], instance=i, parent="herrajes")
    asm.socket("SOCKET_muro", (0.0, 0.0, 0.0))
    return asm
