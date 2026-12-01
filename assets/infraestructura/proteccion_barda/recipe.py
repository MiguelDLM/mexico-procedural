# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Sistema de protección de barda: the last layer on top of any Mexican boundary wall.

Broken bottle glass set in mortar, welded steel spikes, spear tips, concertina coil or barbed-wire strands.
Origin at the centre of the wall crest (z = 0 is the top of the wall), running along X, street side −Y.
Place it at the top of any wall and set ``longitud`` and ``corona`` to match.
"""

import math

from mxp.recipe import Assembly, Choice, Float, Int, Params, merge, prim

PARAMS = Params(
    tipo=Choice(
        "vidrios",
        ["vidrios", "picos", "lanzas", "concertina", "alambre_puas"],
        label=("Protección", "Protection"),
        option_labels={
            "vidrios": ("Vidrios rotos en mortero", "Broken glass set in mortar"),
            "picos": ("Picos de solera", "Flat-bar spikes"),
            "lanzas": ("Lanzas de herrería", "Steel spear tips"),
            "concertina": ("Concertina", "Concertina coil"),
            "alambre_puas": ("Alambre de púas", "Barbed wire"),
        },
    ),
    longitud=Float(3.0, min=0.5, max=12.0, unit="m", label=("Longitud", "Length")),
    corona=Float(0.15, min=0.10, max=0.80, unit="m", label=("Ancho de la corona del muro", "Wall crest width")),
    densidad=Float(1.0, min=0.5, max=1.5, label=("Densidad", "Density")),
    tonos=Int(3, min=1, max=3, label=("Tonos de vidrio (verde, ámbar, claro)", "Glass tones (green, amber, clear)")),
)

GLASS = ["vidrio_verde", "vidrio_ambar", "vidrio_claro"]
BED_H = 0.035


def shard(r):
    """Irregular bottle shard: a thin, jagged, slightly curved polygon standing on its base."""
    w = r.uniform(0.025, 0.065)
    h = r.uniform(0.045, 0.12)
    prof = [
        (-0.5 * w, -0.015),
        (0.5 * w, -0.015),
        (r.uniform(0.3, 0.6) * w, r.uniform(0.25, 0.55) * h),
        (r.uniform(-0.15, 0.4) * w, h),
        (r.uniform(-0.25, -0.05) * w, r.uniform(0.35, 0.6) * h),
        (r.uniform(-0.6, -0.35) * w, r.uniform(0.5, 0.85) * h),
    ]
    m = prim.extrude(prof, 0.0045).rotated(90.0, 0.0, 0.0)
    return m.rotated(r.uniform(-28.0, 28.0), r.uniform(-20.0, 20.0), r.uniform(0.0, 180.0))


def glass(p, rng, asm):
    L, c = p.longitud, p.corona
    across = max(1, int(round(c / 0.065)))
    step = 0.055 / p.densidad
    n = max(1, int(L / step))
    groups = [[] for _ in range(p.tonos)]
    r = rng.child("vidrios")
    for i in range(n):
        for j in range(across):
            x = -0.5 * L + (i + 0.5) * L / n + r.uniform(-0.015, 0.015)
            y = -0.4 * c + (j + 0.5) * 0.8 * c / across + r.uniform(-0.02, 0.02)
            # Bottles break in runs: neighbouring shards tend to share a colour
            k = (i // 5 + j + int(r.chance(0.3))) % p.tonos
            groups[k].append(shard(r).translated(x, y, BED_H))
    # Rounded mortar crest
    hc = 0.5 * c
    prof = [
        (-hc, 0.0),
        (hc, 0.0),
        (0.8 * hc, 0.7 * BED_H),
        (0.35 * hc, BED_H),
        (-0.35 * hc, BED_H),
        (-0.8 * hc, 0.7 * BED_H),
    ]
    bed = prim.extrude(prof, L).rotated(90.0, 0.0, 90.0).translated(-0.5 * L, 0.0, 0.0)
    asm.part("base", bed, "mortero_cemento")
    for k, g in enumerate(groups):
        asm.part("elementos", merge(*g), GLASS[k], instance=k, parent="base")
    return 0.16


def split_parts(asm, meshes, n, material):
    """Deal metal elements into ``n`` instances so the part count does not depend on the protection type."""
    for k in range(n):
        asm.part("elementos", merge(*meshes[k::n]), material, instance=k, parent="base")


def spikes(p, asm):
    L = p.longitud
    base = [prim.box(L, 0.032, 0.005, center=(0.0, 0.0, 0.0025))]
    step = 0.07 / p.densidad
    n = max(3, int(L / step))
    out = []
    for i in range(n):
        x = -0.5 * L + (i + 0.5) * L / n
        tri = [(-0.014, 0.0), (0.014, 0.0), (0.0, 0.12)]
        # Alternate lean to the street and to the yard
        lean = 22.0 if i % 2 else -22.0
        out.append(prim.extrude(tri, 0.004).rotated(90.0, 0.0, 0.0).rotated(lean, 0.0, 0.0).translated(x, 0.0, 0.004))
    asm.part("base", merge(*base), "acero_pintado_negro")
    split_parts(asm, out, p.tonos, "acero_pintado_negro")
    return 0.12


def spears(p, asm):
    L = p.longitud
    base = [prim.box(L, 0.025, 0.025, center=(0.0, 0.0, z)) for z in (0.0125, 0.14)]
    n_posts = max(2, int(L / 1.0) + 1)
    for i in range(n_posts):
        x = -0.5 * L + 0.015 + i * (L - 0.03) / (n_posts - 1)
        base.append(prim.box(0.03, 0.03, 0.16, center=(x, 0.0, 0.08)))
    step = 0.12 / p.densidad
    n = max(2, int(L / step))
    out = []
    head = [(0.0, 0.0), (0.009, 0.0), (0.009, 0.01), (0.024, 0.035), (0.0, 0.10)]
    for i in range(n):
        x = -0.5 * L + (i + 0.5) * L / n
        bar = prim.box(0.0127, 0.0127, 0.28, center=(x, 0.0, 0.15))
        tip = prim.lathe(head, segments=4).rotated(0.0, 0.0, 45.0).translated(x, 0.0, 0.29)
        out.append(merge(bar, tip))
    asm.part("base", merge(*base), "acero_pintado_negro")
    split_parts(asm, out, p.tonos, "acero_pintado_negro")
    return 0.39


def barb(x, y, z, ang):
    a = prim.box(0.004, 0.036, 0.004, center=(0.0, 0.0, 0.0)).rotated(ang, 0.0, 25.0)
    b = prim.box(0.004, 0.036, 0.004, center=(0.0, 0.0, 0.0)).rotated(ang + 90.0, 0.0, -25.0)
    return merge(a, b).translated(x, y, z)


def concertina(p, asm):
    L = p.longitud
    R = 0.22
    pitch = 0.20 / p.densidad
    turns = max(2, int(L / pitch))
    per = 14
    zc = R + 0.04
    pts = []
    barbs = []
    for i in range(turns * per + 1):
        t = i / per
        a = 2.0 * math.pi * t
        # Alternate loops lean opposite ways, as a stretched concertina does
        x = -0.5 * L + L * t / turns + 0.035 * math.sin(a * 0.5) * math.sin(a)
        x = max(-0.5 * L, min(0.5 * L, x))
        pt = (x, R * math.sin(a), zc - R * math.cos(a))
        pts.append(pt)
        if i % 3 == 1:
            barbs.append(barb(pt[0], pt[1], pt[2], math.degrees(a)))
    coil = prim.rod(pts, 0.0035, sides=4)
    base = [prim.rod([(-0.5 * L, 0.0, 0.04), (0.5 * L, 0.0, 0.04)], 0.003, sides=4)]
    n_posts = max(2, int(L / 1.5) + 1)
    for i in range(n_posts):
        x = -0.5 * L + 0.012 + i * (L - 0.024) / (n_posts - 1)
        base.append(prim.box(0.025, 0.025, 0.28, center=(x, 0.0, 0.14)))
    asm.part("base", merge(*base), "lamina_galvanizada")
    split_parts(asm, [coil, *barbs], p.tonos, "lamina_galvanizada")
    return 2.0 * R + 0.04


def barbed_wire(p, rng, asm):
    L = p.longitud
    heights = (0.12, 0.24, 0.36)
    posts = []
    n_posts = max(2, int(L / 1.5) + 1)
    for i in range(n_posts):
        x = -0.5 * L + 0.015 + i * (L - 0.03) / (n_posts - 1)
        posts.append(prim.box(0.03, 0.03, 0.42, center=(x, 0.0, 0.21)))
    r = rng.child("alambre")
    out = []
    for z in heights:
        path = []
        for i in range(n_posts):
            x = -0.5 * L + 0.015 + i * (L - 0.03) / (n_posts - 1)
            if i:
                path.append((x - 0.5 * (L - 0.03) / (n_posts - 1), -0.02, z - r.uniform(0.008, 0.025)))
            path.append((x, -0.02, z))
        out.append(prim.rod(path, 0.0022, sides=4))
        n_b = max(2, int(L / (0.12 / p.densidad)))
        for k in range(n_b):
            x = -0.5 * L + (k + 0.5) * L / n_b
            out.append(barb(x, -0.02, z - 0.008, r.uniform(0.0, 180.0)))
    asm.part("base", merge(*posts), "acero_oxidado")
    split_parts(asm, out, p.tonos, "lamina_galvanizada")
    return 0.42


def build(p, rng):
    asm = Assembly()
    if p.tipo == "vidrios":
        top = glass(p, rng, asm)
    elif p.tipo == "picos":
        top = spikes(p, asm)
    elif p.tipo == "lanzas":
        top = spears(p, asm)
    elif p.tipo == "concertina":
        top = concertina(p, asm)
    else:
        top = barbed_wire(p, rng, asm)
    asm.socket("SOCKET_cima", (0.0, 0.0, top))
    return asm
