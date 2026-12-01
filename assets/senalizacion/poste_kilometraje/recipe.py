# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Poste de kilometraje (SII-14, NOM-034-SCT2/SEDATU-2022): vertical highway kilometre
marker plate in galvanized steel with replaceable reflective face and steel post."""

from mxp.recipe import Params, Float, Choice, Assembly, prim, shapes, merge

PARAMS = Params(
    ancho=Float(0.30, min=0.25, max=0.45, unit="m", label=("Ancho del tablero", "Plate width")),
    alto=Float(0.75, min=0.50, max=0.90, unit="m", label=("Alto del tablero", "Plate height")),
    altura_libre=Float(0.80, min=0.50, max=1.50, unit="m", label=("Altura libre", "Clearance height")),
    tipo_poste=Choice(
        "canal_u",
        ["canal_u", "ptr", "redondo"],
        label=("Tipo de poste", "Post type"),
        option_labels={
            "canal_u": ("Canal U", "U-channel"),
            "ptr": ("PTR cuadrado", "Square PTR tube"),
            "redondo": ("Tubo redondo", "Round pipe"),
        },
    ),
    color_cara=Choice(
        "blanco",
        ["blanco", "verde"],
        label=("Color de cara", "Face colour"),
        option_labels={
            "blanco": ("Blanco (Federal / estatal)", "White (Federal / state)"),
            "verde": ("Verde (Autopista)", "Green (Expressway)"),
        },
    ),
)

BOARD_T = 0.002
FACE_T = 0.001
BRACKET_D = 0.005


def build_post(tipo_poste, height):
    if tipo_poste == "ptr":
        w = 0.051
        body = prim.box(w, w, height, center=(0.0, 0.0, height * 0.5))
        cap = prim.box(w + 0.004, w + 0.004, 0.008, center=(0.0, 0.0, height + 0.004))
        return merge(body, cap), w, w
    if tipo_poste == "redondo":
        d = 0.0603
        r = d * 0.5
        body = prim.cylinder(r, height, segments=16, z0=0.0)
        cap = prim.cylinder(r + 0.002, 0.008, segments=16, z0=height)
        return merge(body, cap), d, d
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
    return prim.extrude(prof, height, z0=0.0), w, d


def build(p, rng):
    asm = Assembly()
    z_board_center = p.altura_libre + 0.5 * p.alto
    z_post_top = z_board_center + 0.44 * p.alto

    post_mesh, post_w, post_d = build_post(p.tipo_poste, z_post_top)
    asm.part("poste", post_mesh, "lamina_galvanizada")

    y_socket = -0.5 * post_d - BRACKET_D
    asm.socket("SOCKET_tablero", (0.0, y_socket, z_board_center))

    prof = shapes.rounded_rect(p.ancho, p.alto, 0.025, segments=3)
    plate = prim.extrude(prof, BOARD_T, z0=0.0).rotated(90.0, 0.0, 0.0)
    brackets = []
    for dz in (0.28 * p.alto, -0.28 * p.alto):
        strap = prim.box(p.ancho * 0.6, BRACKET_D, 0.024, center=(0.0, 0.5 * BRACKET_D, dz))
        clamp = prim.box(
            post_w + 0.010,
            post_d + 0.010,
            0.020,
            center=(0.0, BRACKET_D + 0.5 * post_d, dz),
        )
        brackets += [strap, clamp]

    asm.part(
        "tablero",
        merge([plate] + brackets),
        "lamina_galvanizada",
        at="SOCKET_tablero",
        parent="poste",
    )

    face = prim.extrude(prof, FACE_T + 0.0002, z0=0.0).rotated(90.0, 0.0, 0.0)
    face = face.translated(0.0, 0.0002, 0.0)
    asm.part(
        "cara",
        face,
        "senal_" + p.color_cara,
        at=(0.0, y_socket - BOARD_T, z_board_center),
        parent="tablero",
        texture=f"textures/sii14_{p.color_cara}.png",
        uv_bounds=(-0.5 * p.ancho, 0.5 * p.ancho, -0.5 * p.alto, 0.5 * p.alto),
    )
    return asm
