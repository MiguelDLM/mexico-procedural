# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Señal vial vertical (NOM-034-SCT2/SEDATU-2022): low-mounted Mexican road sign with
galvanized steel blank, replaceable reflective face, rear brackets, and steel post."""

import math
from mxp.recipe import Params, Float, Bool, Choice, Assembly, prim, shapes, merge

PARAMS = Params(
    tipo=Choice(
        "preventiva",
        ["preventiva", "restrictiva", "alto", "ceda_el_paso", "informativa"],
        label=("Tipo de señal", "Sign type"),
        option_labels={
            "preventiva": ("Preventiva (SP)", "Warning (SP)"),
            "restrictiva": ("Restrictiva (SR)", "Regulatory (SR)"),
            "alto": ("Alto (SR-6)", "Stop (SR-6)"),
            "ceda_el_paso": ("Ceda el paso (SR-7)", "Yield (SR-7)"),
            "informativa": ("Informativa (SI)", "Informative (SI)"),
        },
    ),
    tamano=Choice(
        "86",
        ["61", "71", "86", "117"],
        label=("Tamaño nominal (cm)", "Nominal size (cm)"),
        option_labels={
            "61": ("61 cm (Urbana secundaria)", "61 cm (Secondary urban)"),
            "71": ("71 cm (Urbana primaria)", "71 cm (Primary urban)"),
            "86": ("86 cm (Carretera estándar)", "86 cm (Standard highway)"),
            "117": ("117 cm (Autopista)", "117 cm (Expressway)"),
        },
    ),
    color_informativa=Choice(
        "verde",
        ["verde", "azul", "cafe", "blanco", "naranja"],
        label=("Color informativa", "Informative colour"),
        option_labels={
            "verde": ("Verde (Destino)", "Green (Destination)"),
            "azul": ("Azul (Servicios)", "Blue (Services)"),
            "cafe": ("Café (Turística)", "Brown (Tourist)"),
            "blanco": ("Blanco (Recomendación)", "White (Advisory)"),
            "naranja": ("Naranja (Obra)", "Orange (Work zone)"),
        },
    ),
    altura_libre=Float(2.10, min=1.50, max=2.50, unit="m", label=("Altura libre", "Clearance height")),
    tipo_poste=Choice(
        "ptr",
        ["ptr", "redondo", "canal_u"],
        label=("Tipo de poste", "Post type"),
        option_labels={
            "ptr": ("PTR cuadrado", "Square PTR tube"),
            "redondo": ("Tubo redondo", "Round pipe"),
            "canal_u": ("Canal U", "U-channel"),
        },
    ),
    acabado_poste=Choice(
        "galvanizado",
        ["galvanizado", "gris", "negro"],
        label=("Acabado del poste", "Post finish"),
        option_labels={
            "galvanizado": ("Galvanizado", "Galvanized"),
            "gris": ("Pintado gris", "Painted grey"),
            "negro": ("Pintado negro", "Painted black"),
        },
    ),
    tablero_adicional=Bool(False, label=("Placa adicional", "Supplementary plaque")),
    ceja_perimetral=Bool(True, label=("Ceja perimetral", "Perimetral flange")),
    simbolo=Choice(
        "predeterminado",
        ["predeterminado", "tope", "peatones", "no_estacionarse"],
        label=("Símbolo", "Symbol"),
        option_labels={
            "predeterminado": ("Predeterminado", "Default"),
            "tope": ("Tope / Reductor (SP-33)", "Speed bump (SP-33)"),
            "peatones": ("Peatones (SP-22)", "Pedestrians (SP-22)"),
            "no_estacionarse": ("No estacionarse (SR-22)", "No parking (SR-22)"),
        },
    ),
)

BOARD_T = 0.002
FACE_T = 0.001
FLANGE_D = 0.010
FLANGE_W = 0.003
BRACKET_D = 0.006
SUPP_GAP = 0.035

# NOM-034-SCT2/SEDATU-2022 standard dimensions (metres) by nominal tier
SIZE_SQ = {"61": 0.61, "71": 0.71, "86": 0.86, "117": 1.17}
SIZE_OCT = {"61": 0.76, "71": 0.86, "86": 0.86, "117": 1.17}
SIZE_TRI = {"61": 0.85, "71": 0.85, "86": 1.00, "117": 1.20}
SIZE_INF = {"61": (0.61, 0.45), "71": (0.71, 0.56), "86": (0.86, 0.61), "117": (1.17, 0.86)}
CORNER_R = {"61": 0.04, "71": 0.04, "86": 0.04, "117": 0.06}


def post_material(acabado):
    if acabado == "galvanizado":
        return "lamina_galvanizada"
    return "acero_pintado_" + acabado


def face_material(p):
    if p.tipo == "preventiva":
        return "senal_amarillo"
    if p.tipo == "restrictiva":
        return "senal_blanco"
    if p.tipo == "alto":
        return "senal_rojo"
    if p.tipo == "ceda_el_paso":
        return "senal_blanco"
    return "senal_" + p.color_informativa


def face_texture(p):
    if p.tipo == "preventiva":
        if p.simbolo in ("tope", "peatones"):
            return f"textures/sp_{p.simbolo}.png"
        return "textures/sp_curva.png"
    if p.tipo == "restrictiva":
        if p.simbolo == "no_estacionarse":
            return "textures/sr_no_estacionarse.png"
        return "textures/sr_velocidad_60.png"
    if p.tipo == "alto":
        return "textures/sr6_alto.png"
    if p.tipo == "ceda_el_paso":
        return "textures/sr7_ceda_el_paso.png"
    return f"textures/si_{p.color_informativa}.png"


def rotate_2d(pts, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return [(x * c - y * s, x * s + y * c) for x, y in pts]


def build_sign_profile(tipo, tamano):
    rc = CORNER_R[tamano]
    if tipo == "preventiva":
        s = SIZE_SQ[tamano]
        prof = rotate_2d(shapes.rounded_rect(s, s, rc, segments=3), 45.0)
        h = s * math.sqrt(2.0) - 2.0 * rc * (math.sqrt(2.0) - 1.0)
        return prof, s * math.sqrt(2.0), h
    if tipo == "restrictiva":
        s = SIZE_SQ[tamano]
        return shapes.rounded_rect(s, s, rc, segments=3), s, s
    if tipo == "alto":
        w = SIZE_OCT[tamano]
        rad = (w * 0.5) / math.cos(math.pi / 8.0)
        prof = [(rad * math.cos(math.radians(22.5 + 45.0 * i)),
                 rad * math.sin(math.radians(22.5 + 45.0 * i))) for i in range(8)]
        return prof, w, w
    if tipo == "ceda_el_paso":
        side = SIZE_TRI[tamano]
        rc_tri = 0.05
        r_vert = side / math.sqrt(3.0)
        r_cen = r_vert - 2.0 * rc_tri
        pts = []
        for theta in (150.0, 270.0, 30.0):
            cx = r_cen * math.cos(math.radians(theta))
            cy = r_cen * math.sin(math.radians(theta))
            pts += shapes.arc(rc_tri, theta - 60.0, theta + 60.0, segments=3, center=(cx, cy))
        # Bounding box height and centroid offset so bottom is symmetric
        ys = [y for _, y in pts]
        h = max(ys) - min(ys)
        mid_y = 0.5 * (max(ys) + min(ys))
        pts = [(x, y - mid_y) for x, y in pts]
        return pts, side, h
    w, h = SIZE_INF[tamano]
    return shapes.rounded_rect(w, h, rc, segments=3), w, h


def build_post(tipo_poste, tamano, height):
    if tipo_poste == "ptr":
        w = 0.064 if tamano == "117" else 0.051
        body = prim.box(w, w, height, center=(0.0, 0.0, height * 0.5))
        cap = prim.box(w + 0.004, w + 0.004, 0.008, center=(0.0, 0.0, height + 0.004))
        return merge(body, cap), w, w
    if tipo_poste == "redondo":
        d = 0.073 if tamano == "117" else 0.0603
        r = d * 0.5
        body = prim.cylinder(r, height, segments=16, z0=0.0)
        cap = prim.cylinder(r + 0.002, 0.008, segments=16, z0=height)
        return merge(body, cap), d, d
    # canal_u: 76 x 38 mm U-channel opening towards +Y (rear)
    w, d, t = 0.076, 0.038, 0.005
    hw, hd = w * 0.5, d * 0.5
    prof = [
        (-hw, -hd),
        (hw, -hd),
        (hw, hd),
        (hw - t, hd),
        (hw - t, -hd + t),
        (-hw + t, -hd + t),
        (-hw + t, hd),
        (-hw, hd),
    ]
    body = prim.extrude(prof, height, z0=0.0)
    return body, w, d


def make_board_plate(prof_2d, thickness):
    return prim.extrude(prof_2d, thickness, z0=0.0).rotated(90.0, 0.0, 0.0)


def make_flange(prof_2d):
    path_3d = [(x, 0.5 * FLANGE_D, z) for x, z in prof_2d]
    sec = shapes.rect(FLANGE_W, FLANGE_D)
    return prim.sweep(path_3d, sec, closed=True)


def make_bracket(post_w, post_d, board_w, z_local):
    strap_w = min(board_w * 0.55, max(0.24, post_w + 0.16))
    strap = prim.box(strap_w, BRACKET_D, 0.026, center=(0.0, 0.5 * BRACKET_D, z_local))
    clamp = prim.box(
        post_w + 0.010,
        post_d + 0.010,
        0.022,
        center=(0.0, BRACKET_D + 0.5 * post_d, z_local),
    )
    return [strap, clamp]


def build(p, rng):
    asm = Assembly()
    prof, board_w, board_h = build_sign_profile(p.tipo, p.tamano)

    supp_w = min(board_w * 0.85, SIZE_SQ[p.tamano])
    supp_h = 0.25 if p.tamano in ("61", "71") else 0.30
    supp_prof = shapes.rounded_rect(supp_w, supp_h, 0.03, segments=3) if p.tablero_adicional else None

    if p.tablero_adicional:
        z_supp_center = p.altura_libre + 0.5 * supp_h
        z_board_center = p.altura_libre + supp_h + SUPP_GAP + 0.5 * board_h
    else:
        z_supp_center = 0.0
        z_board_center = p.altura_libre + 0.5 * board_h

    z_post_top = z_board_center + 0.42 * board_h
    post_mesh, post_w, post_d = build_post(p.tipo_poste, p.tamano, z_post_top)
    asm.part("poste", post_mesh, post_material(p.acabado_poste))

    y_socket = -0.5 * post_d - BRACKET_D
    asm.socket("SOCKET_tablero", (0.0, y_socket, z_board_center))

    # Build tablero (local origin at SOCKET_tablero: back face of main board)
    board_parts = [make_board_plate(prof, BOARD_T)]
    if p.ceja_perimetral:
        board_parts.append(make_flange(prof))

    # Mounting brackets on back of main board
    if p.tipo == "ceda_el_paso":
        b_offsets = (0.14 * board_h, -0.10 * board_h)
    else:
        b_offsets = (0.22 * board_h, -0.22 * board_h)
    for dz in b_offsets:
        board_parts += make_bracket(post_w, post_d, board_w, dz)

    # Reflective face (local origin at front of main board)
    face_parts = [make_board_plate(prof, FACE_T + 0.0002).translated(0.0, 0.0002, 0.0)]

    if p.tablero_adicional:
        dz_supp = z_supp_center - z_board_center
        board_parts.append(make_board_plate(supp_prof, BOARD_T).translated(0.0, 0.0, dz_supp))
        if p.ceja_perimetral:
            board_parts.append(make_flange(supp_prof).translated(0.0, 0.0, dz_supp))
        board_parts += make_bracket(post_w, post_d, supp_w, dz_supp)
        face_parts.append(
            make_board_plate(supp_prof, FACE_T + 0.0002).translated(0.0, 0.0002, dz_supp)
        )

    asm.part(
        "tablero",
        merge(board_parts),
        "lamina_galvanizada",
        at="SOCKET_tablero",
        parent="poste",
    )
    asm.part(
        "cara",
        merge(face_parts),
        face_material(p),
        at=(0.0, y_socket - BOARD_T, z_board_center),
        parent="tablero",
        texture=face_texture(p),
        uv_bounds=(-0.5 * board_w, 0.5 * board_w, -0.5 * board_h, 0.5 * board_h),
    )
    return asm
