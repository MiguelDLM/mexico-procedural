# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Rosticero de pollos: gas rotisserie cabinet with turning spits, sliding glass doors and chickens."""

from mxp.recipe import Assembly, Float, Int, Params, hinge, merge, prim, slider

PARAMS = Params(
    ancho=Float(1.45, min=1.00, max=2.00, unit="m", label=("Ancho", "Width")),
    n_varillas=Int(4, min=2, max=6, label=("Varillas", "Spits")),
    pollos=Int(4, min=0, max=7, label=("Pollos por varilla", "Chickens per spit")),
    abierto=Float(0.0, min=0.0, max=1.0, label=("Puerta abierta", "Door open fraction")),
)

DEPTH = 0.54
SPACING = 0.22


def chicken(r):
    """Trussed chicken around the X axis: body, two drumsticks and wings."""
    body = (
        prim.lathe(
            [(0.0, -0.12), (0.045, -0.11), (0.078, -0.06), (0.085, 0.01), (0.068, 0.07), (0.035, 0.105), (0.0, 0.115)],
            segments=10,
        )
        .rotated(0.0, 90.0, 0.0)
        .scaled(1.0, 1.0, 0.9)
    )
    parts = [body]
    for s in (-1.0, 1.0):
        parts.append(prim.rod([(0.06, s * 0.045, -0.02), (0.125, s * 0.028, -0.045)], 0.022, sides=6))
        parts.append(prim.rod([(0.12, s * 0.028, -0.043), (0.15, s * 0.015, -0.05)], 0.008, sides=5))
        parts.append(prim.rod([(-0.05, s * 0.075, 0.0), (0.02, s * 0.085, -0.025)], 0.018, sides=6))
    return merge(*parts).rotated(r.uniform(-180.0, 180.0), 0.0, 0.0)


def build(p, rng):
    asm = Assembly()
    W = p.ancho
    hw, hd = 0.5 * W, 0.5 * DEPTH
    z0 = 0.62
    h = p.n_varillas * SPACING + 0.22
    z1 = z0 + h
    shell = [
        prim.box(W, DEPTH, 0.07, center=(0.0, 0.0, z0 + 0.035)),
        prim.box(W, DEPTH, 0.09, center=(0.0, 0.0, z1 - 0.045)),
        prim.box(W, 0.03, h, center=(0.0, hd - 0.015, z0 + 0.5 * h)),
    ]
    for s in (-1.0, 1.0):
        shell.append(prim.box(0.07, DEPTH, h, center=(s * (hw - 0.035), 0.0, z0 + 0.5 * h)))
        for y in (-hd + 0.04, hd - 0.04):
            shell.append(prim.box(0.04, 0.04, z0, center=(s * (hw - 0.04), y, 0.5 * z0)))
    shell.append(prim.box(W - 0.08, DEPTH - 0.08, 0.015, center=(0.0, 0.0, 0.22)))  # lower shelf
    shell.append(prim.box(W - 0.14, 0.20, 0.03, center=(0.0, -0.08, z0 + 0.085)))  # drip tray
    asm.part("mueble", merge(*shell), "acero_inoxidable")
    burners = [prim.box(W - 0.20, 0.015, h - 0.22, center=(0.0, hd - 0.04, z0 + 0.5 * h))]
    for s in (-1.0, 1.0):
        burners.append(
            prim.cylinder(0.018, 0.02, segments=8).rotated(90.0, 0.0, 0.0).translated(s * 0.25, -hd - 0.005, z0 + 0.035)
        )
    asm.part("quemador", merge(*burners), "acero_oxidado", parent="mueble")
    r = rng.child("pollos")
    for i in range(p.n_varillas):
        z = z0 + 0.19 + i * SPACING
        spit = [
            prim.rod([(-hw + 0.02, 0.0, 0.0), (hw + 0.07, 0.0, 0.0)], 0.007, sides=6),
            prim.cylinder(0.022, 0.03, segments=8).rotated(0.0, 90.0, 0.0).translated(hw + 0.005, 0.0, 0.0),
        ]
        meat = []
        usable = W - 0.20
        for k in range(p.pollos):
            x = -0.5 * usable + (k + 0.5) * usable / p.pollos
            sx = min(1.0, usable / p.pollos / 0.27)
            meat.append(chicken(r).scaled(sx, 1.0, 1.0).translated(x, 0.0, 0.0))
        asm.part(
            "varilla",
            merge(*spit),
            "acero_cromado",
            at=(0.0, -0.02, z),
            instance=i,
            parent="mueble",
            joint=hinge((1.0, 0.0, 0.0), -180.0, 180.0),
        )
        if meat:
            asm.part(
                "pollo", merge(*meat), "pollo_asado", at=(0.0, -0.02, z), instance=i, parent=f"varilla_{i + 1:02d}"
            )
        else:
            asm.part(
                "pollo",
                prim.box(0.01, 0.01, 0.01),
                "acero_cromado",
                at=(0.0, -0.02, z),
                instance=i,
                parent=f"varilla_{i + 1:02d}",
            )
    dw = 0.5 * (W - 0.14)
    dh = h - 0.18
    for i, s in enumerate((-1.0, 1.0)):
        cx = s * 0.5 * dw
        y = -hd - 0.012 - 0.014 * i
        frame = [prim.box(dw, 0.012, 0.025, center=(0.0, 0.0, z)) for z in (0.0125, dh - 0.0125)]
        frame += [
            prim.box(0.025, 0.012, dh, center=(x, 0.0, 0.5 * dh)) for x in (-0.5 * dw + 0.0125, 0.5 * dw - 0.0125)
        ]
        frame.append(prim.box(0.018, 0.03, 0.22, center=(-s * (0.5 * dw - 0.05), -0.02, 0.5 * dh)))
        shift = p.abierto * (dw - 0.06) if i == 0 else 0.0
        at = (cx + shift, y, z0 + 0.08)
        asm.part(
            "puerta",
            merge(*frame),
            "acero_inoxidable",
            at=at,
            instance=i,
            parent="mueble",
            joint=slider((-s, 0.0, 0.0), 0.0, dw - 0.06),
        )
        asm.part(
            "vidrio",
            prim.box(dw - 0.05, 0.004, dh - 0.05, center=(0.0, 0.0, 0.5 * dh)),
            "vidrio_vitrina",
            at=at,
            instance=i,
            parent=f"puerta_{i + 1:02d}",
        )
    asm.socket("SOCKET_frente", (0.0, -hd - 0.5, 0.0))
    return asm
