# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Anuncio de lona: advertising sign made of a rectangular steel-tube frame covered with printed vinyl canvas,
sometimes with fluorescent lamps inside. Mounts flat on a wall, as a projecting flag, on a pole or on a roof.

Mounting plane y = 0 (wall) with the face towards −Y; the sign is centred on x = 0 and its lowest point is
at ``z = 0`` (lift it to the wanted height with ``at``). The canvas carries only
colour bands and a blank slot: brands are added by the user.
"""

from mxp.recipe import Assembly, Bool, Choice, Float, Params, merge, prim

PARAMS = Params(
    montaje=Choice(
        "pared",
        ["pared", "bandera", "poste", "azotea"],
        label=("Montaje", "Mounting"),
        option_labels={
            "pared": ("Pegado al muro", "Flat on the wall"),
            "bandera": ("Bandera (perpendicular)", "Projecting flag"),
            "poste": ("En poste", "On a pole"),
            "azotea": ("En azotea", "On the roof"),
        },
    ),
    ancho=Float(2.40, min=0.80, max=6.00, unit="m", label=("Ancho", "Width")),
    alto=Float(0.90, min=0.40, max=3.00, unit="m", label=("Alto", "Height")),
    color=Choice(
        "roja",
        ["roja", "azul", "amarilla", "verde", "blanca"],
        label=("Color de la lona", "Canvas colour"),
        option_labels={
            "roja": ("Roja", "Red"),
            "azul": ("Azul", "Blue"),
            "amarilla": ("Amarilla", "Yellow"),
            "verde": ("Verde", "Green"),
            "blanca": ("Blanca", "White"),
        },
    ),
    lamparas=Bool(True, label=("Con lámparas interiores", "Inner lamps")),
    encendido=Bool(False, label=("Encendido", "Lit")),
    doble_cara=Bool(False, label=("Doble cara", "Double sided")),
    alto_poste=Float(4.0, min=2.5, max=7.0, unit="m", label=("Altura al borde inferior (poste)", "Pole height")),
)

TUBE = 0.04


def frame(w, h, depth, z0=0.0):
    """Rectangular tube frame (outer ring front/back + cross braces) centred on x = 0, bottom at z0."""
    out = []
    for y in (0.0, -depth) if depth > 0.0 else (0.0,):
        out += [
            prim.box(w, TUBE, TUBE, center=(0.0, y, z0 + 0.5 * TUBE)),
            prim.box(w, TUBE, TUBE, center=(0.0, y, z0 + h - 0.5 * TUBE)),
            prim.box(TUBE, TUBE, h, center=(-0.5 * w + 0.5 * TUBE, y, z0 + 0.5 * h)),
            prim.box(TUBE, TUBE, h, center=(0.5 * w - 0.5 * TUBE, y, z0 + 0.5 * h)),
        ]
    if depth > 0.0:
        for sx in (-1.0, 1.0):
            for z in (z0 + 0.5 * TUBE, z0 + h - 0.5 * TUBE):
                out.append(prim.box(TUBE, depth, TUBE, center=(sx * (0.5 * w - 0.5 * TUBE), -0.5 * depth, z)))
    n = max(1, int(w / 0.8))
    for k in range(1, n):
        out.append(prim.box(TUBE * 0.8, TUBE * 0.8, h - 2 * TUBE, center=(-0.5 * w + k * w / n, 0.0, z0 + 0.5 * h)))
    return out


def build(p, rng):
    asm = Assembly()
    W, H = p.ancho, p.alto
    depth = 0.16
    flag = p.montaje == "bandera"
    if p.montaje == "pared":
        z0 = -0.5 * H
        parts = frame(W, H, depth, z0)
        for sx in (-0.45, 0.0, 0.45):
            parts.append(prim.box(0.05, 0.01, 0.05, center=(sx * W, 0.0, z0 + 0.5 * H)))
        face_y = -depth
    elif p.montaje == "bandera":
        # Frame lies in the plane x = 0 (perpendicular to the wall); arm bolted to the wall. Width runs along −Y.
        z0 = -0.5 * H
        raw = frame(W, H, 0.0, z0)
        parts = [m.rotated(0.0, 0.0, -90.0).translated(0.0, -0.5 * W - 0.25, 0.0) for m in raw]
        for z in (z0 + 0.1, z0 + H - 0.1):
            parts.append(prim.box(0.05, 0.30, 0.05, center=(0.0, -0.10, z)))
        parts.append(prim.box(0.14, 0.012, H * 0.8, center=(0.0, -0.006, 0.0)))
        face_y = 0.0
    elif p.montaje == "poste":
        z0 = p.alto_poste
        parts = frame(W, H, depth, z0)
        for sx in (-0.30, 0.30):
            parts.append(prim.cylinder(0.07, p.alto_poste + H, segments=10).translated(sx * W, -0.5 * depth, 0.0))
        parts.append(prim.box(0.40, 0.40, 0.03, center=(0.0, -0.5 * depth, 0.015)))
        face_y = -depth
    else:  # azotea
        z0 = 0.6
        parts = frame(W, H, depth, z0)
        n = max(2, int(W / 1.2) + 1)
        for k in range(n):
            x = -0.5 * W + 0.1 + k * (W - 0.2) / (n - 1)
            parts.append(prim.box(0.06, 0.06, z0 + 0.04, center=(x, -0.5 * depth, 0.5 * (z0 + 0.04))))
            parts.append(prim.box(0.30, 0.30, 0.02, center=(x, -0.5 * depth, 0.01)))
        face_y = -depth
    lift = 0.5 * H if p.montaje in ("pared", "bandera") else 0.0
    asm.part("estructura", merge(*parts).translated(0.0, 0.0, lift), "acero_pintado_gris")
    mat = "lona_" + p.color + ("_luz" if p.encendido else "")
    th = 0.012
    if flag:
        # canvas on both faces of the flag frame (x = ±), width along −Y
        panels = []
        for sx in (-1.0, 1.0):
            panels.append(
                prim.box(th, W - 2 * TUBE, H - 2 * TUBE, center=(sx * (0.5 * TUBE + 0.5 * th), -0.5 * W - 0.25, 0.0))
            )
        lona = merge(*panels)
        bands = merge(
            *[
                prim.box(
                    th * 1.6, W - 2 * TUBE, 0.16 * H, center=(sx * (0.5 * TUBE + 0.5 * th), -0.5 * W - 0.25, 0.32 * H)
                )
                for sx in (-1.0, 1.0)
            ]
        )
    else:
        zc = z0 + 0.5 * H
        faces = [(face_y - 0.5 * TUBE - 0.5 * th)]
        if p.doble_cara or p.montaje in ("poste", "azotea"):
            faces.append(0.5 * TUBE + 0.5 * th)
        lona = merge(*[prim.box(W - 2 * TUBE, th, H - 2 * TUBE, center=(0.0, y, zc)) for y in faces])
        bands = merge(
            *[prim.box(W - 2 * TUBE, th * 1.6, 0.16 * H, center=(0.0, y, z0 + 0.84 * H - TUBE)) for y in faces],
            *[prim.box(W - 2 * TUBE, th * 1.6, 0.10 * H, center=(0.0, y, z0 + 0.12 * H + TUBE)) for y in faces],
        )
    asm.part("lona", lona.translated(0.0, 0.0, lift), mat, parent="estructura")
    band_mat = "acero_pintado_blanco" if p.color != "blanca" else "acero_pintado_negro"
    asm.part("franjas", bands.translated(0.0, 0.0, lift), band_mat, parent="estructura")
    if p.lamparas:
        lamps = []
        if flag:
            for z in (-0.2 * H, 0.2 * H):
                lamps.append(prim.rod([(0.0, -0.25 - 0.1, z), (0.0, -W - 0.15, z)], 0.017, sides=8))
        else:
            for k in (0.30, 0.70):
                lamps.append(
                    prim.rod(
                        [
                            (-0.5 * W + 0.1, face_y + 0.5 * depth, z0 + k * H),
                            (0.5 * W - 0.1, face_y + 0.5 * depth, z0 + k * H),
                        ],
                        0.017,
                        sides=8,
                    )
                )
        asm.part(
            "lamparas",
            merge(*lamps).translated(0.0, 0.0, lift),
            "luz_led" if p.encendido else "plastico_blanco",
            parent="estructura",
        )
    asm.socket("SOCKET_centro", (0.0, face_y - 0.05, lift + (z0 + 0.5 * H if not flag else 0.0)))
    return asm
