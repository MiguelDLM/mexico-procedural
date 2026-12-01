# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Olla tamalera / vaporera: aluminium steamer pot with a separate lid, two riveted side handles and an
internal steamer rack (rejilla). The lid is its own detachable part so physics engines can knock it off."""

from mxp.recipe import Params, Float, Choice, Assembly, prim, ops, shapes, merge

PARAMS = Params(
    diametro=Float(0.40, min=0.28, max=0.55, unit="m", label=("Diámetro", "Diameter")),
    altura=Float(0.40, min=0.25, max=0.60, unit="m", label=("Altura del cuerpo", "Body height")),
    acabado=Choice("martillado", ["martillado", "liso"], label=("Acabado", "Finish"),
                   option_labels={"martillado": ("Martillado", "Hammered"), "liso": ("Liso", "Plain")}),
    abolladuras=Float(0.0, min=0.0, max=1.0, label=("Abolladuras", "Dents")),
    rejilla_altura=Float(0.06, min=0.03, max=0.12, unit="m",
                         label=("Altura de la rejilla", "Steamer rack height")),
)

SEG = 32            # segments around the pot
WALL = 0.002        # sheet thickness; real pots are ~1 mm, 2 mm keeps the rim readable at game distances
CORNER = 0.015      # bottom edge radius
BEAD = 0.004        # rolled rim


def body_profile(r, h):
    inner_r = r - WALL
    pts = [(0.0, 0.0)]
    pts += shapes.arc(CORNER, -90.0, 0.0, 4, center=(r - CORNER, CORNER))
    pts += [(r, h - 0.006), (r + BEAD, h - 0.003), (r + BEAD, h + 0.001), (r + 0.001, h + BEAD),
            (inner_r, h + 0.001), (inner_r, h - 0.006)]
    pts += shapes.arc(CORNER - WALL, 0.0, -90.0, 4, center=(r - CORNER, CORNER))
    pts += [(0.0, WALL)]
    return pts


def dome(r, radius, height):
    t = r / radius
    return height * (1.0 - t * t)


def lid_mesh(rl, hd):
    rings = 5
    outer = [(rl * k / rings, dome(rl * k / rings, rl, hd) + WALL) for k in range(rings + 1)]
    inner = [(r_in, dome(r_in, rl, hd)) for r_in in [(rl - WALL) * k / rings for k in range(rings, -1, -1)]]
    prof = outer + [(rl, -0.012), (rl - WALL, -0.012)] + inner
    lid = prim.lathe(prof, SEG)
    hx = 0.045
    top = hd + 0.035
    base = dome(hx + 0.005, rl, hd)
    handle = prim.rod([(-hx - 0.005, 0.0, base - 0.002), (-hx, 0.0, top), (hx, 0.0, top),
                       (hx + 0.005, 0.0, base - 0.002)], 0.004, sides=8, bend_radius=0.015, bend_segments=4)
    return merge(lid, handle)


def side_handle():
    path = [(-0.004, -0.045, 0.0), (0.032, -0.04, 0.0), (0.032, 0.04, 0.0), (-0.004, 0.045, 0.0)]
    return prim.rod(path, 0.005, sides=8, bend_radius=0.012, bend_segments=4)


def rack_mesh(r, h):
    disc = prim.cylinder(r, 0.002, SEG, z0=h)
    legs = [prim.rod([(0.0, 0.0, 0.0), (0.0, 0.0, h)], 0.003, sides=6).translated(r * 0.7, 0.0, 0.0)
            .rotated(rz=120.0 * i) for i in range(3)]
    return merge(disc, legs)


def build(p, rng):
    asm = Assembly()
    r = p.diametro / 2
    h = p.altura

    body = prim.lathe(body_profile(r, h), SEG)
    if p.abolladuras > 0:
        body = ops.dent(body, rng.child("abolladuras"), count=round(1 + 5 * p.abolladuras),
                        depth=0.003 + 0.007 * p.abolladuras, radius=0.05)
    material = "aluminio_" + p.acabado
    asm.part("cuerpo", body, material)

    rl = r + BEAD + 0.002
    hd = 0.025 + 0.06 * r
    rim_top = h + BEAD
    asm.socket("SOCKET_tapa", (0.0, 0.0, rim_top - dome(r, rl, hd)))
    asm.part("tapa", lid_mesh(rl, hd), material, at="SOCKET_tapa", parent="cuerpo")

    handle = side_handle()
    for i in range(2):
        side = 1.0 if i == 0 else -1.0
        asm.part("asa", handle, material, at=(side * r, 0.0, h - 0.05), rot=(0.0, 0.0, 0.0 if i == 0 else 180.0),
                 instance=i, parent="cuerpo")

    rack_h = min(p.rejilla_altura, h * 0.4)
    asm.part("rejilla", rack_mesh(r - WALL - 0.004, rack_h - WALL), "aluminio_liso", at=(0.0, 0.0, WALL),
             parent="cuerpo")
    return asm
