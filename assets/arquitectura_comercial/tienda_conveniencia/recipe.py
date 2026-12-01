# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tienda de conveniencia: Mexican convenience store typology with hollow interior,
solid masonry walls, interior bodega partition, aluminium/glass storefront, swinging
entrance doors, wrap-around canopy fascia, bollards, and freestanding pylon totem.
Brand-free per IP policy (brand_slots declared in asset.toml)."""

from mxp.recipe import Params, Float, Int, Bool, Choice, Assembly, prim, merge, hinge

PARAMS = Params(
    implantacion=Choice(
        "esquina",
        ["esquina", "entre_comercios", "estacion_servicio"],
        label=("Implantación", "Siting"),
        option_labels={
            "esquina": ("En esquina", "Corner lot"),
            "entre_comercios": ("Entre comercios (medianeras)", "Mid-block (party walls)"),
            "estacion_servicio": ("En estación de servicio", "Service station pavilion"),
        },
    ),
    frente=Float(12.0, min=8.0, max=18.0, unit="m", label=("Frente", "Frontage width")),
    fondo=Float(10.0, min=8.0, max=16.0, unit="m", label=("Fondo", "Building depth")),
    altura=Float(3.40, min=3.00, max=4.20, unit="m", label=("Altura libre interior", "Interior clear height")),
    paleta=Choice(
        "neutro",
        ["neutro", "gris_oscuro", "terracota"],
        label=("Paleta de acabados", "Finish palette"),
        option_labels={
            "neutro": ("Neutro (blanco / gris)", "Neutral (off-white / grey)"),
            "gris_oscuro": ("Gris oscuro", "Dark grey"),
            "terracota": ("Terracota", "Terracotta"),
        },
    ),
    bodega_interior=Bool(True, label=("Muro de bodega interior", "Interior backroom partition")),
    equipos_azotea=Bool(True, label=("Equipos de A/C en azotea", "Rooftop HVAC units")),
    n_bolardos=Int(4, min=0, max=8, label=("Bolardos frontales", "Front bollards")),
    n_totem=Int(1, min=0, max=1, label=("Tótem exterior", "Exterior pylon totem")),
)

SLAB_T = 0.15
ROOF_T = 0.20
PRETIL_H = 0.45
WALL_T = 0.20
SILL_H = 0.50
WIN_TOP = 2.60
DOOR_W = 1.90
DOOR_H = 2.25
CANOPY_PROJ = 0.85
CANOPY_H = 0.55


def wall_material(paleta):
    if paleta == "terracota":
        return "aplanado_terracota"
    return "aplanado_pintado"


def fascia_material(paleta):
    if paleta == "gris_oscuro":
        return "acero_pintado_negro"
    return "acero_pintado_gris"


def add_glazed_wall_x(y_c, x0, x1, z_floor, z_ceil, door_x, wall_parts, mullion_parts, glass_parts):
    """Build a solid masonry wall along X with storefront window & optional double door opening."""
    span = x1 - x0
    pil = 0.45
    wall_parts.append(prim.box(pil, WALL_T, z_ceil - z_floor, center=(x0 + 0.5 * pil, y_c, 0.5 * (z_floor + z_ceil))))
    wall_parts.append(prim.box(pil, WALL_T, z_ceil - z_floor, center=(x1 - 0.5 * pil, y_c, 0.5 * (z_floor + z_ceil))))

    # Continuous lintel above window head
    lintel_z0 = z_floor + WIN_TOP
    if z_ceil > lintel_z0:
        wall_parts.append(prim.box(span - 2.0 * pil, WALL_T, z_ceil - lintel_z0,
                                   center=(0.5 * (x0 + x1), y_c, 0.5 * (lintel_z0 + z_ceil))))

    if door_x is None:
        # Full-width storefront window
        wx0, wx1 = x0 + pil, x1 - pil
        wall_parts.append(prim.box(wx1 - wx0, WALL_T, SILL_H,
                                   center=(0.5 * (wx0 + wx1), y_c, z_floor + 0.5 * SILL_H)))
        add_window_bay(wx0, wx1, y_c, z_floor + SILL_H, lintel_z0, mullion_parts, glass_parts)
        return

    # Left and right window bays flanking the entrance doors
    dx0 = door_x - 0.5 * DOOR_W
    dx1 = door_x + 0.5 * DOOR_W
    # Transom above door up to WIN_TOP
    if WIN_TOP > DOOR_H:
        mullion_parts.append(prim.box(DOOR_W + 0.08, 0.08, 0.06,
                                      center=(door_x, y_c, z_floor + DOOR_H + 0.03)))
        glass_parts.append(prim.box(DOOR_W - 0.04, 0.015, WIN_TOP - DOOR_H - 0.06,
                                    center=(door_x, y_c, z_floor + 0.5 * (DOOR_H + WIN_TOP))))
    # Door jambs
    for jx in (dx0 - 0.04, dx1 + 0.04):
        mullion_parts.append(prim.box(0.08, 0.10, WIN_TOP, center=(jx, y_c, z_floor + 0.5 * WIN_TOP)))

    for bx0, bx1 in ((x0 + pil, dx0 - 0.08), (dx1 + 0.08, x1 - pil)):
        if bx1 - bx0 > 0.40:
            wall_parts.append(prim.box(bx1 - bx0, WALL_T, SILL_H,
                                       center=(0.5 * (bx0 + bx1), y_c, z_floor + 0.5 * SILL_H)))
            add_window_bay(bx0, bx1, y_c, z_floor + SILL_H, lintel_z0, mullion_parts, glass_parts)
        else:
            wall_parts.append(prim.box(max(0.05, bx1 - bx0), WALL_T, WIN_TOP,
                                       center=(0.5 * (bx0 + bx1), y_c, z_floor + 0.5 * WIN_TOP)))


def add_window_bay(x0, x1, y_c, z0, z1, mullion_parts, glass_parts):
    w = x1 - x0
    h = z1 - z0
    if w <= 0.1 or h <= 0.1:
        return
    glass_parts.append(prim.box(w - 0.04, 0.015, h - 0.04, center=(0.5 * (x0 + x1), y_c, 0.5 * (z0 + z1))))
    # Top/bottom frame + vertical mullions every ~1.4 m
    mullion_parts.append(prim.box(w, 0.07, 0.05, center=(0.5 * (x0 + x1), y_c, z0 + 0.025)))
    mullion_parts.append(prim.box(w, 0.07, 0.05, center=(0.5 * (x0 + x1), y_c, z1 - 0.025)))
    n_panes = max(1, int(round(w / 1.4)))
    for i in range(n_panes + 1):
        mx = x0 + i * (w / n_panes)
        mullion_parts.append(prim.box(0.05, 0.07, h, center=(mx, y_c, 0.5 * (z0 + z1))))


def add_glazed_wall_y(x_c, y0, y1, z_floor, z_ceil, wall_parts, mullion_parts, glass_parts):
    """Build a side wall along Y with storefront glazing."""
    span = y1 - y0
    pil = 0.45
    wall_parts.append(prim.box(WALL_T, pil, z_ceil - z_floor, center=(x_c, y0 + 0.5 * pil, 0.5 * (z_floor + z_ceil))))
    wall_parts.append(prim.box(WALL_T, pil, z_ceil - z_floor, center=(x_c, y1 - 0.5 * pil, 0.5 * (z_floor + z_ceil))))
    lintel_z0 = z_floor + WIN_TOP
    if z_ceil > lintel_z0:
        wall_parts.append(prim.box(WALL_T, span - 2.0 * pil, z_ceil - lintel_z0,
                                   center=(x_c, 0.5 * (y0 + y1), 0.5 * (lintel_z0 + z_ceil))))
    wy0, wy1 = y0 + pil, y1 - pil
    if wy1 - wy0 > 0.3:
        wall_parts.append(prim.box(WALL_T, wy1 - wy0, SILL_H,
                                   center=(x_c, 0.5 * (wy0 + wy1), z_floor + 0.5 * SILL_H)))
        w = wy1 - wy0
        h = lintel_z0 - (z_floor + SILL_H)
        z0 = z_floor + SILL_H
        glass_parts.append(prim.box(0.015, w - 0.04, h - 0.04, center=(x_c, 0.5 * (wy0 + wy1), z0 + 0.5 * h)))
        mullion_parts.append(prim.box(0.07, w, 0.05, center=(x_c, 0.5 * (wy0 + wy1), z0 + 0.025)))
        mullion_parts.append(prim.box(0.07, w, 0.05, center=(x_c, 0.5 * (wy0 + wy1), z0 + h - 0.025)))
        n_panes = max(1, int(round(w / 1.4)))
        for i in range(n_panes + 1):
            my = wy0 + i * (w / n_panes)
            mullion_parts.append(prim.box(0.07, 0.05, h, center=(x_c, my, z0 + 0.5 * h)))


def build_door_leaf(leaf_w, side):
    """Single glass + aluminium door leaf with pivot at its hinge edge."""
    xc = -side * 0.5 * leaf_w
    frame_t = 0.06
    top_f = prim.box(leaf_w, 0.045, frame_t, center=(xc, 0.0, DOOR_H - 0.5 * frame_t))
    bot_f = prim.box(leaf_w, 0.045, 0.14, center=(xc, 0.0, 0.07))
    st_l = prim.box(frame_t, 0.045, DOOR_H, center=(xc - 0.5 * leaf_w + 0.5 * frame_t, 0.0, 0.5 * DOOR_H))
    st_r = prim.box(frame_t, 0.045, DOOR_H, center=(xc + 0.5 * leaf_w - 0.5 * frame_t, 0.0, 0.5 * DOOR_H))
    pane = prim.box(leaf_w - 2.0 * frame_t, 0.015, DOOR_H - 0.14 - frame_t,
                    center=(xc, 0.0, 0.14 + 0.5 * (DOOR_H - 0.14 - frame_t)))
    handle = prim.box(0.03, 0.10, 0.35, center=(xc - side * (0.5 * leaf_w - 0.12), -0.05, 1.05))
    return merge(top_f, bot_f, st_l, st_r, pane, handle)


def build(p, rng):
    asm = Assembly()
    w, d, h = p.frente, p.fondo, p.altura
    hw, hd = 0.5 * w, 0.5 * d
    z_floor = SLAB_T
    z_ceil = z_floor + h
    z_roof_top = z_ceil + ROOF_T

    wall_parts, mullion_parts, glass_parts, canopy_parts = [], [], [], []

    # Concrete floor slab + exterior sidewalk apron
    apron_right = 1.60 if p.implantacion in ("esquina", "estacion_servicio") else 0.0
    apron_left = 1.60 if p.implantacion == "estacion_servicio" else 0.0
    floor_slab = prim.box(w, d, SLAB_T, center=(0.0, 0.0, 0.5 * SLAB_T))
    apron_front = prim.box(w + apron_left + apron_right, 1.60, SLAB_T * 0.85,
                           center=(0.5 * (apron_right - apron_left), -hd - 0.80, 0.5 * SLAB_T * 0.85))
    wall_parts += [floor_slab, apron_front]
    if apron_right > 0:
        wall_parts.append(prim.box(apron_right, d, SLAB_T * 0.85,
                                   center=(hw + 0.5 * apron_right, 0.0, 0.5 * SLAB_T * 0.85)))
    if apron_left > 0:
        wall_parts.append(prim.box(apron_left, d, SLAB_T * 0.85,
                                   center=(-hw - 0.5 * apron_left, 0.0, 0.5 * SLAB_T * 0.85)))

    # Roof slab + parapet walls (pretil)
    wall_parts.append(prim.box(w, d, ROOF_T, center=(0.0, 0.0, z_ceil + 0.5 * ROOF_T)))
    wall_parts.append(prim.box(w, WALL_T, PRETIL_H, center=(0.0, -hd + 0.5 * WALL_T, z_roof_top + 0.5 * PRETIL_H)))
    wall_parts.append(prim.box(w, WALL_T, PRETIL_H, center=(0.0, hd - 0.5 * WALL_T, z_roof_top + 0.5 * PRETIL_H)))
    wall_parts.append(prim.box(WALL_T, d - 2 * WALL_T, PRETIL_H,
                               center=(-hw + 0.5 * WALL_T, 0.0, z_roof_top + 0.5 * PRETIL_H)))
    wall_parts.append(prim.box(WALL_T, d - 2 * WALL_T, PRETIL_H,
                               center=(hw - 0.5 * WALL_T, 0.0, z_roof_top + 0.5 * PRETIL_H)))

    # Front (-Y) glazed storefront wall with entrance doors
    door_x = 0.18 * w if p.implantacion == "esquina" else 0.0
    add_glazed_wall_x(-hd + 0.5 * WALL_T, -hw, hw, z_floor, z_ceil, door_x,
                      wall_parts, mullion_parts, glass_parts)

    # Rear (+Y) solid wall with service door recess frame
    wall_parts.append(prim.box(w - 2 * WALL_T, WALL_T, h, center=(0.0, hd - 0.5 * WALL_T, z_floor + 0.5 * h)))
    mullion_parts.append(prim.box(1.05, 0.06, 2.15, center=(-0.25 * w, hd + 0.02, z_floor + 1.075)))

    # Left (-X) and Right (+X) walls depending on siting
    if p.implantacion == "entre_comercios":
        wall_parts.append(prim.box(WALL_T, d - 2 * WALL_T, h, center=(-hw + 0.5 * WALL_T, 0.0, z_floor + 0.5 * h)))
        wall_parts.append(prim.box(WALL_T, d - 2 * WALL_T, h, center=(hw - 0.5 * WALL_T, 0.0, z_floor + 0.5 * h)))
    elif p.implantacion == "esquina":
        wall_parts.append(prim.box(WALL_T, d - 2 * WALL_T, h, center=(-hw + 0.5 * WALL_T, 0.0, z_floor + 0.5 * h)))
        add_glazed_wall_y(hw - 0.5 * WALL_T, -hd + WALL_T, 0.18 * d, z_floor, z_ceil,
                          wall_parts, mullion_parts, glass_parts)
        wall_parts.append(prim.box(WALL_T, hd - WALL_T - 0.18 * d, h,
                                   center=(hw - 0.5 * WALL_T, 0.5 * (0.18 * d + hd - WALL_T), z_floor + 0.5 * h)))
    else:
        # estacion_servicio: side glazing on both sides in front sales zone
        for sx in (-hw + 0.5 * WALL_T, hw - 0.5 * WALL_T):
            add_glazed_wall_y(sx, -hd + WALL_T, 0.18 * d, z_floor, z_ceil,
                              wall_parts, mullion_parts, glass_parts)
            wall_parts.append(prim.box(WALL_T, hd - WALL_T - 0.18 * d, h,
                                       center=(sx, 0.5 * (0.18 * d + hd - WALL_T), z_floor + 0.5 * h)))

    # Interior rear bodega / cuarto frio partition wall with 1.20 m open doorway
    if p.bodega_interior:
        y_bod = 0.22 * d
        bod_w = w - 2.0 * WALL_T
        door_bod_w = 1.20
        wall_parts.append(prim.box(0.5 * (bod_w - door_bod_w), 0.15, h,
                                   center=(-0.25 * (bod_w + door_bod_w), y_bod, z_floor + 0.5 * h)))
        wall_parts.append(prim.box(0.5 * (bod_w - door_bod_w), 0.15, h,
                                   center=(0.25 * (bod_w + door_bod_w), y_bod, z_floor + 0.5 * h)))
        wall_parts.append(prim.box(door_bod_w, 0.15, h - 2.20,
                                   center=(0.0, y_bod, z_floor + 2.20 + 0.5 * (h - 2.20))))

    # Canopy / fascia (marquesina + cenefa elevada con marco)
    z_can_c = z_floor + WIN_TOP + 0.15 + 0.5 * CANOPY_H
    can_ext_r = CANOPY_PROJ if p.implantacion in ("esquina", "estacion_servicio") else 0.0
    can_ext_l = CANOPY_PROJ if p.implantacion == "estacion_servicio" else 0.0
    canopy_parts.append(prim.box(
        w + can_ext_l + can_ext_r,
        CANOPY_PROJ,
        CANOPY_H,
        center=(0.5 * (can_ext_r - can_ext_l), -hd - 0.5 * CANOPY_PROJ, z_can_c),
    ))
    # Raised fascia band above roof edge (cenefa luminosa) + central framed sign cabinet
    z_fas_c = z_can_c + 0.5 * CANOPY_H + 0.25
    canopy_parts.append(prim.box(
        w + can_ext_l + can_ext_r + 0.06,
        0.14,
        0.55,
        center=(0.5 * (can_ext_r - can_ext_l), -hd - CANOPY_PROJ + 0.07, z_fas_c),
    ))
    # Central forward-projecting sign cabinet (brand_slot) above entrance
    cab_w = min(3.20, 0.30 * w)
    canopy_parts.append(prim.box(
        cab_w + 0.14,
        0.22,
        1.15,
        center=(door_x, -hd - CANOPY_PROJ - 0.06, z_fas_c + 0.18),
    ))
    if can_ext_r > 0:
        canopy_parts.append(prim.box(CANOPY_PROJ, d, CANOPY_H, center=(hw + 0.5 * CANOPY_PROJ, 0.0, z_can_c)))
        canopy_parts.append(prim.box(
            0.14, d + 0.06, 0.55,
            center=(hw + CANOPY_PROJ - 0.07, 0.0, z_fas_c),
        ))
    if can_ext_l > 0:
        canopy_parts.append(prim.box(CANOPY_PROJ, d, CANOPY_H, center=(-hw - 0.5 * CANOPY_PROJ, 0.0, z_can_c)))
        canopy_parts.append(prim.box(
            0.14, d + 0.06, 0.55,
            center=(-hw - CANOPY_PROJ + 0.07, 0.0, z_fas_c),
        ))

    # Rooftop HVAC condenser units + vent pipe
    if p.equipos_azotea:
        for hx, hy, sx, sy, sz in (
            (-0.22 * w, 0.12 * d, 1.45, 1.05, 0.72),
            (0.18 * w, 0.16 * d, 1.15, 0.85, 0.60),
        ):
            mullion_parts.append(prim.box(sx, sy, sz, center=(hx, hy, z_roof_top + 0.5 * sz)))
            mullion_parts.append(prim.box(sx + 0.06, sy + 0.06, 0.06, center=(hx, hy, z_roof_top + sz + 0.03)))
        mullion_parts.append(prim.cylinder(0.05, 1.45, segments=10, z0=z_roof_top).translated(0.32 * w, 0.25 * d, 0.0))

    # Exterior trash bins flanking main entrance
    for s_bin in (-1.0, 1.0):
        bx = door_x + s_bin * (0.5 * DOOR_W + 0.35)
        mullion_parts.append(prim.cylinder(0.18, 0.72, segments=12, z0=SLAB_T * 0.85).translated(bx, -hd - 0.35, 0.0))

    # Double entrance doors (pivoting leaves)
    leaf_w = 0.5 * DOOR_W - 0.02
    asm.part(
        "puerta_izq",
        build_door_leaf(leaf_w, -1.0),
        "vidrio_claro",
        at=(door_x - 0.5 * DOOR_W, -hd + 0.5 * WALL_T, z_floor),
        parent="estructura",
        joint=hinge((0.0, 0.0, 1.0), -95.0, 0.0),
    )
    asm.part(
        "puerta_der",
        build_door_leaf(leaf_w, 1.0),
        "vidrio_claro",
        at=(door_x + 0.5 * DOOR_W, -hd + 0.5 * WALL_T, z_floor),
        parent="estructura",
        joint=hinge((0.0, 0.0, 1.0), 0.0, 95.0),
    )

    # Protective bollards along front apron
    if p.n_bolardos > 0:
        bol_mesh = prim.cylinder(0.08, 0.90, segments=12, z0=0.0)
        for i in range(p.n_bolardos):
            t = (i + 0.5) / p.n_bolardos
            bx = -hw + 0.6 + t * (w - 1.2)
            asm.part(
                "bolardo",
                bol_mesh,
                "acero_pintado_amarillo",
                at=(bx, -hd - 1.40, SLAB_T * 0.85),
                instance=i,
                parent="estructura",
            )

    # Exterior freestanding pylon totem (tubular mast + pedestal + light-box cabinet, brand-free)
    if p.n_totem > 0:
        tot_ped = prim.box(0.54, 0.54, 0.35, center=(0.0, 0.0, 0.175))
        tot_mast = prim.cylinder(0.14, 4.90, segments=16, z0=0.35)
        tot_box = prim.box(2.10, 0.38, 1.25, center=(0.0, 0.0, 5.75))
        tot_rim_t = prim.box(2.18, 0.44, 0.08, center=(0.0, 0.0, 6.41))
        tot_rim_b = prim.box(2.18, 0.44, 0.08, center=(0.0, 0.0, 5.09))
        asm.part(
            "totem",
            merge(tot_ped, tot_mast, tot_box, tot_rim_t, tot_rim_b),
            fascia_material(p.paleta),
            at=(hw + 1.55 if p.implantacion != "entre_comercios" else hw - 0.90, -hd - 1.65, 0.0),
            instance=0,
            parent="estructura",
        )

    asm.socket("SOCKET_entrada", (door_x, -hd - 0.80, SLAB_T * 0.85))
    asm.socket("SOCKET_interior", (0.0, -0.15 * d, z_floor))

    asm.part("estructura", merge(wall_parts), wall_material(p.paleta))
    asm.part("canceleria", merge(mullion_parts), "aluminio_liso", parent="estructura")
    asm.part("vidrios", merge(glass_parts), "vidrio_claro", parent="estructura")
    asm.part("marquesina", merge(canopy_parts), fascia_material(p.paleta), parent="estructura")
    return asm
