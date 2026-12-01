# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Casa Infonavit / autoconstrucción: parametric Mexican social and progressive self-build house with hollow
interior, solid walls, concrete slabs, unfinished stepped walls and utility meters. The gate, window grilles,
rooftop tanks, castillo starter bars and wall-crest protection are other assets, placed through ``[[uses]]``."""

from mxp.recipe import Assembly, Bool, Choice, Float, Int, Params, hinge, merge, prim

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
    zaguan_diseno=Choice(
        "multipanel",
        ["lamina_lisa", "multipanel", "barrotes_lanzas", "lamina_roleos", "duela"],
        label=("Diseño del zaguán", "Gate design"),
        option_labels={
            "lamina_lisa": ("Lámina lisa", "Plain sheet"),
            "multipanel": ("Multipanel", "Multi-panel"),
            "barrotes_lanzas": ("Barrotes con lanzas", "Spear bars"),
            "lamina_roleos": ("Lámina y roleos", "Sheet and scrolls"),
            "duela": ("Duela horizontal", "Slats"),
        },
    ),
    zaguan_abierto=Float(0.0, min=0.0, max=1.0, label=("Zaguán abierto", "Gate open fraction")),
    patron_ventana=Choice(
        "barrotes",
        ["barrotes", "cuadricula", "rombos", "roleos", "medio_sol", "colonial"],
        label=("Patrón de herrería", "Grille pattern"),
        option_labels={
            "barrotes": ("Barrotes", "Bars"),
            "cuadricula": ("Cuadrícula", "Grid"),
            "rombos": ("Rombos", "Diamonds"),
            "roleos": ("Roleos", "Scrolls"),
            "medio_sol": ("Medio sol", "Half sun"),
            "colonial": ("Colonial", "Colonial"),
        },
    ),
    color_herreria=Choice(
        "negro",
        ["negro", "blanco", "cafe", "verde"],
        label=("Color de la herrería", "Ironwork colour"),
        option_labels={
            "negro": ("Negro", "Black"),
            "blanco": ("Blanco", "White"),
            "cafe": ("Café", "Brown"),
            "verde": ("Verde", "Green"),
        },
    ),
    proteccion=Choice(
        "ninguna",
        ["ninguna", "vidrios", "picos", "lanzas", "concertina", "alambre_puas"],
        label=("Protección de barda", "Wall-crest protection"),
        option_labels={
            "ninguna": ("Ninguna", "None"),
            "vidrios": ("Vidrios rotos", "Broken glass"),
            "picos": ("Picos", "Spikes"),
            "lanzas": ("Lanzas", "Spears"),
            "concertina": ("Concertina", "Concertina"),
            "alambre_puas": ("Alambre de púas", "Barbed wire"),
        },
    ),
    tinaco_color=Choice(
        "negro",
        ["negro", "beige", "azul"],
        label=("Color del tinaco", "Tank colour"),
        option_labels={"negro": ("Negro", "Black"), "beige": ("Beige", "Beige"), "azul": ("Azul", "Blue")},
    ),
    tinaco_base=Choice(
        "murete_cruz",
        ["murete_cruz", "murete_block", "base_plastica", "herreria"],
        label=("Base del tinaco", "Tank stand"),
        option_labels={
            "murete_cruz": ("Murete en cruz", "Cruciform masonry"),
            "murete_block": ("Muretes de block", "Block piers"),
            "base_plastica": ("Base plástica", "Plastic base"),
            "herreria": ("Herrería", "Steel stand"),
        },
    ),
    botellas=Bool(False, label=("Botellas en las varillas", "Bottles on starter bars")),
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


def window_trim(x_c, y_c, z0, w_win, h_win, has_grille, iron_parts):
    """Metal drip sill under every window; a bare frame when the window has no grille."""
    iron_parts.append(prim.box(w_win + 0.06, 0.05, 0.012, center=(x_c, y_c - 0.5 * WALL_T - 0.015, z0 - 0.006)))
    if not has_grille:
        for z in (z0 + 0.02, z0 + h_win - 0.02):
            iron_parts.append(prim.box(w_win, 0.06, 0.04, center=(x_c, y_c, z)))
        for x in (x_c - 0.5 * w_win + 0.02, x_c, x_c + 0.5 * w_win - 0.02):
            iron_parts.append(prim.box(0.04, 0.06, h_win, center=(x, y_c, z0 + 0.5 * h_win)))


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


def add_hollow_level(w, d, z_floor, h_lvl, has_front_door, wall_parts, slab_parts, windows, x_offset=0.0):
    """Hollow room with solid 16 cm walls, front window/door openings and roof slab.

    Appends ``(x, z_sill, width, height)`` of its window to ``windows``; returns the top of the slab.
    """
    hw, hd = 0.5 * w, 0.5 * d
    z_top = z_floor + h_lvl
    lvl_w = []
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
        lvl_w.append(
            prim.box(w - 2 * WALL_T, WALL_T, h_lvl - 2.20, center=(0.0, y_f, z_floor + 2.20 + 0.5 * (h_lvl - 2.20)))
        )
        # Piers: left of door, between door and window, right of window, plus sill under window
        x_l0, x_l1 = -hw + WALL_T, x_door - 0.5 * door_w
        lvl_w.append(prim.box(x_l1 - x_l0, WALL_T, 2.20, center=(0.5 * (x_l0 + x_l1), y_f, z_floor + 1.10)))
        x_m0, x_m1 = x_door + 0.5 * door_w, x_win - 0.5 * win_w
        lvl_w.append(prim.box(x_m1 - x_m0, WALL_T, 2.20, center=(0.5 * (x_m0 + x_m1), y_f, z_floor + 1.10)))
        x_r0, x_r1 = x_win + 0.5 * win_w, hw - WALL_T
        lvl_w.append(prim.box(x_r1 - x_r0, WALL_T, 2.20, center=(0.5 * (x_r0 + x_r1), y_f, z_floor + 1.10)))
        lvl_w.append(prim.box(win_w, WALL_T, sill, center=(x_win, y_f, z_floor + 0.5 * sill)))
        windows.append((x_win + x_offset, z_floor + sill, win_w, win_h))
    else:
        # Upper level front wall with wide window
        lvl_w.append(
            prim.box(w - 2 * WALL_T, WALL_T, h_lvl - 2.20, center=(0.0, y_f, z_floor + 2.20 + 0.5 * (h_lvl - 2.20)))
        )
        lvl_w.append(prim.box(win_w * 1.3, WALL_T, sill, center=(0.0, y_f, z_floor + 0.5 * sill)))
        side_w = 0.5 * (w - 2 * WALL_T - win_w * 1.3)
        lvl_w.append(prim.box(side_w, WALL_T, 2.20, center=(-hw + WALL_T + 0.5 * side_w, y_f, z_floor + 1.10)))
        lvl_w.append(prim.box(side_w, WALL_T, 2.20, center=(hw - WALL_T - 0.5 * side_w, y_f, z_floor + 1.10)))
        windows.append((x_offset, z_floor + sill, win_w * 1.3, win_h))

    wall_parts.extend(m.translated(x_offset, 0.0, 0.0) for m in lvl_w)
    slab = prim.box(w + 0.16, d + 0.35, SLAB_T, center=(x_offset, -0.10, z_top + 0.5 * SLAB_T))
    slab_parts.append(slab)
    return z_top + SLAB_T


def castillo(asm, name, i, x, y, z_cast_top, espera, section, bottles):
    """Starter bars of a castillo: the ``castillo_armado`` cage with its base hidden inside the concrete."""
    asm.use(
        "castillo_armado",
        name=name,
        instance=i,
        at=(x, y, z_cast_top - 0.40),
        parent="estructura",
        params={"longitud": 0.40, "seccion": section, "concreto": 0, "espera": espera, "botellas": int(bottles)},
    )


def build(p, rng):
    asm = Assembly()
    w, d = p.frente, p.fondo
    hw, hd = 0.5 * w, 0.5 * d
    is_two = p.variante == "infonavit_2_niveles"
    is_duplex = p.variante == "infonavit_duplex"
    is_unfin = p.variante == "autoconstruccion_inconclusa"

    wall_parts, slab_parts, iron_parts, meter_parts, windows = [], [], [], [], []

    # Lot floor slab (house + front yard)
    total_d = d + YARD_D
    slab_parts.append(prim.box(w, total_d, SLAB_T, center=(0.0, -0.5 * YARD_D, 0.5 * SLAB_T)))
    z_floor = SLAB_T

    if is_duplex:
        # Two side-by-side 2-storey units sharing a central party wall
        unit_w = 0.5 * w
        for side_x in (-0.25 * w, 0.25 * w):
            z_r1 = add_hollow_level(unit_w, d, z_floor, LEVEL_H, True, wall_parts, slab_parts, windows, side_x)
            z_r2 = add_hollow_level(unit_w, d, z_r1, LEVEL_H, False, wall_parts, slab_parts, windows, side_x)
        # Central yard divider low wall
        wall_parts.append(prim.box(WALL_T, YARD_D, 1.15, center=(0.0, -hd - 0.5 * YARD_D, z_floor + 0.575)))
        z_top_roof = z_r2
    else:
        # Ground floor (hollow, solid walls)
        z_roof1 = add_hollow_level(w, d, z_floor, LEVEL_H, True, wall_parts, slab_parts, windows)

        if is_two:
            z_roof2 = add_hollow_level(w, d, z_roof1, LEVEL_H, False, wall_parts, slab_parts, windows)
            z_top_roof = z_roof2
        elif is_unfin:
            # Unfinished second-floor concrete columns (castillos) + exposed rebar (varillas)
            spots = [(x, y) for x in (-hw + 0.12, 0.0, hw - 0.12) for y in (-hd + 0.12, hd - 0.12)]
            for i, (cx, cy) in enumerate(spots):
                slab_parts.append(prim.box(0.20, 0.20, 1.85, center=(cx, cy, z_roof1 + 0.925)))
                castillo(asm, "castillo", i, cx, cy, z_roof1 + 1.85, 0.65, "20x20", p.botellas)
            # True stepped (escalonado) incomplete masonry walls on left, right, and rear
            add_stepped_wall(
                -hw + 0.5 * WALL_T,
                hd - 0.20,
                -hw + 0.5 * WALL_T,
                -hd + 0.20,
                z_roof1,
                [9, 8, 8, 7, 6, 5, 4, 3, 2, 1, 0, 0],
                WALL_T,
                wall_parts,
            )
            add_stepped_wall(
                hw - 0.5 * WALL_T,
                hd - 0.20,
                hw - 0.5 * WALL_T,
                -hd + 0.20,
                z_roof1,
                [7, 6, 5, 4, 3, 2, 1, 0, 0, 0, 0, 0],
                WALL_T,
                wall_parts,
            )
            add_stepped_wall(
                -hw + 0.20,
                hd - 0.5 * WALL_T,
                hw - 0.20,
                hd - 0.5 * WALL_T,
                z_roof1,
                [9, 9, 8, 7, 6, 5, 5, 4, 3, 2],
                WALL_T,
                wall_parts,
            )
            z_top_roof = z_roof1
        else:
            # Classic 1-storey Infonavit parapet + front porch overhang
            wall_parts.append(prim.box(w, WALL_T, 0.35, center=(0.0, -hd + 0.5 * WALL_T, z_roof1 + 0.175)))
            wall_parts.append(prim.box(w, WALL_T, 0.35, center=(0.0, hd - 0.5 * WALL_T, z_roof1 + 0.175)))
            z_top_roof = z_roof1

    # Exposed rebar (varillas) on roof when enabled
    if p.varillas_expuestas and not is_unfin:
        spots = [(x, y) for x in (-hw + 0.12, 0.0, hw - 0.12) for y in (-hd + 0.12, hd - 0.12)]
        for i, (cx, cy) in enumerate(spots):
            castillo(asm, "castillo", i, cx, cy, z_top_roof, 0.60, "15x15", p.botellas)

    # Front yard boundary wall (barda frontal) + optional zaguan gate
    y_barda = -hd - YARD_D + 0.5 * WALL_T
    barda_h = 1.65 if is_unfin else 2.10
    if p.barda_frontal:
        if is_unfin:
            # Stepped unfinished yard boundary walls with exposed end-castillo rebar
            add_stepped_wall(
                -hw + 0.5 * WALL_T,
                -hd,
                -hw + 0.5 * WALL_T,
                -hd - YARD_D,
                z_floor,
                [8, 8, 7, 6, 5, 4, 3, 2],
                WALL_T,
                wall_parts,
            )
            add_stepped_wall(
                hw - 0.5 * WALL_T,
                -hd,
                hw - 0.5 * WALL_T,
                -hd - YARD_D,
                z_floor,
                [7, 6, 5, 4, 3, 2, 1, 1],
                WALL_T,
                wall_parts,
            )
            add_stepped_wall(
                -hw + 0.20,
                y_barda,
                hw - min(2.85, 0.52 * w) - 0.30,
                y_barda,
                z_floor,
                [7, 6, 5, 4, 3, 2, 1],
                WALL_T,
                wall_parts,
            )
            slab_parts.append(prim.box(0.15, 0.17, 1.40, center=(-hw + 0.12, y_barda, z_floor + 0.70)))
            castillo(asm, "castillo_barda", None, -hw + 0.12, y_barda, z_floor + 1.40, 0.45, "15x15", p.botellas)
        else:
            wall_parts.append(
                prim.box(
                    WALL_T, YARD_D, barda_h, center=(-hw + 0.5 * WALL_T, -hd - 0.5 * YARD_D, z_floor + 0.5 * barda_h)
                )
            )
            wall_parts.append(
                prim.box(
                    WALL_T, YARD_D, barda_h, center=(hw - 0.5 * WALL_T, -hd - 0.5 * YARD_D, z_floor + 0.5 * barda_h)
                )
            )
            if p.n_zaguan > 0:
                gate_w = min(2.85, 0.52 * w)
                pil_w = w - gate_w
                wall_parts.append(
                    prim.box(pil_w, WALL_T, barda_h, center=(-hw + 0.5 * pil_w, y_barda, z_floor + 0.5 * barda_h))
                )
            else:
                wall_parts.append(prim.box(w - 1.10, WALL_T, barda_h, center=(0.55, y_barda, z_floor + 0.5 * barda_h)))

    if p.n_zaguan > 0:
        gate_w = min(2.85, 0.52 * w)
        if not p.barda_frontal or is_unfin:
            wall_parts.append(
                prim.box(0.28, 0.28, barda_h, center=(hw - gate_w - 0.16, y_barda, z_floor + 0.5 * barda_h))
            )
            wall_parts.append(prim.box(0.28, 0.28, barda_h, center=(hw - 0.14, y_barda, z_floor + 0.5 * barda_h)))
        # Clear opening between the side wall (or the two gate pillars); the gate's own posts fill the rest
        x0 = hw - gate_w
        x1 = hw - (0.28 if (not p.barda_frontal or is_unfin) else WALL_T)
        asm.use(
            "zaguan",
            at=(0.5 * (x0 + x1), y_barda, z_floor),
            parent="estructura",
            params={
                "ancho": x1 - x0 - 0.20,
                "alto": max(1.80, barda_h),
                "diseno": p.zaguan_diseno,
                "color": p.color_herreria,
                "abierto": p.zaguan_abierto,
            },
        )

    # Wall-crest protection along the finished yard walls
    if p.proteccion != "ninguna" and p.barda_frontal and not is_unfin:
        front = w - min(2.85, 0.52 * w) if p.n_zaguan > 0 else w - 1.10
        x_front = -hw + 0.5 * front if p.n_zaguan > 0 else 0.55
        side = YARD_D - WALL_T
        runs = [
            (x_front, y_barda, 0.0, front),
            (-hw + 0.5 * WALL_T, -hd - 0.5 * side, 90.0, side),
            (hw - 0.5 * WALL_T, -hd - 0.5 * side, 90.0, side),
        ]
        for i, (x, y, turn, length) in enumerate(runs):
            asm.use(
                "proteccion_barda",
                name="proteccion",
                instance=i,
                at=(x, y, z_floor + barda_h),
                rot=(0.0, 0.0, turn),
                parent="estructura",
                params={"tipo": p.proteccion, "longitud": length, "corona": WALL_T},
            )

    # Windows: grille with sliding window from the ``herreria_ventana`` asset
    for i, (x, z, win_w, win_h) in enumerate(windows):
        window_trim(x, -hd + 0.5 * WALL_T, z, win_w, win_h, p.herreria_ventanas, iron_parts)
        if p.herreria_ventanas:
            asm.use(
                "herreria_ventana",
                name="ventana",
                instance=i,
                at=(x, -hd, z),
                parent="estructura",
                params={"ancho": win_w, "alto": win_h, "patron": p.patron_ventana, "color": p.color_herreria},
            )

    # CFE electric meter box + water meter niche on front facade/barda pilaster
    meter_xs = [-hw + 0.40, 0.40] if is_duplex else [-hw + 0.40]
    my = y_barda - 0.08 if p.barda_frontal else -hd - 0.04
    for mx in meter_xs:
        meter_parts.append(prim.box(0.22, 0.12, 0.34, center=(mx, my, z_floor + 1.45)))
        meter_parts.append(
            prim.cylinder(0.06, 0.08, segments=10, z0=-0.04)
            .rotated(90.0, 0.0, 0.0)
            .translated(mx, my - 0.07, z_floor + 1.48)
        )
        meter_parts.append(prim.box(0.28, 0.12, 0.22, center=(mx + 0.38, my, z_floor + 0.38)))

    # Front metal entrance door (pivoting); in duplex, the left unit has the hinged door and the right unit
    # a fixed metal door panel in the herreria part
    door_mesh = prim.box(0.92, 0.045, 2.08, center=(0.46, 0.0, 1.04))
    door_x = -0.375 * w - 0.46 if is_duplex else -0.25 * w - 0.46
    asm.part(
        "puerta",
        door_mesh,
        "acero_pintado_cafe",
        at=(door_x, -hd + 0.5 * WALL_T, z_floor),
        parent="estructura",
        joint=hinge((0.0, 0.0, 1.0), -95.0, 0.0),
    )
    if is_duplex:
        iron_parts.append(prim.box(0.92, 0.045, 2.08, center=(0.125 * w, -hd + 0.5 * WALL_T, z_floor + 1.04)))

    # Rooftop water tanks
    tank_xs = [-0.25 * w, 0.25 * w] if p.n_tinaco > 1 else [-0.22 * w]
    for i, x in enumerate(tank_xs[: p.n_tinaco]):
        asm.use(
            "tinaco",
            instance=i,
            at=(x, 0.20 * d, z_top_roof),
            parent="estructura",
            params={"color": p.tinaco_color, "soporte": p.tinaco_base},
        )

    asm.socket("SOCKET_entrada", (door_x + 0.46, -hd - YARD_D - 0.40, 0.0))
    asm.socket("SOCKET_interior", (0.0, 0.0, z_floor))

    asm.part("estructura", merge(*wall_parts), wall_mat(p.acabado))
    asm.part("losas", merge(*slab_parts), "concreto_aparente", parent="estructura")
    asm.part("herreria", merge(*iron_parts), "acero_pintado_negro", parent="estructura")
    asm.part("medidores", merge(*meter_parts), "lamina_galvanizada", parent="estructura")
    return asm
