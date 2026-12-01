# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Señal informativa de destino y aviso (NOM-034-SCT2/SEDATU-2022): twin-post and
cantilever (bandera) Mexican highway destination, exit, and advisory signs."""

from mxp.recipe import Params, Float, Bool, Choice, Assembly, prim, shapes, merge

PARAMS = Params(
    tipo=Choice(
        "confirmacion_poblados",
        ["confirmacion_poblados", "salida_autopista", "entronque_destinos", "aviso_basura", "aviso_seguridad"],
        label=("Tipo de señal", "Sign type"),
        option_labels={
            "confirmacion_poblados": ("Confirmación de poblados (SID-11)", "Town distance confirmation (SID-11)"),
            "salida_autopista": ("Salida de autopista (SID-10)", "Expressway exit (SID-10)"),
            "entronque_destinos": ("Entronque / destinos (SID-9)", "Junction destinations (SID-9)"),
            "aviso_basura": ("Aviso: No tire basura (SIR)", "Advisory: No littering (SIR)"),
            "aviso_seguridad": ("Aviso: Límites de velocidad (SIR)", "Advisory: Speed limits (SIR)"),
        },
    ),
    montaje=Choice(
        "doble_poste",
        ["doble_poste", "bandera"],
        label=("Estructura de montaje", "Mounting structure"),
        option_labels={
            "doble_poste": ("Doble poste", "Twin posts"),
            "bandera": ("Bandera elevada (voladizo)", "Overhead cantilever (bandera)"),
        },
    ),
    tamano=Choice(
        "244",
        ["152", "244", "305"],
        label=("Ancho de tablero (cm)", "Board width (cm)"),
        option_labels={
            "152": ("152 x 76 cm (Chico)", "152 x 76 cm (Small)"),
            "244": ("244 x 122 cm (Estándar)", "244 x 122 cm (Standard)"),
            "305": ("305 x 152 cm (Autopista)", "305 x 152 cm (Expressway)"),
        },
    ),
    altura_libre=Float(1.80, min=1.50, max=6.00, unit="m", label=("Altura libre", "Clearance height")),
    ceja_perimetral=Bool(True, label=("Ceja perimetral", "Perimetral flange")),
)

BOARD_SIZES = {"152": (1.52, 0.76), "244": (2.44, 1.22), "305": (3.05, 1.52)}
BOARD_T = 0.0025
FACE_T = 0.0012
FLANGE_D = 0.015
FLANGE_W = 0.004
BRACKET_D = 0.010

TEXTURES = {
    "confirmacion_poblados": ("senal_verde", "textures/sid11_poblados.png"),
    "salida_autopista": ("senal_verde", "textures/sid10_salida.png"),
    "entronque_destinos": ("senal_verde", "textures/sid9_entronque.png"),
    "aviso_basura": ("senal_blanco", "textures/sir_basura.png"),
    "aviso_seguridad": ("senal_blanco", "textures/sir_velocidad.png"),
}


def build_twin_posts(board_w, board_h, z_board_center):
    w = 0.102 if board_w >= 3.0 else 0.076
    height = z_board_center + 0.44 * board_h
    dx = 0.30 * board_w
    parts, cols = [], []
    for sx in (-dx, dx):
        post = prim.box(w, w, height, center=(sx, 0.0, height * 0.5))
        cap = prim.box(w + 0.006, w + 0.006, 0.010, center=(sx, 0.0, height + 0.005))
        parts += [post, cap]
        cols.append(prim.box(w, w, height, center=(sx, 0.0, height * 0.5)))
    return merge(parts), cols, w, dx


def build_cantilever(board_w, board_h, z_board_center):
    # Heavy vertical column on the right (+X) shoulder; arm extends left (-X)
    col_r = 0.11
    arm_r = 0.08
    x_col = 0.5 * board_w + 0.85
    z_arm = z_board_center
    z_top = z_arm + arm_r + 0.18

    column = prim.cylinder(col_r, z_top, segments=16, z0=0.0).translated(x_col, 0.0, 0.0)
    cap = prim.cylinder(col_r + 0.01, 0.02, segments=16, z0=z_top).translated(x_col, 0.0, 0.0)
    base_plate = prim.box(0.46, 0.46, 0.028, center=(x_col, 0.0, 0.014))

    x_left = -0.38 * board_w
    arm_len = x_col - x_left
    arm = prim.cylinder(arm_r, arm_len, segments=14, z0=0.0).rotated(0.0, -90.0, 0.0)
    arm = arm.translated(x_col, 0.0, z_arm)
    # Gusset collar at column-arm junction
    collar = prim.box(0.28, 0.24, 0.34, center=(x_col - 0.12, 0.0, z_arm))

    col_vert = prim.box(0.46, 0.46, z_top, center=(x_col, 0.0, z_top * 0.5))
    col_arm = prim.box(arm_len, arm_r * 2.0, arm_r * 2.0, center=(0.5 * (x_col + x_left), 0.0, z_arm))
    return merge(column, cap, base_plate, arm, collar), [col_vert, col_arm], arm_r * 2.0


def build(p, rng):
    asm = Assembly()
    board_w, board_h = BOARD_SIZES[p.tamano]

    # Cantilever (bandera) signs enforce at least 4.80 m clearance (5.50 m nominal)
    clearance = max(p.altura_libre, 4.80) if p.montaje == "bandera" else p.altura_libre
    z_board_center = clearance + 0.5 * board_h

    if p.montaje == "bandera":
        post_mesh, post_cols, post_d = build_cantilever(board_w, board_h, z_board_center)
        bracket_xs = (-0.28 * board_w, 0.28 * board_w)
    else:
        post_mesh, post_cols, post_d, dx = build_twin_posts(board_w, board_h, z_board_center)
        bracket_xs = (-dx, dx)

    asm.part("poste", post_mesh, "lamina_galvanizada", colliders=post_cols)

    y_socket = -0.5 * post_d - BRACKET_D
    asm.socket("SOCKET_tablero", (0.0, y_socket, z_board_center))

    prof = shapes.rounded_rect(board_w, board_h, 0.045, segments=3)
    plate = prim.extrude(prof, BOARD_T, z0=0.0).rotated(90.0, 0.0, 0.0)
    board_parts = [plate]

    if p.ceja_perimetral:
        path_3d = [(x, 0.5 * FLANGE_D, z) for x, z in prof]
        board_parts.append(prim.sweep(path_3d, shapes.rect(FLANGE_W, FLANGE_D), closed=True))

    # Rear horizontal stiffening rails (largueros) + post clamps
    for dz in (0.28 * board_h, -0.28 * board_h):
        rail = prim.box(board_w * 0.88, BRACKET_D, 0.036, center=(0.0, 0.5 * BRACKET_D, dz))
        board_parts.append(rail)

    if p.montaje == "bandera":
        for bx in bracket_xs:
            vert_rail = prim.box(0.045, BRACKET_D, board_h * 0.72, center=(bx, 0.5 * BRACKET_D, 0.0))
            clamp = prim.box(0.06, post_d + 0.02, post_d + 0.02, center=(bx, BRACKET_D + 0.5 * post_d, 0.0))
            board_parts += [vert_rail, clamp]
    else:
        for bx in bracket_xs:
            for dz in (0.28 * board_h, -0.28 * board_h):
                clamp = prim.box(post_d + 0.016, post_d + 0.016, 0.032,
                                 center=(bx, BRACKET_D + 0.5 * post_d, dz))
                board_parts.append(clamp)

    asm.part(
        "tablero",
        merge(board_parts),
        "lamina_galvanizada",
        at="SOCKET_tablero",
        parent="poste",
    )

    face = prim.extrude(prof, FACE_T + 0.0002, z0=0.0).rotated(90.0, 0.0, 0.0).translated(0.0, 0.0002, 0.0)
    mat, tex = TEXTURES[p.tipo]
    asm.part(
        "cara",
        face,
        mat,
        at=(0.0, y_socket - BOARD_T, z_board_center),
        parent="tablero",
        texture=tex,
        uv_bounds=(-0.5 * board_w, 0.5 * board_w, -0.5 * board_h, 0.5 * board_h),
    )
    return asm
