# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Asador de pollos al carbón: sidewalk charcoal grill with butterflied chickens and an optional hood."""

from mxp.recipe import Assembly, Choice, Float, Int, Params, merge, prim

PARAMS = Params(
    ancho=Float(1.40, min=0.80, max=2.40, unit="m", label=("Ancho", "Width")),
    cuerpo_tipo=Choice(
        "lamina",
        ["lamina", "tabique"],
        label=("Construcción", "Build"),
        option_labels={"lamina": ("Lámina con patas", "Steel on legs"), "tabique": ("Tabique", "Brick")},
    ),
    campana=Int(0, min=0, max=1, label=("Campana y chimenea", "Hood and chimney")),
    pollos=Int(8, min=0, max=14, label=("Pollos en la parrilla", "Chickens on the grill")),
)

DEPTH = 0.70
Z_GRILL = 0.88


def flat_chicken(r):
    """Butterflied chicken lying on the grate."""
    parts = [
        prim.lathe([(0.0, 0.0), (0.085, 0.005), (0.095, 0.022), (0.06, 0.042), (0.0, 0.048)], segments=10).scaled(
            0.95, 1.25, 1.0
        )
    ]
    for s in (-1.0, 1.0):
        parts.append(prim.rod([(s * 0.05, -0.08, 0.022), (s * 0.10, -0.15, 0.022)], 0.022, sides=6))
        parts.append(prim.rod([(s * 0.07, 0.04, 0.020), (s * 0.13, 0.02, 0.018)], 0.017, sides=6))
    return merge(*parts).rotated(0.0, 0.0, r.uniform(-20.0, 20.0))


def build(p, rng):
    asm = Assembly()
    W = p.ancho
    hw, hd = 0.5 * W, 0.5 * DEPTH
    body = []
    floor_z = Z_GRILL - 0.20
    if p.cuerpo_tipo == "lamina":
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                body.append(prim.box(0.04, 0.04, floor_z, center=(sx * (hw - 0.02), sy * (hd - 0.02), 0.5 * floor_z)))
        body.append(prim.box(W, DEPTH, 0.02, center=(0.0, 0.0, floor_z)))
        body.append(prim.box(W - 0.06, DEPTH - 0.06, 0.012, center=(0.0, 0.0, 0.25)))
        mat = "acero_pintado_negro"
        t = 0.012
    else:
        body.append(prim.box(W, DEPTH, 0.06, center=(0.0, 0.0, floor_z - 0.02)))
        for s in (-1.0, 1.0):
            body.append(prim.box(0.12, DEPTH, floor_z, center=(s * (hw - 0.06), 0.0, 0.5 * floor_z)))
        body.append(prim.box(W - 0.24, 0.12, floor_z, center=(0.0, hd - 0.06, 0.5 * floor_z)))
        mat = "tabique_rojo"
        t = 0.07
    for s in (-1.0, 1.0):
        body.append(prim.box(t, DEPTH, 0.24, center=(s * (hw - 0.5 * t), 0.0, floor_z + 0.12)))
        body.append(prim.box(W - 2 * t, t, 0.24, center=(0.0, s * (hd - 0.5 * t), floor_z + 0.12)))
    asm.part("cuerpo", merge(*body), mat)
    grate = []
    n = int((W - 2 * t) / 0.05)
    for i in range(n + 1):
        x = -hw + t + i * (W - 2 * t) / n
        grate.append(prim.box(0.008, DEPTH - 2 * t + 0.01, 0.008, center=(x, 0.0, Z_GRILL + 0.044)))
    for y in (-hd + t, 0.0, hd - t):
        grate.append(prim.box(W - 2 * t + 0.01, 0.012, 0.010, center=(0.0, y, Z_GRILL + 0.036)))
    asm.part("parrilla", merge(*grate), "acero_oxidado", parent="cuerpo")
    r = rng.child("carbon")
    coals = [prim.box(W - 2 * t - 0.02, DEPTH - 2 * t - 0.02, 0.02, center=(0.0, 0.0, floor_z + 0.02))]
    for _ in range(int(60 * W)):
        c = prim.box(r.uniform(0.03, 0.07), r.uniform(0.025, 0.05), r.uniform(0.02, 0.04))
        c = c.rotated(r.uniform(-30.0, 30.0), r.uniform(-30.0, 30.0), r.uniform(0.0, 180.0))
        coals.append(
            c.translated(
                r.uniform(-hw + t + 0.05, hw - t - 0.05), r.uniform(-hd + t + 0.05, hd - t - 0.05), floor_z + 0.05
            )
        )
    asm.part("carbon", merge(*coals), "carbon_vegetal", parent="cuerpo")
    meat = []
    rm = rng.child("pollos")
    cols = max(1, int((W - 2 * t) / 0.24))
    for k in range(min(p.pollos, cols * 2)):
        x = -hw + t + (k % cols + 0.5) * (W - 2 * t) / cols
        y = (-0.5 + (k // cols)) * 0.30
        meat.append(flat_chicken(rm).translated(x, y, Z_GRILL + 0.048))
    asm.part(
        "pollo",
        merge(*meat) if meat else prim.box(0.01, 0.01, 0.01, center=(0.0, 0.0, Z_GRILL + 0.06)),
        "pollo_asado",
        parent="cuerpo",
    )
    if p.campana:
        hood = []
        for sx in (-1.0, 1.0):
            hood.append(prim.box(0.035, 0.035, 0.75, center=(sx * (hw - 0.02), hd - 0.02, Z_GRILL + 0.40)))
        ring = [
            (-hw - 0.05, -hd - 0.05, 1.65),
            (hw + 0.05, -hd - 0.05, 1.65),
            (hw + 0.05, hd, 1.65),
            (-hw - 0.05, hd, 1.65),
        ]
        neck = [(-0.12, 0.05, 2.05), (0.12, 0.05, 2.05), (0.12, 0.29, 2.05), (-0.12, 0.29, 2.05)]
        hood.append(prim.loft([ring, neck]))
        hood.append(prim.cylinder(0.11, 0.80, segments=12, z0=2.04).translated(0.0, 0.17, 0.0))
        hood.append(prim.cylinder(0.17, 0.03, segments=12, z0=2.92).translated(0.0, 0.17, 0.0))
        asm.part("campana", merge(*hood), "lamina_galvanizada", instance=0, parent="cuerpo")
    asm.socket("SOCKET_parrilla", (0.0, 0.0, Z_GRILL + 0.05))
    return asm
