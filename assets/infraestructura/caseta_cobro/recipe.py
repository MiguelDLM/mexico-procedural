# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Caseta de cobro: brand-free Mexican highway toll plaza with concrete bullnose islands,
tubular crash barriers, toll booths, hinged barrier arms, and 5.50 m clearance canopy."""

from mxp.recipe import Params, Float, Int, Choice, Assembly, prim, shapes, merge, hinge

PARAMS = Params(
    n_carriles=Int(4, min=2, max=6, label=("Número de carriles", "Number of toll lanes")),
    galibo=Float(5.50, min=5.00, max=6.20, unit="m", label=("Gálibo de techumbre", "Canopy clearance")),
    paleta=Choice(
        "neutro",
        ["neutro", "gris_oscuro"],
        label=("Paleta", "Palette"),
        option_labels={"neutro": ("Neutro (blanco / gris)", "Neutral (white / grey)"),
                       "gris_oscuro": ("Gris oscuro", "Dark grey")},
    ),
)

LANE_W = 3.60
ISLAND_W = 1.80
ISLAND_L = 13.0
ISLAND_H = 0.22
PITCH = LANE_W + ISLAND_W
FASCIA_H = 1.15


def build_cabin():
    """Toll booth cabin (origin at island top Z=0)."""
    body = prim.box(1.35, 2.60, 2.50, center=(0.0, 0.0, 1.25))
    roof = prim.box(1.55, 2.85, 0.12, center=(0.0, 0.0, 2.56))
    # Window visor + AC unit on back
    visor = prim.box(0.22, 1.40, 0.08, center=(-0.78, 0.0, 2.05))
    ac = prim.box(0.45, 0.65, 0.42, center=(0.0, 1.55, 2.05))
    return merge(body, roof, visor, ac)


def build_barrier_arm():
    """Hinged toll barrier arm (pivot at (0, 0, 0), extends along +X)."""
    box_h = prim.box(0.32, 0.32, 0.95, center=(-0.22, 0.0, 0.475))
    arm = prim.box(2.90, 0.05, 0.09, center=(1.45, 0.0, 0.85))
    return merge(box_h, arm)


def build(p, rng):
    asm = Assembly()
    n_isl = p.n_carriles + 1
    canopy_w = p.n_carriles * PITCH + ISLAND_W + 2.0
    canopy_d = 11.0
    z_gal = p.galibo

    struct_parts, struct_cols = [], []
    island_prof = shapes.rounded_rect(ISLAND_W, ISLAND_L, 0.85, segments=5)
    island_mesh = prim.extrude(island_prof, ISLAND_H, z0=0.0)
    bullnose_path = [(-0.45, 0.0, 0.0), (-0.45, 0.0, 0.85), (0.45, 0.0, 0.85), (0.45, 0.0, 0.0)]
    bumper = prim.rod(bullnose_path, 0.05, sides=8, bend_radius=0.18, bend_segments=4)

    for i in range(n_isl):
        ix = (i - 0.5 * (n_isl - 1)) * PITCH
        struct_parts.append(island_mesh.translated(ix, 0.0, 0.0))
        struct_cols.append(prim.box(ISLAND_W, ISLAND_L, ISLAND_H, center=(ix, 0.0, 0.5 * ISLAND_H)))
        # Two structural columns per island supporting canopy
        for cy in (-2.6, 2.6):
            struct_parts.append(prim.box(0.46, 0.46, z_gal - ISLAND_H,
                                         center=(ix, cy, ISLAND_H + 0.5 * (z_gal - ISLAND_H))))
        struct_cols.append(prim.box(0.60, 5.60, z_gal, center=(ix, 0.0, 0.5 * z_gal)))
        # Crash barriers at both island noses
        for sy in (-0.5 * ISLAND_L + 0.45, 0.5 * ISLAND_L - 0.45):
            struct_parts.append(bumper.translated(ix, sy, ISLAND_H))

    cabin_mesh = build_cabin()
    arm_mesh = build_barrier_arm()
    for i in range(p.n_carriles):
        # Booth sits on the left island of lane i
        ix_left = (i - 0.5 * (n_isl - 1)) * PITCH
        asm.part(
            "cabina",
            cabin_mesh,
            "acero_pintado_gris" if p.paleta == "neutro" else "acero_pintado_negro",
            at=(ix_left, 0.0, ISLAND_H),
            instance=i,
            parent="estructura",
        )
        asm.part(
            "pluma",
            arm_mesh,
            "acero_pintado_amarillo",
            at=(ix_left + 0.5 * ISLAND_W + 0.10, -2.4, ISLAND_H),
            instance=i,
            parent="estructura",
            joint=hinge((0.0, 1.0, 0.0), 0.0, 85.0),
        )

    # Overhead canopy + fascia + lane status boxes
    slab = prim.box(canopy_w, canopy_d, 0.25, center=(0.0, 0.0, z_gal + 0.125))
    fas_f = prim.box(canopy_w + 0.08, 0.14, FASCIA_H, center=(0.0, -0.5 * canopy_d + 0.07, z_gal + 0.5 * FASCIA_H))
    fas_b = prim.box(canopy_w + 0.08, 0.14, FASCIA_H, center=(0.0, 0.5 * canopy_d - 0.07, z_gal + 0.5 * FASCIA_H))
    fas_l = prim.box(0.14, canopy_d, FASCIA_H, center=(-0.5 * canopy_w + 0.07, 0.0, z_gal + 0.5 * FASCIA_H))
    fas_r = prim.box(0.14, canopy_d, FASCIA_H, center=(0.5 * canopy_w - 0.07, 0.0, z_gal + 0.5 * FASCIA_H))
    canopy_parts = [slab, fas_f, fas_b, fas_l, fas_r]
    for i in range(p.n_carriles):
        lx = (i - 0.5 * (p.n_carriles - 1)) * PITCH
        canopy_parts.append(prim.box(0.55, 0.18, 0.55, center=(lx, -0.5 * canopy_d - 0.05, z_gal + 0.55)))

    asm.part("estructura", merge(struct_parts), "concreto_aparente", colliders=struct_cols)
    asm.part("techumbre", merge(canopy_parts),
             "aplanado_pintado" if p.paleta == "neutro" else "acero_pintado_negro",
             parent="estructura")
    return asm
