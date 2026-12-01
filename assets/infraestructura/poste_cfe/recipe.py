# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Poste de concreto eléctrico y alumbrado: Mexican tapered octagonal concrete utility pole
(with crossarms, ribbed insulators, secondary rack, transformer & cobra-head streetlamp)
and metallic urban/solar streetlamp pole variants."""

from mxp.recipe import Params, Bool, Choice, Assembly, prim, shapes, merge

PARAMS = Params(
    tipo_poste=Choice(
        "cfe_concreto",
        ["cfe_concreto", "alumbrado_sencillo", "alumbrado_doble", "alumbrado_solar"],
        label=("Tipo de poste", "Pole type"),
        option_labels={
            "cfe_concreto": ("Poste eléctrico concreto", "Concrete utility pole"),
            "alumbrado_sencillo": ("Alumbrado metálico sencillo", "Single streetlamp pole"),
            "alumbrado_doble": ("Alumbrado metálico doble", "Double boulevard streetlamp"),
            "alumbrado_solar": ("Alumbrado solar LED", "Solar LED streetlamp"),
        },
    ),
    altura=Choice(
        "9.5",
        ["7.5", "9.5", "11.5"],
        label=("Altura libre sobre suelo (m)", "Above-ground height (m)"),
        option_labels={
            "7.5": ("7.5 m (Poste 9 m)", "7.5 m (9 m pole)"),
            "9.5": ("9.5 m (Poste 11 m)", "9.5 m (11 m pole)"),
            "11.5": ("11.5 m (Poste 13 m)", "11.5 m (13 m pole)"),
        },
    ),
    transformador=Bool(False, label=("Transformador", "Distribution transformer")),
    luminaria=Bool(True, label=("Luminaria de alumbrado", "Streetlamp arm")),
    doble_cruceta=Bool(False, label=("Doble cruceta", "Double crossarm")),
)


def build_pin_insulator():
    """Ribbed porcelain/polymer pin insulator via lathe."""
    prof = [
        (0.0, 0.0), (0.024, 0.0), (0.024, 0.05),
        (0.058, 0.058), (0.028, 0.075),
        (0.052, 0.092), (0.024, 0.110),
        (0.044, 0.128), (0.018, 0.148), (0.0, 0.155),
    ]
    return prim.lathe(prof, segments=10)


def build_cobra_head(x, y, z, yaw_deg=0.0):
    """Sculpted cobra-head streetlamp luminaire."""
    neck = prim.box(0.11, 0.14, 0.07, center=(0.0, 0.0, 0.0))
    body = prim.loft(
        [
            [(-0.11, 0.06, -0.04), (0.11, 0.06, -0.04), (0.11, -0.22, -0.03), (-0.11, -0.22, -0.03)],
            [(-0.14, 0.06, 0.02), (0.14, 0.06, 0.02), (0.15, -0.42, 0.03), (-0.15, -0.42, 0.03)],
            [(-0.09, 0.04, 0.07), (0.09, 0.04, 0.07), (0.10, -0.36, 0.08), (-0.10, -0.36, 0.08)],
        ],
        cap_start=True,
        cap_end=True,
    )
    return merge(neck, body).rotated(0.0, 0.0, yaw_deg).translated(x, y, z)


def build(p, rng):
    asm = Assembly()
    h = float(p.altura)
    hw = []

    if p.tipo_poste == "cfe_concreto":
        r_bot = 0.145 + 0.004 * h
        r_top = 0.080
        bot_ring = [(x, y, 0.0) for x, y in shapes.circle(r_bot, segments=8, start_deg=22.5)]
        top_ring = [(x, y, h) for x, y in shapes.circle(r_top, segments=8, start_deg=22.5)]
        pole_mesh = prim.loft([bot_ring, top_ring], cap_start=True, cap_end=True)

        z_arm = h - 0.35
        ins_mesh = build_pin_insulator()
        arm_offsets = [0.0] if not p.doble_cruceta else [-0.14, 0.14]
        hw.append(prim.cylinder(r_top + 0.025, 0.12, segments=8, z0=z_arm - 0.06))
        for dy in arm_offsets:
            hw.append(prim.box(2.10, 0.08, 0.08, center=(0.0, dy, z_arm)))
            for sx in (-0.90, 0.0, 0.90):
                hw.append(ins_mesh.translated(sx, dy, z_arm + 0.04))
            hw.append(prim.box(0.80, 0.03, 0.03).rotated(0.0, 38.0, 0.0).translated(-0.34, dy, z_arm - 0.27))
            hw.append(prim.box(0.80, 0.03, 0.03).rotated(0.0, -38.0, 0.0).translated(0.34, dy, z_arm - 0.27))

        # Secondary 3-wire vertical rack (bastidor secundario) on +X side
        z_rack = h - 1.15
        hw.append(prim.box(0.05, 0.08, 0.65, center=(r_top + 0.04, 0.0, z_rack)))
        spool = prim.lathe([(0.0, 0.0), (0.032, 0.0), (0.022, 0.03), (0.032, 0.06), (0.0, 0.06)], segments=8)
        for dz in (-0.22, 0.0, 0.22):
            hw.append(spool.translated(r_top + 0.08, 0.0, z_rack + dz - 0.03))

        if p.transformador:
            z_tr = h - 2.05
            hw.append(prim.cylinder(0.24, 0.88, segments=14, z0=z_tr).translated(0.0, 0.34, 0.0))
            hw.append(prim.box(0.22, 0.34, 0.70, center=(0.0, 0.14, z_tr + 0.44)))
            hw.append(prim.cylinder(r_top + 0.035, 0.08, segments=8, z0=z_tr + 0.68))
            hw.append(prim.cylinder(r_top + 0.040, 0.08, segments=8, z0=z_tr + 0.15))
            # Cooling fins + 3 HV bushings
            for fx in (-0.24, 0.24):
                hw.append(prim.box(0.06, 0.28, 0.55, center=(fx, 0.34, z_tr + 0.42)))
            for bx in (-0.11, 0.0, 0.11):
                hw.append(prim.cylinder(0.026, 0.24, segments=8, z0=z_tr + 0.88).translated(bx, 0.34, 0.0))

        if p.luminaria:
            z_lum = h - 2.65 if p.transformador else h - 1.65
            hw.append(prim.box(0.14, 0.06, 0.28, center=(0.0, -r_top - 0.02, z_lum)))
            arm_path = [(0.0, -r_top - 0.02, z_lum), (0.0, -0.75, z_lum + 0.55), (0.0, -1.75, z_lum + 0.85)]
            hw.append(prim.rod(arm_path, 0.024, sides=8, bend_radius=0.28, bend_segments=4))
            hw.append(build_cobra_head(0.0, -1.75, z_lum + 0.85))

        z_cable = z_arm + 0.18
        pole_mat = "concreto_aparente"

    else:
        # Metallic streetlamp poles (sencillo, doble, solar)
        ped_h = 0.55
        ped = prim.loft(
            [
                [(x, y, 0.0) for x, y in shapes.rect(0.38, 0.38)],
                [(x, y, ped_h) for x, y in shapes.rect(0.24, 0.24)],
            ],
            cap_start=True,
            cap_end=True,
        )
        shaft = prim.loft(
            [
                [(x, y, ped_h) for x, y in shapes.circle(0.085, segments=12)],
                [(x, y, h) for x, y in shapes.circle(0.052, segments=12)],
            ],
            cap_start=True,
            cap_end=True,
        )
        pole_mesh = merge(ped, shaft)
        pole_mat = "lamina_galvanizada"

        if p.tipo_poste == "alumbrado_sencillo":
            arm_path = [(0.0, 0.0, h - 0.15), (0.0, -0.45, h + 0.45), (0.0, -1.55, h + 0.65)]
            hw.append(prim.rod(arm_path, 0.028, sides=8, bend_radius=0.35, bend_segments=4))
            hw.append(build_cobra_head(0.0, -1.55, h + 0.65))
        elif p.tipo_poste == "alumbrado_doble":
            for sy, yaw in ((-1.0, 0.0), (1.0, 180.0)):
                arm_path = [(0.0, 0.0, h - 0.15), (0.0, sy * 0.45, h + 0.45), (0.0, sy * 1.50, h + 0.65)]
                hw.append(prim.rod(arm_path, 0.028, sides=8, bend_radius=0.35, bend_segments=4))
                hw.append(build_cobra_head(0.0, sy * 1.50, h + 0.65, yaw_deg=yaw))
        else:
            # alumbrado_solar: LED arm + tilted photovoltaic panel at top
            arm_path = [(0.0, 0.0, h - 0.25), (0.0, -1.10, h + 0.05)]
            hw.append(prim.rod(arm_path, 0.026, sides=8, bend_radius=0.25, bend_segments=3))
            hw.append(build_cobra_head(0.0, -1.10, h + 0.05))
            hw.append(prim.cylinder(0.035, 0.55, segments=8, z0=h))
            panel = prim.box(1.15, 0.85, 0.05, center=(0.0, 0.0, 0.0)).rotated(28.0, 0.0, 0.0)
            hw.append(panel.translated(0.0, 0.0, h + 0.58))

        z_cable = h

    asm.socket("SOCKET_cable", (0.0, 0.0, z_cable))
    asm.part("poste", pole_mesh, pole_mat)
    asm.part("herrajes", merge(*hw), "lamina_galvanizada", parent="poste")
    return asm
