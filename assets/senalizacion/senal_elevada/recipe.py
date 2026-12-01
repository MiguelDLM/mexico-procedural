# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Señal elevada (NOM-034-SCT2/SEDATU-2022 / SCT): overhead highway sign structures —
bandera sencilla (SID-13), bandera doble (SID-14), and tipo puente (SID-15), in either
single square box beam or 3D steel lattice truss."""

import math
from mxp.recipe import Params, Float, Int, Choice, Assembly, prim, merge

PARAMS = Params(
    configuracion=Choice(
        "puente",
        ["puente", "bandera_sencilla", "bandera_doble"],
        label=("Configuración", "Configuration"),
        option_labels={
            "puente": ("Tipo puente / pórtico (SID-15)", "Full-span gantry (SID-15)"),
            "bandera_sencilla": ("Bandera sencilla (SID-13)", "Single cantilever (SID-13)"),
            "bandera_doble": ("Bandera doble (SID-14)", "Double cantilever (SID-14)"),
        },
    ),
    estructura=Choice(
        "armadura",
        ["armadura", "cuadrada"],
        label=("Sistema estructural", "Structural system"),
        option_labels={
            "armadura": ("Armadura metálica", "Steel lattice truss"),
            "cuadrada": ("Sección cuadrada simple", "Single square box section"),
        },
    ),
    claro=Float(14.0, min=8.0, max=24.0, unit="m", label=("Claro / alcance", "Span / reach")),
    galibo=Float(5.50, min=5.00, max=6.50, unit="m", label=("Gálibo vertical", "Vertical clearance")),
    n_tableros=Int(2, min=1, max=3, label=("Número de tableros", "Number of sign boards")),
    acabado=Choice(
        "galvanizado",
        ["galvanizado", "gris", "negro"],
        label=("Acabado", "Finish"),
        option_labels={
            "galvanizado": ("Galvanizado", "Galvanized"),
            "gris": ("Pintado gris", "Painted grey"),
            "negro": ("Pintado negro", "Painted black"),
        },
    ),
)

TEXTURES = [
    "textures/sid9_entronque.png",
    "textures/sid11_poblados.png",
    "textures/sid10_salida.png",
]


def post_material(acabado):
    return "lamina_galvanizada" if acabado == "galvanizado" else "acero_pintado_" + acabado


def box_between(p0, p1, w, h):
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    if length < 1e-6:
        return None
    mx, my, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]), 0.5 * (p0[2] + p1[2])
    pitch = -math.degrees(math.asin(max(-1.0, min(1.0, dz / length))))
    yaw = math.degrees(math.atan2(dy, dx))
    return prim.box(length, w, h).rotated(0.0, pitch, yaw).translated(mx, my, mz)


def build_box_truss(x0, x1, z_c, depth, width):
    """Four-chord 3D steel lattice truss from x0 to x1 centered at z_c."""
    span = x1 - x0
    n = max(4, int(round(span / 1.1)))
    dx = span / n
    hd, hw = 0.5 * depth, 0.5 * width
    xc = 0.5 * (x0 + x1)
    parts = []
    # Four longitudinal chords
    for sy in (-hw, hw):
        for sz in (z_c - hd, z_c + hd):
            parts.append(prim.box(span + 0.08, 0.075, 0.075, center=(xc, sy, sz)))
    # Verticals + Warren diagonals on front/back faces and top/bottom plan lacing
    for i in range(n + 1):
        xi = x0 + i * dx
        for sy in (-hw, hw):
            parts.append(prim.box(0.055, 0.055, depth, center=(xi, sy, z_c)))
        for sz in (z_c - hd, z_c + hd):
            parts.append(prim.box(0.055, width, 0.055, center=(xi, 0.0, sz)))
        if i < n:
            x_next = xi + dx
            for sy in (-hw, hw):
                z_a, z_b = (z_c - hd, z_c + hd) if i % 2 == 0 else (z_c + hd, z_c - hd)
                d = box_between((xi, sy, z_a), (x_next, sy, z_b), 0.05, 0.05)
                if d is not None:
                    parts.append(d)
            d_top = box_between((xi, -hw, z_c + hd), (x_next, hw, z_c + hd), 0.045, 0.045)
            if d_top is not None:
                parts.append(d_top)
    return parts


def build_tower_column(x, z_top, lattice):
    """Vertical support column/tower at x from Z=0 to z_top."""
    parts = [prim.box(0.65, 0.75, 0.25, center=(x, 0.0, 0.125))]
    if not lattice:
        parts.append(prim.box(0.30, 0.30, z_top - 0.125, center=(x, 0.0, 0.5 * (z_top + 0.125))))
        col = prim.box(0.65, 0.75, z_top, center=(x, 0.0, 0.5 * z_top))
        return parts, col
    # Twin-column laced tower
    dy = 0.22
    for sy in (-dy, dy):
        parts.append(prim.box(0.14, 0.14, z_top - 0.125, center=(x, sy, 0.5 * (z_top + 0.125))))
    n_bays = max(4, int(round(z_top / 1.1)))
    dz = (z_top - 0.25) / n_bays
    for i in range(n_bays):
        z0 = 0.25 + i * dz
        z1 = z0 + dz
        parts.append(prim.box(0.10, 2.0 * dy, 0.06, center=(x, 0.0, z1)))
        d = box_between((x, -dy, z0), (x, dy, z1), 0.05, 0.05)
        if d is not None:
            parts.append(d)
    col = prim.box(0.65, 0.75, z_top, center=(x, 0.0, 0.5 * z_top))
    return parts, col


def build(p, rng):
    asm = Assembly()
    board_w, board_h = 3.05, 1.52
    z_board_c = p.galibo + 0.5 * board_h
    z_beam_c = z_board_c

    struct_parts, struct_cols = [], []
    is_truss = p.estructura == "armadura"
    beam_d = 0.55 if is_truss else 0.28
    beam_h = 0.70 if is_truss else 0.28

    if p.configuracion == "puente":
        half_c = 0.5 * p.claro
        z_top = z_beam_c + 0.5 * beam_h + 0.10
        for sx in (-half_c, half_c):
            tp, tc = build_tower_column(sx, z_top, is_truss)
            struct_parts += tp
            struct_cols.append(tc)
        if is_truss:
            struct_parts += build_box_truss(-half_c, half_c, z_beam_c, beam_h, beam_d)
        else:
            struct_parts.append(prim.box(p.claro + 0.30, beam_d, beam_h, center=(0.0, 0.0, z_beam_c)))
        struct_cols.append(prim.box(p.claro + 0.40, beam_d + 0.1, beam_h + 0.1, center=(0.0, 0.0, z_beam_c)))
        span_avail = p.claro - 1.2
        x_center_boards = 0.0

    elif p.configuracion == "bandera_sencilla":
        reach = min(6.2, max(3.6, 0.42 * p.claro))
        x_col = 0.5 * reach
        x_tip = -0.5 * reach
        z_top = z_beam_c + 0.5 * beam_h + 0.15
        tp, tc = build_tower_column(x_col, z_top, is_truss)
        struct_parts += tp
        struct_cols.append(tc)
        if is_truss:
            struct_parts += build_box_truss(x_tip, x_col, z_beam_c, beam_h, beam_d)
        else:
            struct_parts.append(prim.box(reach, beam_d, beam_h, center=(0.0, 0.0, z_beam_c)))
            struct_parts.append(prim.box(0.42, 0.42, beam_h + 0.14, center=(x_col, 0.0, z_beam_c)))
        struct_cols.append(prim.box(reach, beam_d + 0.1, beam_h + 0.1, center=(0.0, 0.0, z_beam_c)))
        span_avail = reach - 0.8
        x_center_boards = -0.35

    else:
        # bandera_doble: central post at X=0, arms extending to both sides
        reach = min(9.6, max(6.8, 0.72 * p.claro))
        half_r = 0.5 * reach
        z_top = z_beam_c + 0.5 * beam_h + 0.15
        tp, tc = build_tower_column(0.0, z_top, is_truss)
        struct_parts += tp
        struct_cols.append(tc)
        if is_truss:
            struct_parts += build_box_truss(-half_r, half_r, z_beam_c, beam_h, beam_d)
        else:
            struct_parts.append(prim.box(reach, beam_d, beam_h, center=(0.0, 0.0, z_beam_c)))
            struct_parts.append(prim.box(0.46, 0.46, beam_h + 0.16, center=(0.0, 0.0, z_beam_c)))
        struct_cols.append(prim.box(reach, beam_d + 0.1, beam_h + 0.1, center=(0.0, 0.0, z_beam_c)))
        span_avail = reach - 0.8
        x_center_boards = 0.0

    y_board = -0.5 * beam_d - 0.08
    asm.socket("SOCKET_viga", (0.0, y_board, z_beam_c))

    # Distribute n_tableros evenly along available span
    n = p.n_tableros
    if n == 1:
        xs = [x_center_boards]
    elif p.configuracion == "bandera_doble" and n == 2:
        xs = [-0.28 * span_avail, 0.28 * span_avail]
    else:
        step = min(board_w + 0.45, span_avail / max(1, n))
        xs = [x_center_boards + (i - 0.5 * (n - 1)) * step for i in range(n)]

    # Scale board width slightly if multiple boards sit on a short span
    eff_w = min(board_w, (span_avail / n) - 0.20) if n > 1 else min(board_w, span_avail)
    eff_w = max(1.80, eff_w)
    eff_h = eff_w * 0.5

    for i, bx in enumerate(xs):
        for sub in (-0.30 * eff_w, 0.30 * eff_w):
            struct_parts.append(prim.box(0.06, 0.12, eff_h * 0.80, center=(bx + sub, y_board + 0.05, z_board_c)))
        board_mesh = prim.box(eff_w, 0.025, eff_h)
        asm.part(
            "tablero",
            board_mesh,
            "senal_verde",
            at=(bx, y_board, z_board_c),
            instance=i,
            parent="estructura",
            texture=TEXTURES[i % len(TEXTURES)],
            uv_bounds=(-0.5 * eff_w, 0.5 * eff_w, -0.5 * eff_h, 0.5 * eff_h),
        )

    asm.part("estructura", merge(struct_parts), post_material(p.acabado), colliders=struct_cols)
    return asm
