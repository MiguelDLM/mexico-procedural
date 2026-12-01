# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Puente peatonal: Mexican pedestrian overpass bridge with steel Warren truss or concrete
girder, and switchback ramps, stairs, or mixed access per SICT / SEDATU / CDMX standards."""

import math
from mxp.recipe import Params, Float, Int, Bool, Choice, Assembly, prim, merge

PARAMS = Params(
    estructura=Choice(
        "armadura",
        ["armadura", "trabe_concreto"],
        label=("Sistema estructural", "Structural system"),
        option_labels={
            "armadura": ("Armadura metálica", "Steel truss"),
            "trabe_concreto": ("Trabe de concreto", "Concrete girder"),
        },
    ),
    acceso_izq=Choice(
        "rampa",
        ["rampa", "escalera"],
        label=("Acceso izquierdo (-X)", "Left access (-X)"),
        option_labels={"rampa": ("Rampa accesible", "Accessible ramp"), "escalera": ("Escalera", "Stairs")},
    ),
    acceso_der=Choice(
        "escalera",
        ["rampa", "escalera"],
        label=("Acceso derecho (+X)", "Right access (+X)"),
        option_labels={"rampa": ("Rampa accesible", "Accessible ramp"), "escalera": ("Escalera", "Stairs")},
    ),
    claro=Float(24.0, min=14.0, max=36.0, unit="m", label=("Claro principal", "Main span")),
    galibo=Float(5.50, min=5.00, max=6.20, unit="m", label=("Gálibo vertical", "Vertical clearance")),
    ancho=Float(2.20, min=2.00, max=3.00, unit="m", label=("Ancho de pasarela", "Deck width")),
    pendiente_rampa=Float(0.08, min=0.06, max=0.10, label=("Pendiente de rampa", "Ramp slope")),
    color_acero=Choice(
        "gris",
        ["gris", "amarillo", "negro"],
        label=("Color de acero", "Steel colour"),
        option_labels={"gris": ("Gris", "Grey"), "amarillo": ("Amarillo", "Yellow"), "negro": ("Negro", "Black")},
    ),
    techumbre=Bool(False, label=("Techumbre", "Canopy roof")),
    n_senales=Int(1, min=0, max=2, label=("Señales viales en puente", "Overhead road signs")),
    tipo_senal=Choice(
        "salida",
        ["salida", "poblados", "entronque"],
        label=("Contenido de señal", "Sign content"),
        option_labels={
            "salida": ("Salida de autopista (SID-10)", "Expressway exit (SID-10)"),
            "poblados": ("Poblados próximos (SID-11)", "Upcoming towns (SID-11)"),
            "entronque": ("Entronque / destinos (SID-9)", "Junction destinations (SID-9)"),
        },
    ),
    n_anuncios=Int(0, min=0, max=1, label=("Anuncio superior", "Overhead billboard")),
)

SIGN_TEXTURES = {
    "salida": "textures/sid10_salida.png",
    "poblados": "textures/sid11_poblados.png",
    "entronque": "textures/sid9_entronque.png",
}

RAIL_H = 1.25
POST_STEP = 2.0


def box_between(p0, p1, w, h):
    """Axis/arbitrary beam of cross-section (w, h) from p0 to p1."""
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    if length < 1e-6:
        return None
    mx, my, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]), 0.5 * (p0[2] + p1[2])
    pitch = -math.degrees(math.asin(max(-1.0, min(1.0, dz / length))))
    yaw = math.degrees(math.atan2(dy, dx))
    return prim.box(length, w, h).rotated(0.0, pitch, yaw).translated(mx, my, mz)


def add_railing(rails, rcols, p0, p1):
    """Add guardrail along segment p0 -> p1 (top, mid, handrail, posts) and a box collider."""
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    horiz = math.hypot(dx, dy)
    if horiz < 0.05:
        return
    for z_off, thick in ((RAIL_H, 0.045), (0.90, 0.035), (0.45, 0.030)):
        b = box_between((p0[0], p0[1], p0[2] + z_off), (p1[0], p1[1], p1[2] + z_off), thick, thick)
        if b is not None:
            rails.append(b)
    n_posts = max(1, int(math.ceil(horiz / POST_STEP)))
    for i in range(n_posts + 1):
        t = i / n_posts
        px = p0[0] + dx * t
        py = p0[1] + dy * t
        pz = p0[2] + dz * t
        rails.append(prim.box(0.045, 0.045, RAIL_H, center=(px, py, pz + 0.5 * RAIL_H)))
    c = box_between((p0[0], p0[1], p0[2] + 0.5 * RAIL_H), (p1[0], p1[1], p1[2] + 0.5 * RAIL_H), 0.08, RAIL_H)
    if c is not None:
        rcols.append(c)


def sloped_slab(y0, y1, z0, z1, x_center, width, thick):
    """Watertight sloped slab extruded along X."""
    prof = [(y0, max(0.0, z0 - thick)), (y1, max(0.0, z1 - thick)), (y1, z1), (y0, z0)]
    return (
        prim.extrude(prof, width, z0=-0.5 * width)
        .rotated(90.0, 0.0, 0.0)
        .rotated(0.0, 0.0, 90.0)
        .translated(x_center, 0.0, 0.0)
    )


def build_pier(x, y, z_top, width, struct_parts, struct_cols):
    """Concrete pier columns + cap beam + footing pad at (x, y)."""
    foot = prim.box(1.10, width + 0.50, 0.22, center=(x, y, 0.11))
    cap = prim.box(0.75, width + 0.30, 0.45, center=(x, y, z_top - 0.225))
    struct_parts += [foot, cap]
    struct_cols.append(prim.box(1.10, width + 0.50, z_top, center=(x, y, 0.5 * z_top)))
    col_h = z_top - 0.45
    if col_h > 0.1:
        for sy in (-0.34 * width, 0.34 * width):
            struct_parts.append(prim.cylinder(0.24, col_h, segments=12, z0=0.22).translated(x, y + sy, 0.0))


def build_support_pair(x, y, z_top, width, struct_parts, struct_cols):
    """Slender concrete/steel support columns for ramp/stair landings."""
    if z_top <= 0.25:
        return
    struct_parts.append(prim.box(0.50, width + 0.10, 0.15, center=(x, y, 0.075)))
    struct_cols.append(prim.box(0.50, width + 0.10, z_top, center=(x, y, 0.5 * z_top)))
    for sy in (-0.36 * width, 0.36 * width):
        struct_parts.append(prim.box(0.24, 0.24, z_top, center=(x, y + sy, 0.5 * z_top)))


def build_stairs(side, x_pier, z_deck, w_deck, w_acc, acc_parts, struct_parts, struct_cols, rails, rcols):
    """Two-flight U-turn switchback stairs parallel to Y on the sidewalk."""
    n_total = max(16, int(round(z_deck / 0.175)))
    if n_total % 2 == 1:
        n_total += 1
    n_flight = n_total // 2
    riser = z_deck / n_total
    tread = 0.30
    flight_len = n_flight * tread
    land_len = 1.50

    y_top_end = -0.5 * w_deck
    y_mid_start = y_top_end - flight_len
    y_mid_end = y_mid_start - land_len

    # Flight 1 (upper): descends along -Y at x_pier
    for i in range(n_flight):
        z_top_step = z_deck - i * riser
        y_s = y_top_end - (i + 0.5) * tread
        acc_parts.append(prim.box(w_acc, tread + 0.02, riser + 0.12, center=(x_pier, y_s, z_top_step - 0.5 * (riser + 0.12))))
    add_railing(rails, rcols, (x_pier - 0.5 * w_acc + 0.04, y_top_end, z_deck), (x_pier - 0.5 * w_acc + 0.04, y_mid_start, 0.5 * z_deck))
    add_railing(rails, rcols, (x_pier + 0.5 * w_acc - 0.04, y_top_end, z_deck), (x_pier + 0.5 * w_acc - 0.04, y_mid_start, 0.5 * z_deck))

    # Mid-landing connecting flight 1 and flight 2
    x_f2 = x_pier + side * (w_acc + 0.25)
    x_min_l = min(x_pier - 0.5 * w_acc, x_f2 - 0.5 * w_acc)
    x_max_l = max(x_pier + 0.5 * w_acc, x_f2 + 0.5 * w_acc)
    x_mid_l = 0.5 * (x_min_l + x_max_l)
    w_mid_l = x_max_l - x_min_l
    y_mid_c = 0.5 * (y_mid_start + y_mid_end)
    acc_parts.append(prim.box(w_mid_l, land_len, 0.22, center=(x_mid_l, y_mid_c, 0.5 * z_deck - 0.11)))
    build_support_pair(x_mid_l, y_mid_c, 0.5 * z_deck - 0.22, land_len * 0.7, struct_parts, struct_cols)
    # Outer back railing on mid-landing
    add_railing(rails, rcols, (x_min_l + 0.04, y_mid_end + 0.04, 0.5 * z_deck), (x_max_l - 0.04, y_mid_end + 0.04, 0.5 * z_deck))
    add_railing(rails, rcols, (x_min_l + 0.04, y_mid_start, 0.5 * z_deck), (x_min_l + 0.04, y_mid_end + 0.04, 0.5 * z_deck))
    add_railing(rails, rcols, (x_max_l - 0.04, y_mid_start, 0.5 * z_deck), (x_max_l - 0.04, y_mid_end + 0.04, 0.5 * z_deck))

    # Flight 2 (lower): ascends from Z=0 at y_top_end back to 0.5*z_deck at y_mid_start
    for i in range(n_flight):
        z_top_step = 0.5 * z_deck - i * riser
        z_bot_step = max(0.0, z_top_step - riser - 0.12)
        h_step = z_top_step - z_bot_step
        y_s = y_mid_start + (i + 0.5) * tread
        acc_parts.append(prim.box(w_acc, tread + 0.02, h_step, center=(x_f2, y_s, z_bot_step + 0.5 * h_step)))
    add_railing(rails, rcols, (x_f2 - 0.5 * w_acc + 0.04, y_mid_start, 0.5 * z_deck), (x_f2 - 0.5 * w_acc + 0.04, y_top_end, 0.0))
    add_railing(rails, rcols, (x_f2 + 0.5 * w_acc - 0.04, y_mid_start, 0.5 * z_deck), (x_f2 + 0.5 * w_acc - 0.04, y_top_end, 0.0))


def build_ramp(side, x_pier, z_deck, w_deck, w_ramp, slope, acc_parts, struct_parts, struct_cols, rails, rcols):
    """Four-flight zigzag accessible ramp parallel to Y along the sidewalk."""
    n_flights = 4
    dz = z_deck / n_flights
    run = dz / slope
    land_len = 1.60
    y_top = -0.5 * w_deck
    y_bot = y_top - run

    for k in range(n_flights):
        xk = x_pier + side * k * (w_ramp + 0.25)
        z_hi = z_deck - k * dz
        z_lo = z_hi - dz
        if k % 2 == 0:
            # Descend from y_top (z_hi) to y_bot (z_lo)
            acc_parts.append(sloped_slab(y_top, y_bot, z_hi, z_lo, xk, w_ramp, 0.22))
            add_railing(rails, rcols, (xk - 0.5 * w_ramp + 0.04, y_top, z_hi), (xk - 0.5 * w_ramp + 0.04, y_bot, z_lo))
            add_railing(rails, rcols, (xk + 0.5 * w_ramp - 0.04, y_top, z_hi), (xk + 0.5 * w_ramp - 0.04, y_bot, z_lo))
        else:
            # Descend from y_bot (z_hi) to y_top (z_lo)
            acc_parts.append(sloped_slab(y_bot, y_top, z_hi, z_lo, xk, w_ramp, 0.22))
            add_railing(rails, rcols, (xk - 0.5 * w_ramp + 0.04, y_bot, z_hi), (xk - 0.5 * w_ramp + 0.04, y_top, z_lo))
            add_railing(rails, rcols, (xk + 0.5 * w_ramp - 0.04, y_bot, z_hi), (xk + 0.5 * w_ramp - 0.04, y_top, z_lo))

        # Turn landing after flight k (except after the final ground arrival)
        if k < n_flights - 1:
            x_next = x_pier + side * (k + 1) * (w_ramp + 0.25)
            x_min = min(xk - 0.5 * w_ramp, x_next - 0.5 * w_ramp)
            x_max = max(xk + 0.5 * w_ramp, x_next + 0.5 * w_ramp)
            x_c = 0.5 * (x_min + x_max)
            w_l = x_max - x_min
            if k % 2 == 0:
                yc = y_bot - 0.5 * land_len
                y_out = y_bot - land_len + 0.04
                y_in = y_bot
            else:
                yc = y_top + 0.5 * land_len
                y_out = y_top + land_len - 0.04
                y_in = y_top
            acc_parts.append(prim.box(w_l, land_len, 0.22, center=(x_c, yc, z_lo - 0.11)))
            build_support_pair(x_c, yc, z_lo - 0.22, land_len * 0.7, struct_parts, struct_cols)
            add_railing(rails, rcols, (x_min + 0.04, y_out, z_lo), (x_max - 0.04, y_out, z_lo))
            add_railing(rails, rcols, (x_min + 0.04, y_in, z_lo), (x_min + 0.04, y_out, z_lo))
            add_railing(rails, rcols, (x_max - 0.04, y_in, z_lo), (x_max - 0.04, y_out, z_lo))


def build(p, rng):
    asm = Assembly()
    half_c = 0.5 * p.claro
    w = p.ancho
    z_bot = p.galibo

    struct_parts, struct_cols = [], []
    deck_parts = []
    acc_parts = []
    rails, rcols = [], []

    if p.estructura == "trabe_concreto":
        girder_h = 0.85
        z_deck = z_bot + girder_h
        # Prestressed concrete box girder + cantilevered sidewalk deck
        girder = prim.box(p.claro + 0.60, w * 0.62, girder_h - 0.20, center=(0.0, 0.0, z_bot + 0.5 * (girder_h - 0.20)))
        slab = prim.box(p.claro + 0.60, w, 0.20, center=(0.0, 0.0, z_deck - 0.10))
        deck_parts += [girder, slab]
        pier_z_top = z_bot
    else:
        # Steel Warren truss
        slab_t = 0.22
        z_deck = z_bot + slab_t
        truss_h = 2.25
        z_top = z_bot + truss_h
        slab = prim.box(p.claro + 0.40, w, slab_t, center=(0.0, 0.0, z_deck - 0.5 * slab_t))
        deck_parts.append(slab)

        n_panels = max(6, int(round(p.claro / 2.5)))
        if n_panels % 2 == 1:
            n_panels += 1
        panel_dx = p.claro / n_panels
        y_truss = 0.5 * w + 0.09
        for sy in (-y_truss, y_truss):
            # Bottom and top chords
            deck_parts.append(prim.box(p.claro + 0.30, 0.16, 0.18, center=(0.0, sy, z_bot + 0.09)))
            deck_parts.append(prim.box(p.claro + 0.30, 0.16, 0.16, center=(0.0, sy, z_top)))
            # Warren diagonals
            for i in range(n_panels):
                x0 = -half_c + i * panel_dx
                x1 = x0 + panel_dx
                if i % 2 == 0:
                    d = box_between((x0, sy, z_bot + 0.09), (x1, sy, z_top), 0.10, 0.10)
                else:
                    d = box_between((x0, sy, z_top), (x1, sy, z_bot + 0.09), 0.10, 0.10)
                if d is not None:
                    deck_parts.append(d)
        # Overhead lateral struts
        for i in range(0, n_panels + 1, 2):
            xi = -half_c + i * panel_dx
            deck_parts.append(prim.box(0.12, 2.0 * y_truss, 0.12, center=(xi, 0.0, z_top)))
        pier_z_top = z_bot

    # Main deck guardrails
    for sy in (-0.5 * w + 0.04, 0.5 * w - 0.04):
        add_railing(rails, rcols, (-half_c, sy, z_deck), (half_c, sy, z_deck))

    # Optional canopy roof over main span
    if p.techumbre:
        z_roof = z_deck + 2.55
        roof = prim.box(p.claro + 0.60, w + 0.50, 0.08, center=(0.0, 0.0, z_roof))
        deck_parts.append(roof)
        n_frames = max(4, int(round(p.claro / 4.0)))
        for i in range(n_frames + 1):
            xf = -half_c + i * (p.claro / n_frames)
            for sy in (-0.5 * w - 0.02, 0.5 * w + 0.02):
                deck_parts.append(prim.box(0.08, 0.08, 2.55, center=(xf, sy, z_deck + 1.275)))

    # Piers and top landing platforms at ±half_c
    w_ramp = max(1.55, w * 0.78)
    w_stair = max(1.80, w * 0.85)

    for side, acc_type in ((-1, p.acceso_izq), (1, p.acceso_der)):
        x_pier = side * (half_c + 0.5 * w)
        build_pier(x_pier, 0.0, pier_z_top, w, struct_parts, struct_cols)
        # Top landing platform
        acc_parts.append(prim.box(w, w, z_deck - pier_z_top if z_deck > pier_z_top else 0.22,
                                  center=(x_pier, 0.0, z_deck - 0.11)))
        # Railing on outer edge and back (+Y) edge of top landing
        x_outer = x_pier + side * (0.5 * w - 0.04)
        add_railing(rails, rcols, (x_outer, -0.5 * w + 0.04, z_deck), (x_outer, 0.5 * w - 0.04, z_deck))
        add_railing(rails, rcols, (x_pier - 0.5 * w + 0.04, 0.5 * w - 0.04, z_deck),
                    (x_pier + 0.5 * w - 0.04, 0.5 * w - 0.04, z_deck))

        if acc_type == "rampa":
            build_ramp(side, x_pier, z_deck, w, w_ramp, p.pendiente_rampa,
                       acc_parts, struct_parts, struct_cols, rails, rcols)
        else:
            build_stairs(side, x_pier, z_deck, w, w_stair,
                         acc_parts, struct_parts, struct_cols, rails, rcols)

    asm.socket("SOCKET_acceso_izq", (-half_c - 0.5 * w, 0.0, 0.0))
    asm.socket("SOCKET_acceso_der", (half_c + 0.5 * w, 0.0, 0.0))

    pasarela_mat = "concreto_aparente" if p.estructura == "trabe_concreto" else "acero_pintado_" + p.color_acero

    # Overhead road signs mounted on the front (-Y) face of the main span
    y_front = (0.5 * w + 0.17) if p.estructura == "armadura" else (0.5 * w)
    z_sign_c = (z_bot + 1.15) if p.estructura == "armadura" else (z_bot + 0.55)
    sign_w, sign_h = (3.05, 1.52) if p.claro >= 22.0 else (2.44, 1.22)
    if p.n_senales > 0:
        xs = [0.0] if p.n_senales == 1 else [-0.20 * p.claro, 0.20 * p.claro]
        tex_list = (
            [SIGN_TEXTURES[p.tipo_senal]]
            if p.n_senales == 1
            else [SIGN_TEXTURES["entronque"], SIGN_TEXTURES["salida"]]
        )
        for idx, (sx, tex) in enumerate(zip(xs, tex_list)):
            for bx in (sx - 0.30 * sign_w, sx + 0.30 * sign_w):
                deck_parts.append(prim.box(0.06, 0.14, sign_h * 0.75, center=(bx, -y_front - 0.04, z_sign_c)))
            sign_mesh = prim.box(sign_w, 0.025, sign_h)
            asm.part(
                "senal_puente",
                sign_mesh,
                "senal_verde",
                at=(sx, -y_front - 0.11, z_sign_c),
                instance=idx,
                parent="pasarela",
                texture=tex,
                uv_bounds=(-0.5 * sign_w, 0.5 * sign_w, -0.5 * sign_h, 0.5 * sign_h),
            )

    # Optional brand-free overhead billboard frame on the front (-Y) roof/top chord
    if p.n_anuncios > 0:
        bill_w = min(8.0, 0.50 * p.claro)
        bill_h = 2.20
        z_bill_base = (z_deck + 2.60) if p.techumbre else (z_deck + (2.25 if p.estructura == "armadura" else 1.30))
        z_bill_c = z_bill_base + 0.5 * bill_h
        y_bill = -y_front - 0.08
        for bx in (-0.36 * bill_w, 0.0, 0.36 * bill_w):
            deck_parts.append(prim.box(0.10, 0.10, bill_h + 0.35, center=(bx, y_bill + 0.08, z_bill_c - 0.10)))
        frame_top = prim.box(bill_w + 0.12, 0.10, 0.08, center=(0.0, 0.0, 0.5 * bill_h + 0.04))
        frame_bot = prim.box(bill_w + 0.12, 0.10, 0.08, center=(0.0, 0.0, -0.5 * bill_h - 0.04))
        frame_l = prim.box(0.08, 0.10, bill_h, center=(-0.5 * bill_w - 0.04, 0.0, 0.0))
        frame_r = prim.box(0.08, 0.10, bill_h, center=(0.5 * bill_w + 0.04, 0.0, 0.0))
        canvas = prim.box(bill_w, 0.04, bill_h)
        asm.part(
            "anuncio",
            merge(canvas, frame_top, frame_bot, frame_l, frame_r),
            "senal_blanco",
            at=(0.0, y_bill, z_bill_c),
            instance=0,
            parent="pasarela",
        )

    asm.part("estructura", merge(struct_parts), "concreto_aparente", colliders=struct_cols)
    asm.part("pasarela", merge(deck_parts), pasarela_mat, parent="estructura")
    asm.part("accesos", merge(acc_parts), "concreto_aparente", parent="estructura")
    asm.part("barandales", merge(rails), "acero_pintado_" + p.color_acero, parent="estructura", colliders=rcols)
    return asm
