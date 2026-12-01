# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Casa Infonavit / autoconstrucción: parametric Mexican social and progressive self-build
house with hollow interior, solid walls, window herreria grilles, metal zaguan gate,
unfinished stepped block/brick walls, exposed rebar (varillas), utility meters and tinaco."""

from mxp.recipe import Params, Float, Int, Bool, Choice, Assembly, prim, merge, hinge

PARAMS = Params(
    variante=Choice(
        "infonavit_1_nivel",
        ["infonavit_1_nivel", "infonavit_2_niveles", "infonavit_duplex", "autoconstruccion_inconclusa"],
        label=("Variante", "Variant"),
        option_labels={
            "infonavit_1_nivel": ("Infonavit 1 nivel", "Infonavit 1-storey"),
            "infonavit_2_niveles": ("Infonavit 2 niveles", "Infonavit 2-storey"),
            "infonavit_duplex": ("Dúplex Infonavit", "Infonavit duplex"),
            "autoconstruccion_inconclusa": ("Autoconstrucción inconclusa", "Unfinished self-build"),
        },
    ),
    frente=Float(6.0, min=4.5, max=12.0, unit="m", label=("Frente del lote", "Lot frontage")),
    fondo=Float(8.0, min=6.5, max=11.0, unit="m", label=("Fondo construido", "Built depth")),
    acabado=Choice(
        "aplanado",
        ["aplanado", "terracota", "tabique", "block"],
        label=("Acabado de muros", "Wall finish"),
        option_labels={
            "aplanado": ("Aplanado blanco/crema", "Off-white stucco"),
            "terracota": ("Aplanado terracota", "Terracotta stucco"),
            "tabique": ("Tabique rojo aparente", "Exposed red brick"),
            "block": ("Block gris aparente", "Exposed concrete block"),
        },
    ),
    barda_frontal=Bool(True, label=("Barda frontal", "Front yard wall")),
    herreria_ventanas=Bool(True, label=("Herrería en ventanas", "Window security grilles")),
    varillas_expuestas=Bool(False, label=("Varillas expuestas en azotea", "Exposed roof rebar")),
    n_zaguan=Int(1, min=0, max=1, label=("Zaguán metálico", "Metal driveway gate")),
    n_tinaco=Int(1, min=0, max=2, label=("Tinacos en azotea", "Rooftop water tanks")),
)

WALL_T = 0.16
SLAB_T = 0.14
LEVEL_H = 2.65
YARD_D = 3.20


def wall_mat(acabado):
    return {
        "aplanado": "aplanado_pintado",
        "terracota": "aplanado_terracota",
        "tabique": "tabique_rojo",
        "block": "block_gris",
    }[acabado]


def add_window_with_grille(x_c, y_c, z0, w_win, h_win, wall_parts, iron_parts, has_grille):
    """Frame + optional Mexican herreria security grille bars."""
    # Aluminium/steel window frame
    iron_parts.append(prim.box(w_win, 0.06, 0.04, center=(x_c, y_c, z0 + 0.02)))
    iron_parts.append(prim.box(w_win, 0.06, 0.04, center=(x_c, y_c, z0 + h_win - 0.02)))
    iron_parts.append(prim.box(0.04, 0.06, h_win, center=(x_c - 0.5 * w_win + 0.02, y_c, z0 + 0.5 * h_win)))
    iron_parts.append(prim.box(0.04, 0.06, h_win, center=(x_c + 0.5 * w_win - 0.02, y_c, z0 + 0.5 * h_win)))
    if has_grille:
        n_bars = max(3, int(round(w_win / 0.16)))
        for i in range(1, n_bars):
            bx = x_c - 0.5 * w_win + i * (w_win / n_bars)
            iron_parts.append(prim.box(0.014, 0.014, h_win, center=(bx, y_c - 0.045, z0 + 0.5 * h_win)))
        for hz in (z0 + 0.33 * h_win, z0 + 0.67 * h_win):
            iron_parts.append(prim.box(w_win, 0.014, 0.014, center=(x_c, y_c - 0.045, hz)))


def add_stepped_wall(x0, y0, x1, y1, z0, course_heights, wall_t, wall_parts):
    """Build an incomplete masonry wall with a true stepped (escalonado) brick/block profile."""
    course_h = 0.20
    dx = x1 - x0
    dy = y1 - y0
    n_steps = len(course_heights)
    if n_steps == 0:
        return
    seg_x = dx / n_steps
    seg_y = dy / n_steps
    is_x_run = abs(dx) >= abs(dy)
    for i, n_c in enumerate(course_heights):
        if n_c <= 0:
            continue
        h_col = n_c * course_h
        cx = x0 + (i + 0.5) * seg_x
        cy = y0 + (i + 0.5) * seg_y
        sx = abs(seg_x) + 0.002 if is_x_run else wall_t
        sy = wall_t if is_x_run else abs(seg_y) + 0.002
        wall_parts.append(prim.box(sx, sy, h_col, center=(cx, cy, z0 + 0.5 * h_col)))


def build_ribbed_tinaco():
    """Build detailed 1,100 L ribbed rooftop tinaco on cruciform base with jarro de aire."""
    r = 0.55
    h_tank = 1.40
    h_cyl = h_tank * 0.78
    h_sh = h_tank * 0.93
    r_neck = 0.24
    rib_out = r * 1.035
    hb = 0.48
    pad_t = 0.07
    leg_h = hb - pad_t
    prof_t = [
        (0.0, 0.0),
        (r * 1.03, 0.0),
        (r * 1.03, 0.035),
        (r * 0.98, 0.055),
        (r, 0.08),
        (r, h_cyl * 0.24),
        (rib_out, h_cyl * 0.27),
        (rib_out, h_cyl * 0.31),
        (r, h_cyl * 0.34),
        (r, h_cyl * 0.50),
        (rib_out, h_cyl * 0.53),
        (rib_out, h_cyl * 0.57),
        (r, h_cyl * 0.60),
        (r, h_cyl * 0.76),
        (rib_out, h_cyl * 0.79),
        (rib_out, h_cyl * 0.83),
        (r, h_cyl * 0.86),
        (r, h_cyl),
        (r * 0.88, h_cyl + 0.35 * (h_sh - h_cyl)),
        (r_neck * 1.12, h_sh),
        (r_neck, h_sh + 0.01),
        (r_neck + 0.025, h_tank - 0.03),
        (r_neck + 0.025, h_tank + 0.02),
        (0.0, h_tank + 0.02),
    ]
    tank = prim.lathe(prof_t, segments=18).translated(0.0, 0.0, hb)
    base_cruz = merge(
        prim.box(1.06, 0.14, leg_h, center=(0.0, 0.0, 0.5 * leg_h)),
        prim.box(0.14, 1.06, leg_h, center=(0.0, 0.0, 0.5 * leg_h)),
        prim.cylinder(0.58, pad_t, segments=16, z0=leg_h),
    )
    vent = prim.cylinder(0.015, h_tank + 0.22, segments=8, z0=hb + 0.07).translated(r + 0.09, 0.0, 0.0)
    stub = prim.cylinder(0.015, 0.11, segments=8).rotated(0.0, 90.0, 0.0).translated(r - 0.01, 0.0, hb + 0.07)
    return merge(base_cruz, tank, vent, stub)


def add_hollow_level(w, d, z_floor, h_lvl, has_front_door, wall_parts, iron_parts, has_grille, x_offset=0.0):
    """Build hollow room with solid 16 cm walls, front window/door openings, and roof slab."""
    hw, hd = 0.5 * w, 0.5 * d
    z_top = z_floor + h_lvl
    lvl_w, lvl_i = [], []
    # Rear (+Y), Left (-X), Right (+X) solid walls
    lvl_w.append(prim.box(w, WALL_T, h_lvl, center=(0.0, hd - 0.5 * WALL_T, z_floor + 0.5 * h_lvl)))
    lvl_w.append(prim.box(WALL_T, d - WALL_T, h_lvl, center=(-hw + 0.5 * WALL_T, -0.5 * WALL_T, z_floor + 0.5 * h_lvl)))
    lvl_w.append(prim.box(WALL_T, d - WALL_T, h_lvl, center=(hw - 0.5 * WALL_T, -0.5 * WALL_T, z_floor + 0.5 * h_lvl)))

    # Front (-Y) wall with window & optional door
    y_f = -hd + 0.5 * WALL_T
    win_w, win_h, sill = min(1.50, 0.30 * w), 1.25, 0.95
    if has_front_door:
        door_w = 0.95
        x_door = -0.25 * w
        x_win = 0.20 * w
        # Continuous lintel above 2.20 m
        lvl_w.append(prim.box(w - 2 * WALL_T, WALL_T, h_lvl - 2.20,
                                center=(0.0, y_f, z_floor + 2.20 + 0.5 * (h_lvl - 2.20))))
        # Piers: left of door, between door and window, right of window, plus sill under window
        x_l0, x_l1 = -hw + WALL_T, x_door - 0.5 * door_w
        lvl_w.append(prim.box(x_l1 - x_l0, WALL_T, 2.20, center=(0.5 * (x_l0 + x_l1), y_f, z_floor + 1.10)))
        x_m0, x_m1 = x_door + 0.5 * door_w, x_win - 0.5 * win_w
        lvl_w.append(prim.box(x_m1 - x_m0, WALL_T, 2.20, center=(0.5 * (x_m0 + x_m1), y_f, z_floor + 1.10)))
        x_r0, x_r1 = x_win + 0.5 * win_w, hw - WALL_T
        lvl_w.append(prim.box(x_r1 - x_r0, WALL_T, 2.20, center=(0.5 * (x_r0 + x_r1), y_f, z_floor + 1.10)))
        lvl_w.append(prim.box(win_w, WALL_T, sill, center=(x_win, y_f, z_floor + 0.5 * sill)))
        add_window_with_grille(x_win, y_f, z_floor + sill, win_w, win_h, lvl_w, lvl_i, has_grille)
    else:
        # Upper level front wall with wide window
        lvl_w.append(prim.box(w - 2 * WALL_T, WALL_T, h_lvl - 2.20,
                                center=(0.0, y_f, z_floor + 2.20 + 0.5 * (h_lvl - 2.20))))
        lvl_w.append(prim.box(win_w * 1.3, WALL_T, sill, center=(0.0, y_f, z_floor + 0.5 * sill)))
        side_w = 0.5 * (w - 2 * WALL_T - win_w * 1.3)
        lvl_w.append(prim.box(side_w, WALL_T, 2.20, center=(-hw + WALL_T + 0.5 * side_w, y_f, z_floor + 1.10)))
        lvl_w.append(prim.box(side_w, WALL_T, 2.20, center=(hw - WALL_T - 0.5 * side_w, y_f, z_floor + 1.10)))
        add_window_with_grille(0.0, y_f, z_floor + sill, win_w * 1.3, win_h, lvl_w, lvl_i, has_grille)

    # Roof slab (losa)
    lvl_w.append(prim.box(w + 0.16, d + 0.35, SLAB_T, center=(0.0, -0.10, z_top + 0.5 * SLAB_T)))
    if x_offset != 0.0:
        for m in lvl_w:
            wall_parts.append(m.translated(x_offset, 0.0, 0.0))
        for m in lvl_i:
            iron_parts.append(m.translated(x_offset, 0.0, 0.0))
    else:
        wall_parts.extend(lvl_w)
        iron_parts.extend(lvl_i)
    return z_top + SLAB_T


def build(p, rng):
    asm = Assembly()
    w, d = p.frente, p.fondo
    hw, hd = 0.5 * w, 0.5 * d
    is_two = p.variante == "infonavit_2_niveles"
    is_duplex = p.variante == "infonavit_duplex"
    is_unfin = p.variante == "autoconstruccion_inconclusa"

    wall_parts, iron_parts, meter_parts = [], [], []

    # Lot floor slab (house + front yard)
    total_d = d + YARD_D
    wall_parts.append(prim.box(w, total_d, SLAB_T, center=(0.0, -0.5 * YARD_D, 0.5 * SLAB_T)))
    z_floor = SLAB_T

    if is_duplex:
        # Two side-by-side 2-storey units sharing a central party wall
        unit_w = 0.5 * w
        for side_x in (-0.25 * w, 0.25 * w):
            z_r1 = add_hollow_level(unit_w, d, z_floor, LEVEL_H, True, wall_parts, iron_parts, p.herreria_ventanas, x_offset=side_x)
            z_r2 = add_hollow_level(unit_w, d, z_r1, LEVEL_H, False, wall_parts, iron_parts, p.herreria_ventanas, x_offset=side_x)
        # Central yard divider low wall
        wall_parts.append(prim.box(WALL_T, YARD_D, 1.15, center=(0.0, -hd - 0.5 * YARD_D, z_floor + 0.575)))
        z_top_roof = z_r2
    else:
        # Ground floor (hollow, solid walls)
        z_roof1 = add_hollow_level(w, d, z_floor, LEVEL_H, True, wall_parts, iron_parts, p.herreria_ventanas)

        if is_two:
            z_roof2 = add_hollow_level(w, d, z_roof1, LEVEL_H, False, wall_parts, iron_parts, p.herreria_ventanas)
            z_top_roof = z_roof2
        elif is_unfin:
            # Unfinished second-floor concrete columns (castillos) + exposed rebar (varillas)
            for cx in (-hw + 0.12, 0.0, hw - 0.12):
                for cy in (-hd + 0.12, hd - 0.12):
                    wall_parts.append(prim.box(0.20, 0.20, 1.85, center=(cx, cy, z_roof1 + 0.925)))
                    for rx, ry in ((-0.05, -0.05), (0.05, -0.05), (0.05, 0.05), (-0.05, 0.05)):
                        iron_parts.append(prim.cylinder(0.008, 0.65, segments=6, z0=z_roof1 + 1.85).translated(cx + rx, cy + ry, 0.0))
            # True stepped (escalonado) incomplete masonry walls on left, right, and rear
            add_stepped_wall(
                -hw + 0.5 * WALL_T, hd - 0.20, -hw + 0.5 * WALL_T, -hd + 0.20,
                z_roof1, [9, 8, 8, 7, 6, 5, 4, 3, 2, 1, 0, 0], WALL_T, wall_parts,
            )
            add_stepped_wall(
                hw - 0.5 * WALL_T, hd - 0.20, hw - 0.5 * WALL_T, -hd + 0.20,
                z_roof1, [7, 6, 5, 4, 3, 2, 1, 0, 0, 0, 0, 0], WALL_T, wall_parts,
            )
            add_stepped_wall(
                -hw + 0.20, hd - 0.5 * WALL_T, hw - 0.20, hd - 0.5 * WALL_T,
                z_roof1, [9, 9, 8, 7, 6, 5, 5, 4, 3, 2], WALL_T, wall_parts,
            )
            z_top_roof = z_roof1
        else:
            # Classic 1-storey Infonavit parapet + front porch overhang
            wall_parts.append(prim.box(w, WALL_T, 0.35, center=(0.0, -hd + 0.5 * WALL_T, z_roof1 + 0.175)))
            wall_parts.append(prim.box(w, WALL_T, 0.35, center=(0.0, hd - 0.5 * WALL_T, z_roof1 + 0.175)))
            z_top_roof = z_roof1

    # Exposed rebar (varillas) on roof when enabled
    if p.varillas_expuestas and not is_unfin:
        for cx in (-hw + 0.12, 0.0, hw - 0.12):
            for cy in (-hd + 0.12, hd - 0.12):
                for rx, ry in ((-0.04, -0.04), (0.04, -0.04), (0.04, 0.04), (-0.04, 0.04)):
                    iron_parts.append(prim.cylinder(0.008, 0.60, segments=6, z0=z_top_roof).translated(cx + rx, cy + ry, 0.0))

    # Front yard boundary wall (barda frontal) + optional zaguan gate
    y_barda = -hd - YARD_D + 0.5 * WALL_T
    barda_h = 1.65 if is_unfin else 2.10
    if p.barda_frontal:
        if is_unfin:
            # Stepped unfinished yard boundary walls with exposed end-castillo rebar
            add_stepped_wall(
                -hw + 0.5 * WALL_T, -hd, -hw + 0.5 * WALL_T, -hd - YARD_D,
                z_floor, [8, 8, 7, 6, 5, 4, 3, 2], WALL_T, wall_parts,
            )
            add_stepped_wall(
                hw - 0.5 * WALL_T, -hd, hw - 0.5 * WALL_T, -hd - YARD_D,
                z_floor, [7, 6, 5, 4, 3, 2, 1, 1], WALL_T, wall_parts,
            )
            add_stepped_wall(
                -hw + 0.20, y_barda, 0.35 * hw, y_barda,
                z_floor, [7, 6, 5, 4, 3, 2, 1], WALL_T, wall_parts,
            )
            for rx, ry in ((-0.04, -0.04), (0.04, -0.04), (0.04, 0.04), (-0.04, 0.04)):
                iron_parts.append(prim.cylinder(0.007, 0.45, segments=6, z0=z_floor + 1.40).translated(-hw + 0.12 + rx, y_barda + ry, 0.0))
        else:
            wall_parts.append(prim.box(WALL_T, YARD_D, barda_h, center=(-hw + 0.5 * WALL_T, -hd - 0.5 * YARD_D, z_floor + 0.5 * barda_h)))
            wall_parts.append(prim.box(WALL_T, YARD_D, barda_h, center=(hw - 0.5 * WALL_T, -hd - 0.5 * YARD_D, z_floor + 0.5 * barda_h)))
            if p.n_zaguan > 0:
                gate_w = min(2.85, 0.52 * w)
                pil_w = w - gate_w
                wall_parts.append(prim.box(pil_w, WALL_T, barda_h, center=(-hw + 0.5 * pil_w, y_barda, z_floor + 0.5 * barda_h)))
            else:
                wall_parts.append(prim.box(w - 1.10, WALL_T, barda_h, center=(0.55, y_barda, z_floor + 0.5 * barda_h)))

    if p.n_zaguan > 0:
        gate_w = min(2.85, 0.52 * w)
        if not p.barda_frontal or is_unfin:
            wall_parts.append(prim.box(0.28, 0.28, barda_h, center=(hw - gate_w - 0.16, y_barda, z_floor + 0.5 * barda_h)))
            wall_parts.append(prim.box(0.28, 0.28, barda_h, center=(hw - 0.14, y_barda, z_floor + 0.5 * barda_h)))
        z_leaf = merge(
            prim.box(gate_w, 0.045, barda_h - 0.10, center=(0.5 * gate_w, 0.0, 0.5 * (barda_h - 0.10))),
            prim.box(gate_w - 0.12, 0.06, 0.06, center=(0.5 * gate_w, 0.0, 1.05)),
        )
        asm.part("zaguan", z_leaf, "acero_pintado_negro",
                 at=(hw - gate_w - 0.02, y_barda, z_floor), instance=0, parent="estructura",
                 joint=hinge((0.0, 0.0, 1.0), -95.0, 0.0))

    # CFE electric meter box + water meter niche on front facade/barda pilaster
    meter_xs = [-hw + 0.40, 0.40] if is_duplex else [-hw + 0.40]
    my = y_barda - 0.08 if p.barda_frontal else -hd - 0.04
    for mx in meter_xs:
        meter_parts.append(prim.box(0.22, 0.12, 0.34, center=(mx, my, z_floor + 1.45)))
        meter_parts.append(prim.cylinder(0.06, 0.08, segments=10, z0=-0.04).rotated(90.0, 0.0, 0.0).translated(mx, my - 0.07, z_floor + 1.48))
        meter_parts.append(prim.box(0.28, 0.12, 0.22, center=(mx + 0.38, my, z_floor + 0.38)))

    # Front metal entrance door (pivoting); in duplex, left unit is hinged door, right unit has metal door panel in herreria
    door_mesh = prim.box(0.92, 0.045, 2.08, center=(0.46, 0.0, 1.04))
    door_x = -0.375 * w - 0.46 if is_duplex else -0.25 * w - 0.46
    asm.part("puerta", door_mesh, "acero_pintado_cafe",
             at=(door_x, -hd + 0.5 * WALL_T, z_floor), parent="estructura",
             joint=hinge((0.0, 0.0, 1.0), -95.0, 0.0))
    if is_duplex:
        iron_parts.append(prim.box(0.92, 0.045, 2.08, center=(0.125 * w, -hd + 0.5 * WALL_T, z_floor + 1.04)))

    # Rooftop ribbed tinacos (1,100 L water tanks on cruciform base with jarro de aire)
    if p.n_tinaco > 0:
        tinaco_mesh = build_ribbed_tinaco()
        tinaco_xs = [-0.25 * w, 0.25 * w] if p.n_tinaco > 1 else [-0.22 * w]
        for ti, tx in enumerate(tinaco_xs[:p.n_tinaco]):
            asm.part("tinaco", tinaco_mesh, "plastico_negro",
                     at=(tx, 0.20 * d, z_top_roof), instance=ti, parent="estructura")

    asm.socket("SOCKET_entrada", (door_x + 0.46, -hd - YARD_D - 0.40, 0.0))
    asm.socket("SOCKET_interior", (0.0, 0.0, z_floor))

    asm.part("estructura", merge(*wall_parts), wall_mat(p.acabado))
    asm.part("herreria", merge(*iron_parts) if iron_parts else prim.box(0.02, 0.02, 0.02, center=(0, 0, 0.01)),
             "acero_pintado_negro", parent="estructura")
    asm.part("medidores", merge(*meter_parts), "lamina_galvanizada", parent="estructura")
    return asm
