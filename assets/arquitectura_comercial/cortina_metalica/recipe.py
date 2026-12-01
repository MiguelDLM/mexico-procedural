# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Cortina metálica de local comercial: rolling steel shutter or sliding scissor grille.

Rolling styles: pecho de paloma (bellied slat with a central fold), flat slat, slotted slat and open tubular
grille. ``apertura`` goes from closed (0) through half drawn to fully rolled up (1); the wound slats thicken the
roll. ``tijera`` is the scissor grille that is pushed aside to one or both jambs. The opening spans X centred on
the origin, floor at z = 0, facade plane at y = 0, street side towards −Y.
"""

import math

from mxp.recipe import Assembly, Bool, Choice, Float, Int, Params, merge, prim, slider

PARAMS = Params(
    ancho=Float(2.60, min=0.50, max=12.0, unit="m", label=("Ancho del vano", "Opening width")),
    alto=Float(2.50, min=1.80, max=4.00, unit="m", label=("Alto del vano", "Opening height")),
    tipo=Choice(
        "pecho_paloma",
        ["pecho_paloma", "tira_plana", "perforada", "tubular", "tijera"],
        label=("Tipo de cortina", "Shutter type"),
        option_labels={
            "pecho_paloma": ("Pecho de paloma", "Bellied slat"),
            "tira_plana": ("Tira plana", "Flat slat"),
            "perforada": ("Perforada / ranurada", "Slotted slat"),
            "tubular": ("Tubular (reja enrollable)", "Tubular roller grille"),
            "tijera": ("Reja de tijera corrediza", "Sliding scissor grille"),
        },
    ),
    apertura=Float(0.0, min=0.0, max=1.0, label=("Apertura (0 cerrada, 1 abierta)", "Opening (0 closed, 1 open)")),
    caja=Bool(True, label=("Caja cubre rollo", "Roll hood")),
    hojas_tijera=Int(1, min=1, max=2, label=("Hojas de la reja de tijera", "Scissor grille leaves")),
    color=Choice(
        "galvanizada",
        ["galvanizada", "blanco", "gris", "rojo", "verde", "azul", "cafe", "negro"],
        label=("Color", "Colour"),
        option_labels={
            "galvanizada": ("Galvanizada", "Galvanised"),
            "blanco": ("Blanco", "White"),
            "gris": ("Gris", "Grey"),
            "rojo": ("Rojo", "Red"),
            "verde": ("Verde", "Green"),
            "azul": ("Azul", "Blue"),
            "cafe": ("Café", "Brown"),
            "negro": ("Negro", "Black"),
        },
    ),
)

SLAT_H = 0.060
GUIDE_W = 0.055


def material(color):
    return "lamina_galvanizada" if color == "galvanizada" else "acero_pintado_" + color


def along_x(profile, x0, x1):
    """Extrude a (y, z) profile along X from x0 to x1."""
    return prim.extrude(profile, x1 - x0).rotated(90.0, 0.0, 90.0).translated(x0, 0.0, 0.0)


def slat_profile(tipo):
    """Closed (depth, height) section of one slat; the street side is −depth."""
    t = 0.0016
    if tipo == "tira_plana":
        front = [(0.0, 0.0), (-0.005, 0.004), (-0.005, SLAT_H - 0.006), (0.004, SLAT_H)]
    else:
        front = [
            (0.002, 0.0),
            (-0.006, 0.006),
            (-0.012, 0.019),
            (-0.017, 0.030),
            (-0.012, 0.041),
            (-0.006, 0.053),
            (0.002, SLAT_H),
        ]
    return front + [(y + t, z) for y, z in reversed(front)]


def rolling_leaf(p, z_bottom):
    """Slats from the bottom bar up to the lintel."""
    hw = 0.5 * p.ancho - 0.012
    parts = []
    if p.tipo == "tubular":
        z = z_bottom + 0.06
        n_links = max(2, int(2 * hw / 0.16))
        row = 0
        while z < p.alto:
            parts.append(prim.rod([(-hw, 0.0, z), (hw, 0.0, z)], 0.006, sides=5))
            for i in range(n_links):
                x = -hw + (i + 0.5 + 0.25 * (row % 2)) * 2 * hw / (n_links + 0.25)
                parts.append(prim.box(0.018, 0.006, min(0.09, p.alto - z), center=(x, 0.0, z + 0.045)))
            z += 0.09
            row += 1
    else:
        prof = slat_profile(p.tipo)
        # Slats are counted from the top so the visible ones keep their place while the curtain rolls up
        k = 0
        while p.alto - k * SLAT_H > z_bottom + 0.02:
            z1 = p.alto - k * SLAT_H
            z0 = max(z1 - SLAT_H, z_bottom)
            squash = (z1 - z0) / SLAT_H
            section = [(y, z0 + z * squash) for y, z in prof]
            height = (z0 - z_bottom) / max(p.alto - z_bottom, 0.01)
            if p.tipo == "perforada" and 0.30 < height < 0.80 and k % 2 == 0:
                n = max(1, int(2 * hw / 0.14))
                step = 2 * hw / n
                for i in range(n):
                    parts.append(along_x(section, -hw + i * step, -hw + i * step + 0.04))
                low = [(y, z0 + z * squash * 0.18) for y, z in prof]
                high = [(y, z0 + (0.82 * SLAT_H + 0.18 * z) * squash) for y, z in prof]
                parts += [along_x(low, -hw, hw), along_x(high, -hw, hw)]
            else:
                parts.append(along_x(section, -hw, hw))
            k += 1
    # Bottom bar (angle), pull handles and, when closed, padlocks on their staples
    parts.append(prim.box(2 * hw, 0.030, 0.060, center=(0.0, -0.004, z_bottom + 0.030)))
    for s in (-1.0, 1.0):
        x = s * 0.55 * hw
        parts.append(
            prim.rod(
                [
                    (x - 0.06, -0.018, z_bottom + 0.035),
                    (x - 0.06, -0.055, z_bottom + 0.035),
                    (x + 0.06, -0.055, z_bottom + 0.035),
                    (x + 0.06, -0.018, z_bottom + 0.035),
                ],
                0.006,
                sides=6,
            )
        )
    if p.apertura <= 0.001:
        for s in (-1.0, 1.0):
            x = s * 0.82 * hw
            parts.append(prim.box(0.06, 0.025, 0.065, center=(x, -0.035, z_bottom + 0.045)))
            parts.append(
                prim.rod(
                    [
                        (x - 0.018, -0.035, z_bottom + 0.075),
                        (x - 0.018, -0.035, z_bottom + 0.105),
                        (x + 0.018, -0.035, z_bottom + 0.105),
                        (x + 0.018, -0.035, z_bottom + 0.075),
                    ],
                    0.005,
                    sides=6,
                    bend_radius=0.014,
                )
            )
    return merge(*parts)


def scissor_leaf(width, closed, alto):
    """One scissor-grille leaf of extended ``width`` whose fixed edge is at x = 0; lattice pinches as it opens."""
    span = max(width * closed, 0.12)
    n = max(2, int(width / 0.14))
    step = span / n
    parts = []
    for i in range(n + 1):
        x = i * step
        parts.append(prim.box(0.012, 0.016, alto - 0.04, center=(x, 0.0, 0.5 * alto)))
    rest = width / n
    reach = math.sqrt(max(rest * rest * 1.25 - step * step, 0.0025))  # bar length is constant
    for j in range(int((alto - 0.15) / 0.55) + 1):
        z = 0.12 + j * 0.55
        top = min(z + reach, alto - 0.05)
        for i in range(n):
            x0, x1 = i * step, (i + 1) * step
            parts.append(prim.rod([(x0, -0.012, z), (x1, -0.012, top)], 0.004, sides=4))
            parts.append(prim.rod([(x0, 0.012, top), (x1, 0.012, z)], 0.004, sides=4))
    parts.append(prim.box(0.035, 0.035, alto - 0.02, center=(span, 0.0, 0.5 * alto)))  # leading post
    return merge(*parts)


def build(p, rng):
    asm = Assembly()
    W, H = p.ancho, p.alto
    hw = 0.5 * W
    mat = material(p.color)
    frame = []
    if p.tipo == "tijera":
        frame.append(prim.box(W + 2 * GUIDE_W, 0.07, 0.05, center=(0.0, 0.0, H + 0.025)))  # top track
        frame.append(prim.box(W, 0.05, 0.008, center=(0.0, 0.0, 0.004)))  # floor track
        for s in (-1.0, 1.0):
            frame.append(prim.box(GUIDE_W, 0.07, H, center=(s * (hw + 0.5 * GUIDE_W), 0.0, 0.5 * H)))
        asm.part("marco", merge(*frame), "acero_pintado_negro")
        closed = 1.0 - p.apertura
        leaf_w = W / p.hojas_tijera
        for i in range(p.hojas_tijera):
            side = -1.0 if i == 0 else 1.0
            mesh = scissor_leaf(leaf_w, closed, H)
            if side > 0:
                mesh = mesh.scaled(-1.0, 1.0, 1.0).ensure_outward()
            asm.part(
                "hoja",
                mesh,
                mat,
                at=(side * hw, 0.0, 0.0),
                instance=i,
                parent="marco",
                joint=slider((-side, 0.0, 0.0), 0.0, leaf_w),
            )
        for i in range(p.hojas_tijera, 2):
            # Second slot stays as the receiving lock plate of a single leaf
            asm.part(
                "hoja",
                prim.box(0.02, 0.05, 0.25, center=(0.0, 0.0, 1.05)),
                mat,
                at=(hw - 0.01, 0.0, 0.0),
                instance=i,
                parent="marco",
            )
        asm.part(
            "mecanismo", prim.box(W, 0.025, 0.025, center=(0.0, 0.0, H - 0.005)), "acero_pintado_negro", parent="marco"
        )
    else:
        for s in (-1.0, 1.0):
            x = s * (hw + 0.5 * GUIDE_W - 0.012)
            frame.append(prim.box(GUIDE_W, 0.012, H, center=(x, -0.028, 0.5 * H)))
            frame.append(prim.box(GUIDE_W, 0.012, H, center=(x, 0.022, 0.5 * H)))
            frame.append(prim.box(0.012, 0.062, H, center=(x + s * 0.5 * GUIDE_W, -0.003, 0.5 * H)))
        # Radius of the roll: shaft plus the wound slats (each turn adds ≈ 14 mm)
        wound = p.apertura * H
        r_roll = math.sqrt(0.055 * 0.055 + wound * 0.014 / math.pi)
        z_axis = H + 0.17
        if p.caja:
            hood = [
                (-0.19, H),
                (-0.19, H + 0.26),
                (-0.12, H + 0.34),
                (0.03, H + 0.34),
                (0.03, H + 0.32),
                (-0.11, H + 0.32),
                (-0.17, H + 0.25),
                (-0.17, H + 0.02),
                (-0.05, H + 0.02),
                (-0.05, H),
            ]
            frame.append(along_x(hood, -hw - GUIDE_W, hw + GUIDE_W))
            y_axis = -0.05
        else:
            y_axis = -0.13
        for s in (-1.0, 1.0):
            x = s * (hw + GUIDE_W)
            frame.append(prim.box(0.012, 0.28, 0.34, center=(x, y_axis - 0.02, z_axis)))
        asm.part("marco", merge(*frame), mat if p.caja else "acero_pintado_gris")
        roll = []
        length = W + 2 * GUIDE_W - 0.03
        turns = prim.cylinder(r_roll, length, segments=18, z0=-0.5 * length).rotated(0.0, 90.0, 0.0)
        roll.append(turns.translated(0.0, y_axis, z_axis))
        # Edge ridges of the wound slats
        n_ridge = int((r_roll - 0.055) / 0.007)
        for k in range(n_ridge + 1):
            r = 0.058 + k * 0.007
            for s in (-1.0, 1.0):
                ring = prim.tube(r, r - 0.0025, 0.004, segments=18).rotated(0.0, 90.0, 0.0)
                roll.append(ring.translated(s * (0.5 * length + 0.003), y_axis, z_axis))
        asm.part("mecanismo", merge(*roll), mat, parent="marco")
        z_bottom = min(p.apertura * H, H - 0.07)
        leaf = rolling_leaf(p, z_bottom)
        asm.part("hoja", leaf, mat, instance=0, parent="marco", joint=slider((0.0, 0.0, 1.0), 0.0, H))
        lock = prim.box(0.05, 0.02, 0.09, center=(hw - 0.02, -0.045, 1.0))
        asm.part("hoja", lock, "acero_pintado_gris", instance=1, parent="marco")
    asm.socket("SOCKET_vano", (0.0, 0.0, 0.0))
    return asm
