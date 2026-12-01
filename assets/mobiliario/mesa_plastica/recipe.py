# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Mesa de plástico: injection-moulded party/street-stall table with a skirted top and four push-in legs.
Each leg is its own detachable part (they pop out of their sockets in a collision)."""

import math
from mxp.recipe import Params, Float, Choice, Assembly, prim, shapes, merge

COLORS = ["blanco", "rojo", "azul", "verde", "amarillo", "naranja", "negro"]
COLOR_LABELS = {"blanco": ("Blanco", "White"), "rojo": ("Rojo", "Red"), "azul": ("Azul", "Blue"),
                "verde": ("Verde", "Green"), "amarillo": ("Amarillo", "Yellow"),
                "naranja": ("Naranja", "Orange"), "negro": ("Negro", "Black")}

PARAMS = Params(
    forma=Choice("cuadrada", ["cuadrada", "redonda"], label=("Forma", "Shape"),
                 option_labels={"cuadrada": ("Cuadrada", "Square"), "redonda": ("Redonda", "Round")}),
    ancho=Float(0.75, min=0.65, max=0.95, unit="m", label=("Lado o diámetro", "Side or diameter")),
    altura=Float(0.72, min=0.68, max=0.76, unit="m", label=("Altura", "Height")),
    color=Choice("blanco", COLORS, label=("Color", "Colour"), option_labels=COLOR_LABELS),
)

TOP_T = 0.010        # top sheet thickness
SKIRT = 0.040        # downturned edge
SKIRT_T = 0.006
LEG_R = 0.024        # leg radius at the top
SPLAY = 3.0          # degrees, outwards
BOSS_H = 0.06


def outline(forma, w):
    if forma == "redonda":
        return shapes.circle(w / 2, 48)
    return shapes.superellipse(w, w, exponent=7.0, segments=48)


def leg_positions(forma, w):
    if forma == "redonda":
        r = w / 2 - 0.11
        return [(r * math.cos(math.radians(45 + 90 * i)), r * math.sin(math.radians(45 + 90 * i))) for i in range(4)]
    d = w / 2 - 0.075
    return [(d, d), (-d, d), (-d, -d), (d, -d)]


def top_mesh(forma, w, h):
    out = outline(forma, w)
    slab = prim.extrude(out, TOP_T, z0=h - TOP_T)
    skirt_prof = [(-SKIRT, -SKIRT_T), (0.0, -SKIRT_T), (0.0, 0.0), (-SKIRT, 0.0)]
    path = [(x, y, h) for x, y in out]
    skirt = prim.sweep(path, skirt_prof, closed=True)
    bosses = [prim.tube(LEG_R + 0.006, LEG_R, BOSS_H, 16, z0=h - TOP_T - BOSS_H).translated(x, y, 0.0)
              for x, y in leg_positions(forma, w)]
    ribs = []
    pos = leg_positions(forma, w)
    for i in range(4):
        (x0, y0), (x1, y1) = pos[i], pos[(i + 1) % 4]
        ribs.append(prim.sweep([(x0, y0, h - TOP_T), (x1, y1, h - TOP_T)], shapes.rect(0.03, 0.006), up=(0, 0, 1))
                    .translated(0.0, 0.0, -0.015))
    return merge(slab, skirt, bosses, ribs)


def leg_mesh(length):
    prof = shapes.circle(LEG_R, 16)
    leg = prim.sweep([(0.0, 0.0, 0.0), (0.0, 0.0, -length)], prof, taper=(1.0, 0.78))
    foot = prim.cylinder(LEG_R * 0.82, 0.012, 16, z0=-length)
    return merge(leg, foot)


def build(p, rng):
    asm = Assembly()
    w, h = p.ancho, p.altura
    mat = "plastico_" + p.color
    asm.part("cubierta", top_mesh(p.forma, w, h), mat)
    asm.socket("SOCKET_cubierta", (0.0, 0.0, h))

    top_of_leg = h - TOP_T
    length = top_of_leg / (math.cos(math.radians(SPLAY)) ** 2)
    leg = leg_mesh(length)
    for i, (x, y) in enumerate(leg_positions(p.forma, w)):
        sx = 1.0 if x > 0 else -1.0
        sy = 1.0 if y > 0 else -1.0
        asm.part("pata", leg, mat, at=(x, y, top_of_leg), rot=(sy * SPLAY, -sx * SPLAY, 0.0), instance=i,
                 parent="cubierta")
    return asm
