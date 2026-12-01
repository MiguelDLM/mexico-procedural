# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Semáforo vehicular: three-lens traffic signal heads (8-inch lenses) with hoods, on a simple pole or a mast
arm, optionally with a pedestrian head. The lit lens glows (emission). Faces −Y; the pole stands at the origin;
a mast arm extends towards +X.
"""

from mxp.recipe import Assembly, Bool, Choice, Float, Int, Params, merge, prim

PARAMS = Params(
    montaje=Choice(
        "brazo",
        ["poste", "brazo"],
        label=("Montaje", "Mounting"),
        option_labels={"poste": ("Poste simple", "Simple pole"), "brazo": ("Brazo volado", "Mast arm")},
    ),
    cabezas=Int(2, min=1, max=4, label=("Cabezas vehiculares", "Vehicle heads")),
    brazo=Float(4.5, min=2.0, max=8.0, unit="m", label=("Longitud del brazo", "Arm length")),
    estado=Choice(
        "rojo",
        ["rojo", "ambar", "verde", "apagado"],
        label=("Fase", "Phase"),
        option_labels={
            "rojo": ("Rojo", "Red"),
            "ambar": ("Ámbar", "Amber"),
            "verde": ("Verde", "Green"),
            "apagado": ("Apagado", "Off"),
        },
    ),
    peatonal=Bool(True, label=("Cabeza peatonal", "Pedestrian head")),
    color=Choice(
        "amarillo",
        ["amarillo", "negro", "gris"],
        label=("Color de gabinete", "Housing colour"),
        option_labels={"amarillo": ("Amarillo", "Yellow"), "negro": ("Negro", "Black"), "gris": ("Gris", "Grey")},
    ),
)

HEAD_W, HEAD_D, HEAD_H = 0.36, 0.30, 0.80
LENS = 0.10
PITCH = 0.25


def head(cx, cy, cz):
    """Housing, back plate and the three hoods of one head, centred at (cx, cy, cz)."""
    box = prim.box(HEAD_W, HEAD_D, HEAD_H, center=(cx, cy, cz))
    plate = prim.box(HEAD_W + 0.06, 0.012, HEAD_H + 0.06, center=(cx, cy + 0.5 * HEAD_D + 0.006, cz))
    hoods = [
        prim.tube(LENS + 0.018, LENS + 0.005, 0.20, segments=16)
        .rotated(90.0, 0.0, 0.0)
        .translated(cx, cy - 0.5 * HEAD_D + 0.04, cz + dz)
        for dz in (PITCH, 0.0, -PITCH)
    ]
    return box, plate, merge(*hoods)


def lens(cx, cy, cz, dz):
    return (
        prim.cylinder(LENS, 0.02, segments=16)
        .rotated(90.0, 0.0, 0.0)
        .translated(cx, cy - 0.5 * HEAD_D + 0.025, cz + dz)
    )


def build(p, rng):
    asm = Assembly()
    arm = p.montaje == "brazo"
    pole_h = 6.0 if arm else 3.8
    pole = [
        prim.cylinder(0.11, 0.25, segments=14),
        prim.cylinder(0.075, pole_h, segments=14, z0=0.25),
        prim.cylinder(0.15, 0.04, segments=14, z0=0.0),
    ]
    pole.append(prim.box(0.40, 0.40, 0.02, center=(0.0, 0.0, 0.01)))
    z_head = pole_h - 0.35
    heads = []  # (cx, cy, cz)
    if arm:
        pole.append(
            prim.rod(
                [(0.0, 0.0, pole_h - 0.35), (0.35, 0.0, pole_h - 0.25), (p.brazo, 0.0, pole_h - 0.15)],
                0.06,
                sides=12,
                bend_radius=0.3,
            )
        )
        n = p.cabezas
        for k in range(n):
            x = p.brazo * (0.35 + 0.65 * (k + 0.5) / n) if n > 1 else p.brazo * 0.85
            heads.append((x, 0.0, pole_h - 0.15 - 0.5 * HEAD_H - 0.12))
            pole.append(prim.box(0.06, 0.20, 0.12, center=(x, 0.0, pole_h - 0.15 - 0.06)))
    else:
        for k in range(p.cabezas):
            heads.append((0.0, -0.20, z_head - k * (HEAD_H + 0.1)))
        pole.append(prim.box(0.06, 0.20, 0.10, center=(0.0, -0.10, z_head + 0.5 * HEAD_H)))
    asm.part("poste", merge(*pole), "acero_pintado_gris")
    boxes, plates, hoods = [], [], []
    lens_parts = {0: [], 1: [], 2: []}
    for c in heads:
        b, pl, h = head(*c)
        boxes.append(b)
        plates.append(pl)
        hoods.append(h)
        for i, dz in enumerate((PITCH, 0.0, -PITCH)):
            lens_parts[i].append(lens(c[0], c[1], c[2], dz))
    asm.part("cabeza", merge(*boxes), "acero_pintado_" + p.color, parent="poste")
    asm.part("viseras", merge(*plates, *hoods), "acero_pintado_negro", parent="cabeza")
    names = ("roja", "ambar", "verde")
    on = {"rojo": 0, "ambar": 1, "verde": 2}.get(p.estado, -1)
    for i, name in enumerate(names):
        asm.part(
            "lente_" + name, merge(*lens_parts[i]), ("luz_" + name) if on == i else "lente_oscura", parent="cabeza"
        )
    if p.peatonal:
        z = 2.6
        ped = prim.box(0.32, 0.18, 0.40, center=(0.0, -0.17, z))
        asm.part("peatonal", ped, "acero_pintado_negro", parent="poste")
        hand = prim.box(0.20, 0.012, 0.15, center=(0.0, -0.266, z + 0.10))
        man = prim.box(0.20, 0.012, 0.15, center=(0.0, -0.266, z - 0.10))
        asm.part(
            "peatonal_alto", hand, "luz_roja" if p.estado in ("rojo", "ambar") else "lente_oscura", parent="peatonal"
        )
        asm.part("peatonal_siga", man, "luz_verde" if p.estado == "verde" else "lente_oscura", parent="peatonal")
    asm.socket("SOCKET_base", (0.0, 0.0, 0.0))
    return asm
