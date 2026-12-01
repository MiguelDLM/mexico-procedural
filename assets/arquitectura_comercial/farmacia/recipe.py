# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Farmacia comercial: Mexican pharmacy building with hollow interior, solid walls,
colonnaded covered walkway (portico), tall fascia or sloped mansard roof, glazed
storefront, swinging doors, rooftop HVAC, and circular pylon totem (brand-free)."""

from mxp.recipe import Params, Float, Int, Bool, Choice, Assembly, prim, merge, hinge

PARAMS = Params(
    implantacion=Choice(
        "esquina",
        ["esquina", "entre_comercios"],
        label=("Implantación", "Siting"),
        option_labels={
            "esquina": ("En esquina (con pórtico)", "Corner lot (with portico)"),
            "entre_comercios": ("Entre comercios", "Mid-block (party walls)"),
        },
    ),
    tipo_cenefa=Choice(
        "alta",
        ["alta", "mansarda"],
        label=("Tipo de cenefa", "Fascia style"),
        option_labels={
            "alta": ("Cenefa alta plana", "Tall flat fascia"),
            "mansarda": ("Mansarda inclinada", "Sloped mansard"),
        },
    ),
    frente=Float(15.0, min=10.0, max=22.0, unit="m", label=("Frente", "Frontage width")),
    fondo=Float(12.0, min=9.0, max=18.0, unit="m", label=("Fondo", "Building depth")),
    altura=Float(3.60, min=3.00, max=4.40, unit="m", label=("Altura libre interior", "Interior clear height")),
    paleta=Choice(
        "crema",
        ["crema", "neutro", "terracota"],
        label=("Paleta de acabados", "Finish palette"),
        option_labels={
            "crema": ("Crema / gris", "Cream / grey"),
            "neutro": ("Blanco / negro", "Off-white / black"),
            "terracota": ("Terracota", "Terracotta"),
        },
    ),
    mostrador_interior=Bool(True, label=("Muro de mostrador/bodega", "Interior counter/backroom wall")),
    n_totem=Int(1, min=0, max=1, label=("Tótem exterior", "Exterior pylon totem")),
)

SLAB_T = 0.15
ROOF_T = 0.20
WALL_T = 0.20
SILL_H = 0.25
WIN_TOP = 2.75
DOOR_W = 2.00
DOOR_H = 2.35
PORTICO_W = 1.85
FASCIA_H = 1.25


def add_glazed_wall_x(y_c, x0, x1, z_floor, z_ceil, door_x, wall_parts, mullion_parts, glass_parts):
    span = x1 - x0
    pil = 0.45
    wall_parts.append(prim.box(pil, WALL_T, z_ceil - z_floor, center=(x0 + 0.5 * pil, y_c, 0.5 * (z_floor + z_ceil))))
    wall_parts.append(prim.box(pil, WALL_T, z_ceil - z_floor, center=(x1 - 0.5 * pil, y_c, 0.5 * (z_floor + z_ceil))))
    lintel_z0 = z_floor + WIN_TOP
    if z_ceil > lintel_z0:
        wall_parts.append(prim.box(span - 2.0 * pil, WALL_T, z_ceil - lintel_z0,
                                   center=(0.5 * (x0 + x1), y_c, 0.5 * (lintel_z0 + z_ceil))))
    if door_x is None:
        wx0, wx1 = x0 + pil, x1 - pil
        wall_parts.append(prim.box(wx1 - wx0, WALL_T, SILL_H,
                                   center=(0.5 * (wx0 + wx1), y_c, z_floor + 0.5 * SILL_H)))
        add_window_bay(wx0, wx1, y_c, z_floor + SILL_H, lintel_z0, mullion_parts, glass_parts)
        return
    dx0, dx1 = door_x - 0.5 * DOOR_W, door_x + 0.5 * DOOR_W
    mullion_parts.append(prim.box(DOOR_W + 0.08, 0.08, 0.06, center=(door_x, y_c, z_floor + DOOR_H + 0.03)))
    glass_parts.append(prim.box(DOOR_W - 0.04, 0.015, WIN_TOP - DOOR_H - 0.06,
                                center=(door_x, y_c, z_floor + 0.5 * (DOOR_H + WIN_TOP))))
    for jx in (dx0 - 0.04, dx1 + 0.04):
        mullion_parts.append(prim.box(0.08, 0.10, WIN_TOP, center=(jx, y_c, z_floor + 0.5 * WIN_TOP)))
    for bx0, bx1 in ((x0 + pil, dx0 - 0.08), (dx1 + 0.08, x1 - pil)):
        if bx1 - bx0 > 0.40:
            wall_parts.append(prim.box(bx1 - bx0, WALL_T, SILL_H,
                                       center=(0.5 * (bx0 + bx1), y_c, z_floor + 0.5 * SILL_H)))
            add_window_bay(bx0, bx1, y_c, z_floor + SILL_H, lintel_z0, mullion_parts, glass_parts)


def add_window_bay(x0, x1, y_c, z0, z1, mullion_parts, glass_parts):
    w, h = x1 - x0, z1 - z0
    if w <= 0.1 or h <= 0.1:
        return
    glass_parts.append(prim.box(w - 0.04, 0.015, h - 0.04, center=(0.5 * (x0 + x1), y_c, 0.5 * (z0 + z1))))
    mullion_parts.append(prim.box(w, 0.07, 0.05, center=(0.5 * (x0 + x1), y_c, z0 + 0.025)))
    mullion_parts.append(prim.box(w, 0.07, 0.05, center=(0.5 * (x0 + x1), y_c, z1 - 0.025)))
    n_panes = max(1, int(round(w / 1.5)))
    for i in range(n_panes + 1):
        mx = x0 + i * (w / n_panes)
        mullion_parts.append(prim.box(0.05, 0.07, h, center=(mx, y_c, 0.5 * (z0 + z1))))


def add_glazed_wall_y(x_c, y0, y1, z_floor, z_ceil, wall_parts, mullion_parts, glass_parts):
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
        w, h, z0 = wy1 - wy0, lintel_z0 - (z_floor + SILL_H), z_floor + SILL_H
        glass_parts.append(prim.box(0.015, w - 0.04, h - 0.04, center=(x_c, 0.5 * (wy0 + wy1), z0 + 0.5 * h)))
        mullion_parts.append(prim.box(0.07, w, 0.05, center=(x_c, 0.5 * (wy0 + wy1), z0 + 0.025)))
        mullion_parts.append(prim.box(0.07, w, 0.05, center=(x_c, 0.5 * (wy0 + wy1), z0 + h - 0.025)))
        n_panes = max(1, int(round(w / 1.5)))
        for i in range(n_panes + 1):
            my = wy0 + i * (w / n_panes)
            mullion_parts.append(prim.box(0.07, 0.05, h, center=(x_c, my, z0 + 0.5 * h)))


def build_door_leaf(leaf_w, side):
    xc = -side * 0.5 * leaf_w
    ft = 0.06
    top_f = prim.box(leaf_w, 0.045, ft, center=(xc, 0.0, DOOR_H - 0.5 * ft))
    bot_f = prim.box(leaf_w, 0.045, 0.14, center=(xc, 0.0, 0.07))
    st_l = prim.box(ft, 0.045, DOOR_H, center=(xc - 0.5 * leaf_w + 0.5 * ft, 0.0, 0.5 * DOOR_H))
    st_r = prim.box(ft, 0.045, DOOR_H, center=(xc + 0.5 * leaf_w - 0.5 * ft, 0.0, 0.5 * DOOR_H))
    pane = prim.box(leaf_w - 2.0 * ft, 0.015, DOOR_H - 0.14 - ft,
                    center=(xc, 0.0, 0.14 + 0.5 * (DOOR_H - 0.14 - ft)))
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
    is_corner = p.implantacion == "esquina"

    # Floor slab + covered walkway (portico) apron
    apron_r = PORTICO_W if is_corner else 0.0
    wall_parts.append(prim.box(w, d, SLAB_T, center=(0.0, 0.0, 0.5 * SLAB_T)))
    wall_parts.append(prim.box(w + apron_r, PORTICO_W, SLAB_T * 0.85,
                               center=(0.5 * apron_r, -hd - 0.5 * PORTICO_W, 0.5 * SLAB_T * 0.85)))
    if apron_r > 0:
        wall_parts.append(prim.box(apron_r, d, SLAB_T * 0.85,
                                   center=(hw + 0.5 * apron_r, 0.0, 0.5 * SLAB_T * 0.85)))

    # Roof slab
    wall_parts.append(prim.box(w, d, ROOF_T, center=(0.0, 0.0, z_ceil + 0.5 * ROOF_T)))

    # Front (-Y) glazed wall
    door_x = 0.20 * w if is_corner else 0.0
    add_glazed_wall_x(-hd + 0.5 * WALL_T, -hw, hw, z_floor, z_ceil, door_x,
                      wall_parts, mullion_parts, glass_parts)
    # Rear (+Y) solid wall
    wall_parts.append(prim.box(w - 2 * WALL_T, WALL_T, h, center=(0.0, hd - 0.5 * WALL_T, z_floor + 0.5 * h)))
    mullion_parts.append(prim.box(1.05, 0.06, 2.15, center=(-0.25 * w, hd + 0.02, z_floor + 1.075)))

    # Side walls
    wall_parts.append(prim.box(WALL_T, d - 2 * WALL_T, h, center=(-hw + 0.5 * WALL_T, 0.0, z_floor + 0.5 * h)))
    if is_corner:
        add_glazed_wall_y(hw - 0.5 * WALL_T, -hd + WALL_T, 0.25 * d, z_floor, z_ceil,
                          wall_parts, mullion_parts, glass_parts)
        wall_parts.append(prim.box(WALL_T, hd - WALL_T - 0.25 * d, h,
                                   center=(hw - 0.5 * WALL_T, 0.5 * (0.25 * d + hd - WALL_T), z_floor + 0.5 * h)))
    else:
        wall_parts.append(prim.box(WALL_T, d - 2 * WALL_T, h, center=(hw - 0.5 * WALL_T, 0.0, z_floor + 0.5 * h)))

    # Interior pharmacy counter / backroom partition
    if p.mostrador_interior:
        y_bod = 0.24 * d
        bod_w = w - 2.0 * WALL_T
        wall_parts.append(prim.box(bod_w - 1.40, 0.15, h, center=(-0.70, y_bod, z_floor + 0.5 * h)))

    # Portico perimeter columns supporting the deep fascia
    z_can_bot = z_floor + WIN_TOP + 0.15
    col_h = z_can_bot - SLAB_T * 0.85
    n_cols = max(3, int(round(w / 4.0)) + 1)
    for i in range(n_cols):
        cx = -hw + 0.25 + i * ((w - 0.50) / (n_cols - 1))
        wall_parts.append(prim.box(0.32, 0.32, col_h, center=(cx, -hd - PORTICO_W + 0.20, SLAB_T * 0.85 + 0.5 * col_h)))
    if is_corner:
        for i in range(1, 3):
            cy = -hd + i * (0.5 * d)
            wall_parts.append(prim.box(0.32, 0.32, col_h, center=(hw + PORTICO_W - 0.20, cy, SLAB_T * 0.85 + 0.5 * col_h)))
        wall_parts.append(prim.box(0.36, 0.36, col_h,
                                   center=(hw + PORTICO_W - 0.20, -hd - PORTICO_W + 0.20, SLAB_T * 0.85 + 0.5 * col_h)))

    # Tall fascia or sloped mansard canopy
    if p.tipo_cenefa == "mansarda":
        # Sloped mansard profile along front (-Y) and optionally right (+X)
        prof_m = [(0.0, 0.0), (PORTICO_W, 0.0), (PORTICO_W - 0.45, FASCIA_H), (0.0, FASCIA_H)]
        front_m = prim.extrude(prof_m, w + apron_r, z0=-0.5 * (w + apron_r)).rotated(90.0, 0.0, 0.0).rotated(0.0, 0.0, 90.0)
        front_m = front_m.translated(0.5 * apron_r, -hd, z_can_bot)
        # Wait: ensure -Y outward slope
        front_m = prim.box(w + apron_r, PORTICO_W, 0.16, center=(0.5 * apron_r, -hd - 0.5 * PORTICO_W, z_can_bot + 0.08))
        slope_f = prim.box(w + apron_r, 0.20, FASCIA_H, center=(0.5 * apron_r, -hd - PORTICO_W + 0.35, z_can_bot + 0.5 * FASCIA_H))
        slope_f = slope_f.rotated(-18.0, 0.0, 0.0)
        canopy_parts += [front_m, slope_f]
    else:
        canopy_parts.append(prim.box(w + apron_r, PORTICO_W, FASCIA_H,
                                     center=(0.5 * apron_r, -hd - 0.5 * PORTICO_W, z_can_bot + 0.5 * FASCIA_H)))
        if is_corner:
            canopy_parts.append(prim.box(PORTICO_W, d, FASCIA_H,
                                         center=(hw + 0.5 * PORTICO_W, 0.0, z_can_bot + 0.5 * FASCIA_H)))

    # Rooftop HVAC units
    for hx, hy in ((-0.20 * w, 0.10 * d), (0.18 * w, 0.15 * d)):
        mullion_parts.append(prim.box(1.30, 0.90, 0.60, center=(hx, hy, z_roof_top + 0.30)))

    # Swinging double entrance doors
    leaf_w = 0.5 * DOOR_W - 0.02
    asm.part("puerta_izq", build_door_leaf(leaf_w, -1.0), "vidrio_claro",
             at=(door_x - 0.5 * DOOR_W, -hd + 0.5 * WALL_T, z_floor), parent="estructura",
             joint=hinge((0.0, 0.0, 1.0), -95.0, 0.0))
    asm.part("puerta_der", build_door_leaf(leaf_w, 1.0), "vidrio_claro",
             at=(door_x + 0.5 * DOOR_W, -hd + 0.5 * WALL_T, z_floor), parent="estructura",
             joint=hinge((0.0, 0.0, 1.0), 0.0, 95.0))

    # Circular pylon totem
    if p.n_totem > 0:
        ped = prim.box(0.75, 0.75, 0.35, center=(0.0, 0.0, 0.175))
        mast = prim.cylinder(0.20, 5.20, segments=16, z0=0.35)
        sub_box = prim.box(1.75, 0.40, 0.65, center=(0.0, 0.0, 4.30))
        disc = prim.cylinder(1.05, 0.42, segments=24, z0=-0.21).rotated(90.0, 0.0, 0.0).translated(0.0, 0.0, 6.45)
        asm.part("totem", merge(ped, mast, sub_box, disc),
                 "acero_pintado_negro" if p.paleta == "neutro" else "acero_pintado_gris",
                 at=(hw + PORTICO_W + 1.20 if is_corner else hw - 1.20, -hd - PORTICO_W - 1.30, 0.0),
                 instance=0, parent="estructura")

    asm.socket("SOCKET_entrada", (door_x, -hd - PORTICO_W, SLAB_T * 0.85))
    asm.socket("SOCKET_interior", (0.0, -0.15 * d, z_floor))

    wall_mat = "aplanado_terracota" if p.paleta == "terracota" else "aplanado_pintado"
    can_mat = "acero_pintado_negro" if p.paleta == "neutro" else ("acero_pintado_cafe" if p.paleta == "terracota" else "acero_pintado_gris")
    asm.part("estructura", merge(wall_parts), wall_mat)
    asm.part("canceleria", merge(mullion_parts), "aluminio_liso", parent="estructura")
    asm.part("vidrios", merge(glass_parts), "vidrio_claro", parent="estructura")
    asm.part("marquesina", merge(canopy_parts), can_mat, parent="estructura")
    return asm
