# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Banco metálico: round stool of taco stands and fondas — splayed tube legs, a foot ring and a vinyl
cushion. The cushion is a separate part because it has a different render and physics material."""

import math
from mxp.recipe import Params, Float, Int, Bool, Choice, Assembly, prim, shapes, merge

PARAMS = Params(
    altura=Float(0.62, min=0.42, max=0.78, unit="m", label=("Altura del asiento", "Seat height")),
    diametro=Float(0.33, min=0.28, max=0.40, unit="m", label=("Diámetro del asiento", "Seat diameter")),
    n_patas=Int(4, min=3, max=4, label=("Patas", "Legs")),
    aro=Bool(True, label=("Aro reposapiés", "Foot ring")),
    estructura=Choice("cromado", ["cromado", "rojo", "negro", "gris"], label=("Estructura", "Frame"),
                      option_labels={"cromado": ("Cromada", "Chrome"), "rojo": ("Roja", "Red"),
                                     "negro": ("Negra", "Black"), "gris": ("Gris", "Grey")}),
    vinil=Choice("rojo", ["rojo", "negro"], label=("Vinil", "Vinyl"),
                 option_labels={"rojo": ("Rojo", "Red"), "negro": ("Negro", "Black")}),
)

TUBE_R = 0.0115
CUSHION_H = 0.055
PAN_T = 0.004
SEG = 32


def frame_material(choice):
    return "acero_cromado" if choice == "cromado" else "acero_pintado_" + choice


def cushion(r):
    prof = [(0.0, 0.0), (r - 0.01, 0.0)]
    prof += shapes.arc(0.012, -90.0, 0.0, 3, center=(r - 0.012, 0.012))
    prof += shapes.arc(0.02, 0.0, 90.0, 4, center=(r - 0.02, CUSHION_H - 0.02 - 0.004))
    prof += [(r * 0.5, CUSHION_H), (0.0, CUSHION_H + 0.002)]
    return prim.lathe(prof, SEG)


def build(p, rng):
    asm = Assembly()
    h, r = p.altura, p.diametro / 2
    z_pan = h - CUSHION_H - PAN_T
    r_top = r * 0.55
    splay = 0.06 + 0.12 * (h - 0.42) / 0.36          # taller stools splay more
    r_bot = r_top + splay
    n = p.n_patas

    pan = prim.cylinder(r - 0.004, PAN_T, SEG, z0=z_pan)
    top_ring = prim.rod([(r_top * math.cos(a), r_top * math.sin(a), z_pan - TUBE_R)
                         for a in [2 * math.pi * i / 24 for i in range(24)]], TUBE_R * 0.8, sides=8, closed=True)
    legs, cols = [], [pan]
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        c, s = math.cos(a), math.sin(a)
        path = [(r_top * c, r_top * s, z_pan), (r_bot * c, r_bot * s, 0.02)]
        leg = prim.rod(path, TUBE_R, sides=10)
        foot = prim.cylinder(TUBE_R * 1.3, 0.025, 10, z0=0.0).translated(r_bot * c, r_bot * s, 0.0)
        legs += [leg, foot]
        cols.append(prim.rod([(r_top * c, r_top * s, z_pan), (r_bot * c, r_bot * s, 0.0)], TUBE_R, sides=6))
    parts = [pan, top_ring] + legs
    if p.aro:
        z_ring = 0.30 * h
        t = 1.0 - (z_ring - 0.02) / (z_pan - 0.02)
        r_ring = r_top + (r_bot - r_top) * t + TUBE_R
        parts.append(prim.rod([(r_ring * math.cos(a), r_ring * math.sin(a), z_ring)
                               for a in [2 * math.pi * i / 32 for i in range(32)]], TUBE_R * 0.85, sides=8,
                              closed=True))
    asm.part("estructura", merge(parts), frame_material(p.estructura), colliders=cols)
    asm.part("asiento", cushion(r), "vinil_" + p.vinil, at=(0.0, 0.0, z_pan + PAN_T), parent="estructura")
    asm.socket("SOCKET_asiento", (0.0, 0.0, h))
    return asm
