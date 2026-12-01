# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Toldo / techado al frente de un local: shade over a Mexican shopfront.

- ``retractil``: roll-up awning on folding arms, ``extension`` from rolled to fully out.
- ``capota``: curved fixed canvas hood on a tube frame.
- ``lona``: sloped fixed canvas on a tube frame.
- ``lamina``: corrugated-sheet shed roof (tejabán), optionally on front posts.
- ``marquesina``: cantilevered concrete slab.

Mounted on the wall plane y = 0, centred on x = 0, projecting towards −Y; ``altura`` is the fixing height.
"""

import math

from mxp.recipe import Assembly, Bool, Choice, Float, Params, merge, prim, shapes, slider

PARAMS = Params(
    tipo=Choice(
        "retractil",
        ["retractil", "capota", "lona", "lamina", "marquesina"],
        label=("Tipo de techado", "Canopy type"),
        option_labels={
            "retractil": ("Toldo enrollable de brazos", "Retractable arm awning"),
            "capota": ("Capota fija curva", "Fixed curved hood"),
            "lona": ("Toldo fijo de lona", "Fixed canvas awning"),
            "lamina": ("Tejabán de lámina", "Corrugated sheet roof"),
            "marquesina": ("Marquesina de concreto", "Concrete canopy slab"),
        },
    ),
    ancho=Float(3.0, min=0.8, max=12.0, unit="m", label=("Ancho", "Width")),
    vuelo=Float(1.20, min=0.50, max=2.50, unit="m", label=("Vuelo", "Projection")),
    altura=Float(2.90, min=2.30, max=4.50, unit="m", label=("Altura de fijación", "Fixing height")),
    extension=Float(1.0, min=0.0, max=1.0, label=("Extensión (toldo enrollable)", "Extension (retractable)")),
    color=Choice(
        "roja",
        ["roja", "verde", "azul", "amarilla", "blanca"],
        label=("Color de lona", "Canvas colour"),
        option_labels={
            "roja": ("Roja", "Red"),
            "verde": ("Verde", "Green"),
            "azul": ("Azul", "Blue"),
            "amarilla": ("Amarilla", "Yellow"),
            "blanca": ("Blanca", "White"),
        },
    ),
    franjas=Bool(True, label=("Franjas con blanco", "White stripes")),
    faldon=Bool(True, label=("Faldón ondulado", "Scalloped valance")),
    postes=Bool(False, label=("Postes al frente (tejabán)", "Front posts (sheet roof)")),
)

SLOPE = 0.24
STRIPE = 0.28


def along_x(profile, x0, x1):
    return prim.extrude(profile, x1 - x0).rotated(90.0, 0.0, 90.0).translated(x0, 0.0, 0.0)


def band(curve, t=0.006):
    """Closed (y, z) section of a thin sheet following ``curve``."""
    return curve + [(y, z - t) for y, z in reversed(curve)]


def stripes(p):
    """(instance, x0, x1) strips across the width."""
    n = max(2, int(round(p.ancho / STRIPE)))
    step = p.ancho / n
    return [(i % 2, -0.5 * p.ancho + i * step, -0.5 * p.ancho + (i + 1) * step) for i in range(n)]


def scallop(x0, x1, y, z_top, drop=0.17):
    """Hanging valance flap with a rounded lower edge."""
    n = 6
    prof = [(x0, z_top), (x0, z_top - drop)]
    for i in range(1, n):
        t = i / n
        prof.append((x0 + (x1 - x0) * t, z_top - drop - 0.05 * math.sin(math.pi * t)))
    prof += [(x1, z_top - drop), (x1, z_top)]
    return prim.extrude(shapes.ccw(prof), 0.004).rotated(90.0, 0.0, 0.0).translated(0.0, y + 0.002, 0.0)


def build(p, rng):
    asm = Assembly()
    W, V, H = p.ancho, p.vuelo, p.altura
    hw = 0.5 * W
    frame, sheets = [], [[], []]
    moving = None
    canvas = p.tipo in ("retractil", "capota", "lona")
    if p.tipo == "retractil":
        reach = 0.09 + p.extension * (V - 0.09)
        z_front = H - SLOPE * reach
        frame.append(prim.box(W + 0.06, 0.05, 0.09, center=(0.0, -0.025, H + 0.01)))  # wall bracket
        roll = prim.cylinder(0.045 + 0.025 * (1.0 - p.extension), W, segments=14, z0=-hw)
        frame.append(roll.rotated(0.0, 90.0, 0.0).translated(0.0, -0.095, H))
        bar = [prim.box(W, 0.045, 0.045, center=(0.0, -reach - 0.05, z_front - 0.03))]
        for s in (-1.0, 1.0):
            x = s * (hw - 0.12)
            # Two-segment folding arm: the elbow moves inwards as the awning closes
            fold = 1.0 - p.extension
            elbow = (x - s * (0.08 + 0.45 * fold * min(V, hw)), -0.07 - 0.5 * reach, H - 0.30 - 0.5 * SLOPE * reach)
            shoulder = (x, -0.04, H - 0.28)
            hand = (x, -reach - 0.04, z_front - 0.05)
            frame.append(prim.rod([shoulder, elbow], 0.017, sides=6))
            bar.append(prim.rod([elbow, hand], 0.015, sides=6))
            frame.append(prim.box(0.07, 0.05, 0.14, center=(x, -0.025, H - 0.28)))
        for k, x0, x1 in stripes(p):
            sheets[k].append(along_x(band([(-0.095, H + 0.045), (-reach - 0.06, z_front)]), x0, x1))
            if p.faldon:
                sheets[k].append(scallop(x0, x1, -reach - 0.075, z_front))
        moving = merge(*bar)
    elif p.tipo in ("capota", "lona"):
        z_front = H - (0.55 * V if p.tipo == "capota" else 0.40 * V)
        if p.tipo == "capota":
            curve = [
                (-V * math.sin(0.5 * math.pi * i / 8), z_front + (H - z_front) * math.cos(0.5 * math.pi * i / 8))
                for i in range(9)
            ]
        else:
            curve = [(0.0, H), (-V, z_front)]
        n_ribs = max(2, int(W / 1.2) + 1)
        for i in range(n_ribs):
            x = -hw + 0.015 + i * (W - 0.03) / (n_ribs - 1)
            frame.append(prim.rod([(x, y, z - 0.02) for y, z in curve], 0.012, sides=5))
            frame.append(prim.rod([(x, 0.0, z_front - 0.02), (x, -V, z_front - 0.02)], 0.010, sides=5))
        for y, z in (curve[0], curve[-1]):
            frame.append(prim.rod([(-hw, y - 0.005, z - 0.02), (hw, y - 0.005, z - 0.02)], 0.012, sides=5))
        for k, x0, x1 in stripes(p):
            sheets[k].append(along_x(band(curve), x0, x1))
            if p.faldon:
                sheets[k].append(scallop(x0, x1, -V - 0.012, z_front))
        # Side cheeks
        cheek = curve + [(0.0, z_front)]
        for s in (-1.0, 1.0):
            k = 0
            sheets[k].append(along_x(shapes.ccw(cheek), s * hw - 0.003, s * hw + 0.003))
    elif p.tipo == "lamina":
        z_front = H - 0.15 * V
        n_ribs = max(2, int(W / 1.5) + 1)
        for i in range(n_ribs):
            x = -hw + 0.03 + i * (W - 0.06) / (n_ribs - 1)
            frame.append(prim.rod([(x, 0.0, H - 0.04), (x, -V, z_front - 0.04)], 0.022, sides=4))
            if p.postes:
                frame.append(prim.box(0.05, 0.05, z_front - 0.05, center=(x, -V + 0.04, 0.5 * (z_front - 0.05))))
                frame.append(prim.box(0.14, 0.14, 0.006, center=(x, -V + 0.04, 0.003)))
            else:
                frame.append(prim.rod([(x, 0.0, H - 0.55), (x, -0.7 * V, H - 0.15 * 0.7 * V - 0.06)], 0.016, sides=4))
        for y, z in ((-0.03, H - 0.025), (-V + 0.04, z_front - 0.02)):
            frame.append(prim.box(W, 0.045, 0.035, center=(0.0, y, z - 0.015)))
        # Corrugated sheet: wave across X, running down the slope
        n = max(8, int(W / 0.0762) * 4)
        n = min(n, 400)
        wave = [
            (-hw - 0.05 + (W + 0.10) * i / n, 0.009 * math.sin(2.0 * math.pi * (W + 0.10) * i / n / 0.0762))
            for i in range(n + 1)
        ]
        top = [[(x, 0.02, H + dz) for x, dz in wave], [(x, -V - 0.08, z_front - 0.012 + dz) for x, dz in wave]]
        for i in range(n):
            quad = [top[0][i], top[0][i + 1], top[1][i + 1], top[1][i]]
            below = [(x, y, z - 0.003) for x, y, z in quad]
            sheets[i * 2 // (n + 1)].append(prim.loft([quad, below]))
    else:
        z_front = H
        frame.append(prim.box(W, 0.04, 0.12, center=(0.0, -0.02, H)))
        sheets[0].append(prim.box(W, V, 0.10, center=(0.0, -0.5 * V, H + 0.05)))
        sheets[1].append(prim.box(W + 0.04, 0.04, 0.14, center=(0.0, -V - 0.02, H + 0.05)))

    asm.part(
        "estructura", merge(*frame), "acero_pintado_negro" if canvas or p.tipo == "lamina" else "concreto_aparente"
    )
    if canvas:
        mats = ["lona_" + p.color, "lona_blanca" if p.franjas else "lona_" + p.color]
    elif p.tipo == "lamina":
        mats = ["lamina_galvanizada", "lamina_galvanizada"]
    else:
        mats = ["concreto_aparente", "aplanado_pintado"]
    for k in range(2):
        asm.part("cubierta", merge(*sheets[k]), mats[k], instance=k, parent="estructura")
    if moving is None:
        moving = prim.box(0.04, 0.02, 0.04, center=(0.0, -0.01, H - 0.02))
        asm.part("barra", moving, "acero_pintado_negro", parent="estructura")
    else:
        asm.part(
            "barra", moving, "acero_pintado_gris", parent="estructura", joint=slider((0.0, 1.0, 0.0), 0.0, V - 0.09)
        )
    asm.socket("SOCKET_frente", (0.0, -V, z_front))
    return asm
