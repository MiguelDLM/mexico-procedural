# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Muro de piedra: Mexican stone boundary walls.

- ``albarrada``: Yucatán peninsula dry-stacked limestone wall, rounded stones, open joints.
- ``tecorral``: central/western highlands dry-stone field wall of dark volcanic stone (cerca de piedra).
- ``mamposteria``: piedra braza rubble masonry laid in cement mortar with flush faces (bardas, cimientos).

The wall runs along X centred on the origin, front face towards −Y, base at z = 0. Each face is built from
irregular stones in rough courses around a hidden rubble/mortar core; both faces batter inwards.
"""

import math

from mxp.recipe import Assembly, Choice, Float, Params, clamp, merge, prim

PARAMS = Params(
    tipo=Choice(
        "albarrada",
        ["albarrada", "tecorral", "mamposteria"],
        label=("Tipo de muro", "Wall type"),
        option_labels={
            "albarrada": ("Albarrada (caliza en seco, Yucatán)", "Albarrada (dry limestone, Yucatán)"),
            "tecorral": ("Tecorral / cerca de piedra volcánica", "Dry volcanic field wall"),
            "mamposteria": ("Mampostería de piedra braza junteada", "Mortared rubble masonry"),
        },
    ),
    longitud=Float(4.0, min=1.0, max=12.0, unit="m", label=("Longitud", "Length")),
    altura=Float(1.10, min=0.40, max=2.60, unit="m", label=("Altura", "Height")),
    espesor=Float(0.55, min=0.30, max=1.00, unit="m", label=("Espesor en la base", "Base thickness")),
    talud=Float(0.08, min=0.0, max=0.25, label=("Talud (inclinación de caras)", "Batter (face slope)")),
    piedra=Float(0.30, min=0.15, max=0.55, unit="m", label=("Tamaño de piedra", "Stone size")),
    remate=Choice(
        "piedras_paradas",
        ["ninguno", "piedras_paradas", "cadena"],
        label=("Remate", "Coping"),
        option_labels={
            "ninguno": ("Sin remate", "None"),
            "piedras_paradas": ("Piedras paradas", "Stones on edge"),
            "cadena": ("Cadena / remate de concreto", "Concrete coping"),
        },
    ),
    proteccion=Choice(
        "ninguna",
        ["ninguna", "vidrios", "picos", "lanzas", "concertina", "alambre_puas"],
        label=("Protección en la corona", "Crest protection"),
        option_labels={
            "ninguna": ("Ninguna", "None"),
            "vidrios": ("Vidrios rotos", "Broken glass"),
            "picos": ("Picos", "Spikes"),
            "lanzas": ("Lanzas", "Spears"),
            "concertina": ("Concertina", "Concertina"),
            "alambre_puas": ("Alambre de púas", "Barbed wire"),
        },
    ),
)

STONE_MAT = {"albarrada": "piedra_caliza", "tecorral": "piedra_braza", "mamposteria": "piedra_braza"}


def stone(cx, cy, cz, w, d, h, r, rounded, flat_y=None):
    """Irregular stone as a loft of jittered 7-gons: rounded (river/limestone) or blocky (split basalt).

    ``flat_y`` clamps the outer face to a plane (dressed face of mortared masonry).
    """
    n = 7
    base = [r.uniform(-0.25, 0.25) for _ in range(n)]
    rings = []
    levels = (
        [(-0.5, 0.55), (-0.32, 0.92), (0.0, 1.0), (0.3, 0.9), (0.5, 0.5)]
        if rounded
        else [(-0.5, 0.85), (-0.38, 1.0), (0.38, 1.0), (0.5, 0.8)]
    )
    for zf, sc in levels:
        ring = []
        for k in range(n):
            a = 2.0 * math.pi * (k + 0.5 * base[k]) / n
            rad = sc * (1.0 + 0.18 * base[(k + 2) % n]) * r.uniform(0.92, 1.08)
            x = cx + 0.58 * w * rad * math.cos(a)
            y = cy + 0.55 * d * rad * math.sin(a)
            if flat_y is not None:
                y = max(y, flat_y) if flat_y < cy else min(y, flat_y)
            zz = cz + zf * h + r.uniform(-0.08, 0.08) * h * (1.0 if abs(zf) < 0.5 else 0.3)
            ring.append((x, y, max(zz, 0.0)))
        rings.append(ring)
    return prim.loft(rings)


def face_y(t_base, batter, z, side):
    return side * max(0.5 * t_base - batter * z, 0.12)


def build_face(p, r, side, stones, dressed):
    L, H, s = p.longitud, p.altura, p.piedra
    rounded = p.tipo == "albarrada"
    z = 0.0
    course = 0
    while z < H - 0.35 * s:
        ch = min(s * r.uniform(0.55, 0.95), H - z)
        if ch < 0.08:
            break
        x = -0.5 * L + (r.uniform(0.0, 0.5 * s) if course % 2 else 0.0)
        while x < 0.5 * L - 0.05:
            w = min(s * r.uniform(0.8, 1.7), 0.5 * L - x)
            if w < 0.08:
                break
            zc = z + 0.5 * ch
            fy = face_y(p.espesor, p.talud, zc, side)
            depth = min(s * r.uniform(0.7, 1.1), 0.5 * p.espesor + 0.05)
            # Dressed faces: the face plane cuts the stone deep (wide flat face); dry walls: stones bulge out
            cy = fy - side * (0.22 * depth if dressed else 0.5 * depth - 0.035)
            jitter_z = 0.0 if dressed else r.uniform(-0.06, 0.06) * ch
            stones.append(
                stone(
                    x + 0.5 * w,
                    cy + side * r.uniform(-0.01, 0.02),
                    zc + jitter_z,
                    w * (0.97 if dressed else r.uniform(0.86, 0.98)),
                    depth,
                    ch * (0.98 if dressed else 1.0),
                    r,
                    rounded,
                    flat_y=(fy - side * 0.004) if dressed else None,
                )
            )
            x += w
        z += ch * (0.97 if dressed else 0.9)
        course += 1
    return z


def build(p, rng):
    asm = Assembly()
    L, H, T, b = p.longitud, p.altura, p.espesor, p.talud
    dressed = p.tipo == "mamposteria"
    stones = []
    build_face(p, rng.child("frente"), -1.0, stones, dressed)
    build_face(p, rng.child("fondo"), 1.0, stones, dressed)

    # Hidden core (rubble fill or mortar) set back from the faces so joints read as voids or mortar
    inset = 0.015 if dressed else 0.07
    t_top = max(2.0 * (0.5 * T - b * H), 0.24)
    core_prof = [
        (-0.5 * T + inset, 0.0),
        (0.5 * T - inset, 0.0),
        (0.5 * t_top - inset, H - 0.02),
        (-0.5 * t_top + inset, H - 0.02),
    ]
    core = prim.extrude(core_prof, L - 0.02).rotated(90.0, 0.0, 90.0)
    core = core.translated(-0.5 * (L - 0.02), 0.0, 0.0)
    muro = [core]
    z_top = H
    r_top = rng.child("remate")
    if p.remate == "piedras_paradas":
        x = -0.5 * L
        while x < 0.5 * L - 0.08:
            w = min(p.piedra * r_top.uniform(0.35, 0.6), 0.5 * L - x)
            hh = p.piedra * r_top.uniform(0.6, 0.95)
            stones.append(
                stone(
                    x + 0.5 * w,
                    r_top.uniform(-0.03, 0.03),
                    H + 0.4 * hh,
                    w * 0.95,
                    t_top * r_top.uniform(0.7, 0.95),
                    hh,
                    r_top,
                    p.tipo == "albarrada",
                )
            )
            x += w
        z_top = H + 0.8 * p.piedra
    elif p.remate == "cadena":
        muro.append(prim.box(L, t_top + 0.03, 0.15, center=(0.0, 0.0, H + 0.065)))
        z_top = H + 0.14

    core_mat = "mortero_cemento" if dressed or p.remate == "cadena" else "piedra_braza"
    asm.part("muro", merge(*muro), core_mat)
    asm.part("piedras", merge(*stones), STONE_MAT[p.tipo], parent="muro")
    if p.proteccion != "ninguna":
        asm.use(
            "proteccion_barda",
            name="proteccion",
            at=(0.0, 0.0, z_top),
            parent="muro",
            params={"tipo": p.proteccion, "longitud": L, "corona": clamp(t_top, 0.10, 0.80)},
        )
    asm.socket("SOCKET_cima", (0.0, 0.0, z_top))
    asm.socket("SOCKET_extremo_izq", (-0.5 * L, 0.0, 0.0))
    asm.socket("SOCKET_extremo_der", (0.5 * L, 0.0, 0.0))
    return asm
