# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Gasolinera: generic brand-free Mexican service station with overhead island canopy,
structural columns, concrete fuel islands with protective bollards, generic dual-hose
dispensers, and twin-post price pylon totem."""

from mxp.recipe import Params, Float, Int, Choice, Assembly, prim, shapes, merge

PARAMS = Params(
    n_islas=Int(3, min=2, max=4, label=("Número de islas", "Number of fuel islands")),
    galibo=Float(5.20, min=4.80, max=5.80, unit="m", label=("Gálibo de techumbre", "Canopy clearance")),
    ancho_techumbre=Float(11.0, min=9.0, max=14.0, unit="m", label=("Fondo de techumbre", "Canopy depth")),
    paleta=Choice(
        "neutro",
        ["neutro", "gris_oscuro"],
        label=("Paleta de acabados", "Finish palette"),
        option_labels={"neutro": ("Neutro (blanco / gris)", "Neutral (white / grey)"),
                       "gris_oscuro": ("Gris oscuro", "Dark grey")},
    ),
    n_totem=Int(1, min=0, max=1, label=("Tótem de precios", "Price pylon totem")),
    tipo_totem=Choice(
        "doble_poste",
        ["doble_poste", "monolito"],
        label=("Estilo de tótem", "Totem style"),
        option_labels={"doble_poste": ("Doble poste", "Twin-post pylon"), "monolito": ("Monolito curvo", "Rounded monolith")},
    ),
)

ISLAND_SPACING = 6.20
ISLAND_W = 1.25
ISLAND_L = 5.40
ISLAND_H = 0.18
FASCIA_H = 1.05


def build_dispenser():
    """Generic brand-free dual-hose fuel dispenser with curved hoses and nozzles."""
    base = prim.extrude(shapes.rounded_rect(0.90, 0.58, 0.06, segments=3), 0.16, z0=0.0)
    # Recessed inner body + outer structural side columns
    body = prim.box(0.72, 0.42, 1.62, center=(0.0, 0.0, 0.16 + 0.81))
    cols = [prim.box(0.09, 0.50, 1.68, center=(sx, 0.0, 0.16 + 0.84)) for sx in (-0.405, 0.405)]
    # Top rounded canopy hood overhanging front/back
    hood = prim.extrude(shapes.rounded_rect(0.96, 0.64, 0.08, segments=3), 0.34, z0=1.82)
    # Recessed display bezel + lower nozzle dock panels on both faces
    panels = []
    hoses = []
    for sy in (-1.0, 1.0):
        panels.append(prim.box(0.64, 0.04, 0.34, center=(0.0, sy * 0.22, 1.48)))
        panels.append(prim.box(0.64, 0.04, 0.44, center=(0.0, sy * 0.22, 0.92)))
        for hx in (-0.18, 0.18):
            # Nozzle holster & handle
            panels.append(prim.box(0.11, 0.07, 0.26, center=(hx, sy * 0.24, 0.94)))
            panels.append(prim.box(0.05, 0.08, 0.20, center=(hx, sy * 0.27, 0.98)).rotated(sy * -18.0, 0.0, 0.0))
            # Smooth curved hanging fuel hose
            hose_path = [
                (hx * 0.7, sy * 0.23, 1.78),
                (hx * 0.85, sy * 0.30, 1.25),
                (hx * 0.95, sy * 0.34, 0.62),
                (hx, sy * 0.31, 0.52),
                (hx, sy * 0.27, 0.86),
            ]
            hoses.append(prim.rod(hose_path, 0.014, sides=6, bend_radius=0.08, bend_segments=3))
    return merge(base, body, hood, *(cols + panels + hoses))


def build_u_bollard(x, y, z0):
    """Smooth bent tubular steel U-shaped protective bollard at island ends."""
    path = [(-0.34, 0.0, 0.0), (-0.34, 0.0, 0.95), (0.34, 0.0, 0.95), (0.34, 0.0, 0.0)]
    return prim.rod(path, 0.048, sides=8, bend_radius=0.16, bend_segments=4).translated(x, y, z0)


def build(p, rng):
    asm = Assembly()
    canopy_l = p.n_islas * ISLAND_SPACING + 2.40
    canopy_d = p.ancho_techumbre
    z_gal = p.galibo

    struct_parts, struct_cols = [], []

    # Canopy deck + perimeter fascia with top/bottom trim lips
    canopy_slab = prim.box(canopy_l, canopy_d, 0.25, center=(0.0, 0.0, z_gal + 0.125))
    fascia_f = prim.box(canopy_l + 0.08, 0.14, FASCIA_H, center=(0.0, -0.5 * canopy_d + 0.07, z_gal + 0.5 * FASCIA_H))
    fascia_b = prim.box(canopy_l + 0.08, 0.14, FASCIA_H, center=(0.0, 0.5 * canopy_d - 0.07, z_gal + 0.5 * FASCIA_H))
    fascia_l = prim.box(0.14, canopy_d, FASCIA_H, center=(-0.5 * canopy_l + 0.07, 0.0, z_gal + 0.5 * FASCIA_H))
    fascia_r = prim.box(0.14, canopy_d, FASCIA_H, center=(0.5 * canopy_l - 0.07, 0.0, z_gal + 0.5 * FASCIA_H))
    trim_top = prim.box(canopy_l + 0.16, canopy_d + 0.08, 0.08, center=(0.0, 0.0, z_gal + FASCIA_H + 0.04))
    canopy_mesh = merge(canopy_slab, fascia_f, fascia_b, fascia_l, fascia_r, trim_top)

    # Islands, columns, protective bollards, and dispensers
    island_prof = shapes.rounded_rect(ISLAND_W, ISLAND_L, 0.35, segments=4)
    island_base = prim.extrude(island_prof, ISLAND_H, z0=0.0)
    disp_mesh = build_dispenser()
    disp_pair = merge(disp_mesh.translated(0.0, -1.55, 0.0), disp_mesh.translated(0.0, 1.55, 0.0))
    for i in range(p.n_islas):
        ix = (i - 0.5 * (p.n_islas - 1)) * ISLAND_SPACING
        # Rounded-end concrete island curb
        struct_parts.append(island_base.translated(ix, 0.0, 0.0))
        struct_cols.append(prim.box(ISLAND_W, ISLAND_L, ISLAND_H, center=(ix, 0.0, 0.5 * ISLAND_H)))

        # Structural column in the centre of each island supporting canopy
        col_ped = prim.box(0.75, 0.75, 0.70, center=(ix, 0.0, ISLAND_H + 0.35))
        col_shaft = prim.box(0.45, 0.45, z_gal - ISLAND_H, center=(ix, 0.0, ISLAND_H + 0.5 * (z_gal - ISLAND_H)))
        struct_parts += [col_ped, col_shaft]
        struct_cols.append(prim.box(0.75, 0.75, z_gal, center=(ix, 0.0, 0.5 * z_gal)))

        # End protective bollards + compact air/water service pedestal
        for sy in (-0.5 * ISLAND_L + 0.25, 0.5 * ISLAND_L - 0.25):
            struct_parts.append(build_u_bollard(ix, sy, ISLAND_H))
        struct_parts.append(prim.box(0.32, 0.28, 1.15, center=(ix, 0.5 * ISLAND_L - 0.65, ISLAND_H + 0.575)))

        asm.part(
            "dispensario",
            disp_pair,
            "acero_pintado_gris" if p.paleta == "neutro" else "acero_pintado_negro",
            at=(ix, 0.0, ISLAND_H),
            instance=i,
            parent="estructura",
        )

    # Under-canopy LED light fixtures
    lights = []
    for i in range(p.n_islas):
        ix = (i - 0.5 * (p.n_islas - 1)) * ISLAND_SPACING
        for ly in (-0.25 * canopy_d, 0.25 * canopy_d):
            lights.append(prim.box(1.40, 0.65, 0.04, center=(ix, ly, z_gal - 0.02)))
    canopy_mesh = merge(canopy_mesh, *lights)

    # Price pylon totem on a rounded curbed island
    if p.n_totem > 0:
        curb_prof = shapes.rounded_rect(3.40, 1.80, 0.45, segments=4)
        curb = prim.extrude(curb_prof, 0.22, z0=0.0)
        if p.tipo_totem == "monolito":
            slab_prof = shapes.rounded_rect(2.15, 0.42, 0.18, segments=3)
            mono = prim.extrude(slab_prof, 6.80, z0=0.22)
            head = prim.extrude(shapes.rounded_rect(2.25, 0.48, 0.20, segments=3), 1.60, z0=5.55)
            bezels = [prim.box(1.90, 0.46, 0.58, center=(0.0, 0.0, z)) for z in (4.95, 4.20, 3.45)]
            totem_mesh = merge(curb, mono, head, *bezels)
        else:
            p_l = prim.cylinder(0.11, 7.20, segments=12, z0=0.22).translated(-0.88, 0.0, 0.0)
            p_r = prim.cylinder(0.11, 7.20, segments=12, z0=0.22).translated(0.88, 0.0, 0.0)
            top_box = prim.extrude(shapes.rounded_rect(2.15, 0.42, 0.14, segments=3), 1.50, z0=5.75)
            panels = []
            for z in (5.08, 4.26, 3.44):
                panels.append(prim.box(2.00, 0.36, 0.68, center=(0.0, 0.0, z)))
                panels.append(prim.box(1.80, 0.40, 0.52, center=(0.0, 0.0, z)))
            totem_mesh = merge(curb, p_l, p_r, top_box, *panels)
        asm.part(
            "totem_precios",
            totem_mesh,
            "acero_pintado_gris" if p.paleta == "neutro" else "acero_pintado_negro",
            at=(0.5 * canopy_l + 2.50, -0.5 * canopy_d - 2.20, 0.0),
            instance=0,
            parent="estructura",
        )

    asm.socket("SOCKET_tienda", (0.0, 0.5 * canopy_d + 7.50, 0.0))

    asm.part("estructura", merge(struct_parts), "concreto_aparente", colliders=struct_cols)
    asm.part(
        "techumbre",
        canopy_mesh,
        "aplanado_pintado" if p.paleta == "neutro" else "acero_pintado_negro",
        parent="estructura",
    )
    return asm
