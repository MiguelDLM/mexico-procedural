# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Portal de arcos: the arcade (portales) that surrounds plazas and fronts colonial town buildings: round or
segmental arches on columns or square piers, spandrel wall with archivolt mouldings, a cornice and a paved walk.
The columns and the cornice come from ``columna`` and ``entablamento`` through ``[[uses]]``. Front on the plane
y = 0 facing −Y, centred on x = 0; the walk is on z = 0.
"""

import math

from mxp.recipe import Assembly, Choice, Float, Int, Params, merge, prim, shapes

PARAMS = Params(
    arcos=Int(5, min=2, max=12, label=("Arcos", "Arches")),
    luz=Float(3.0, min=2.0, max=5.0, unit="m", label=("Luz entre ejes", "Bay width")),
    alto=Float(
        4.2, min=3.0, max=7.0, unit="m", label=("Altura hasta el arranque del entablamento", "Height to the cornice")
    ),
    arco=Choice(
        "medio_punto",
        ["medio_punto", "rebajado"],
        label=("Tipo de arco", "Arch type"),
        option_labels={"medio_punto": ("Medio punto", "Round"), "rebajado": ("Rebajado", "Segmental")},
    ),
    soporte=Choice(
        "columna",
        ["columna", "pilar"],
        label=("Soporte", "Support"),
        option_labels={"columna": ("Columna toscana", "Tuscan column"), "pilar": ("Pilar cuadrado", "Square pier")},
    ),
    profundidad=Float(2.6, min=1.5, max=5.0, unit="m", label=("Profundidad del portal", "Walk depth")),
    acabado=Choice(
        "aplanado_pintado",
        ["aplanado_pintado", "aplanado_amarillo", "aplanado_rojo", "aplanado_terracota"],
        label=("Color del muro", "Wall colour"),
        option_labels={
            "aplanado_pintado": ("Blanco", "White"),
            "aplanado_amarillo": ("Amarillo", "Yellow"),
            "aplanado_rojo": ("Rojo", "Red"),
            "aplanado_terracota": ("Terracota", "Terracotta"),
        },
    ),
)

T = 0.50  # wall thickness
PIER = 0.70
IMPOSTA = 0.95  # width of the impost block over a column
IMP_H = 0.30
COL_D = 0.44  # column shaft diameter


def arch_z(x, cx, half, zs, rise):
    """Height of the intrados at x for an arch centred at cx with the given half-span and rise."""
    u = (x - cx) / half
    return zs + rise * math.sqrt(max(0.0, 1.0 - u * u))


def arc_points(cx, half, zs, rise, x0, x1, n=10):
    return [(x0 + (x1 - x0) * k / n, arch_z(x0 + (x1 - x0) * k / n, cx, half, zs, rise)) for k in range(n + 1)]


def build(p, rng):
    asm = Assembly()
    n, L = p.arcos, p.luz
    total = n * L
    hw = 0.5 * total
    pilar = p.soporte == "pilar"
    support = PIER if pilar else IMPOSTA
    half = 0.5 * (L - support)  # half clear span
    rise = half if p.arco == "medio_punto" else 0.62 * half
    ztop = p.alto
    zs = max(1.9, ztop - 0.35 - rise)  # springing height (top of the impost)
    bottom = 0.0 if pilar else zs - IMP_H
    pieces = []
    for i in range(n + 1):
        xc = -hw + i * L
        sl, sr = xc - 0.5 * support, xc + 0.5 * support
        pts = []
        if i == 0:
            pts += [(sl, ztop), (sl, bottom)]
        else:
            cxl = xc - 0.5 * L
            pts += [(cxl, ztop)] + arc_points(cxl, half, zs, rise, cxl, cxl + half)
            pts += [(sl, bottom)]
        pts += [(sr, bottom)]
        if i < n:
            cxr = xc + 0.5 * L
            pts += arc_points(cxr, half, zs, rise, cxr - half, cxr) + [(cxr, ztop)]
        else:
            pts += [(sr, ztop)]
        clean = []
        for q in pts:
            if not clean or abs(q[0] - clean[-1][0]) + abs(q[1] - clean[-1][1]) > 1e-6:
                clean.append(q)
        if abs(clean[0][0] - clean[-1][0]) + abs(clean[0][1] - clean[-1][1]) < 1e-6:
            clean.pop()
        pieces.append(prim.extrude(clean, T, z0=0.0).rotated(90.0, 0.0, 0.0))
    # Impost mouldings: a projecting slab under the springing and a small fillet, so the arch does not die on a point
    for i in range(n + 1):
        xc = -hw + i * L
        w = support + 0.14
        pieces.append(prim.box(w, T + 0.08, 0.06, center=(xc, -0.5 * T, zs - 0.03)))
        pieces.append(prim.box(w - 0.06, T + 0.04, 0.05, center=(xc, -0.5 * T, zs - 0.085)))
        if not pilar:
            pieces.append(prim.box(w + 0.06, T + 0.10, 0.04, center=(xc, -0.5 * T, zs - IMP_H + 0.02)))
    asm.part("muro", merge(*pieces), p.acabado)
    # Archivolt: a flat band swept along the arch, springing from the impost top and ending inside the impost
    band = shapes.offset(shapes.rect(0.05, 0.12), 0.025, 0.06)
    arcs = []
    for i in range(n):
        cx = -hw + (i + 0.5) * L
        path = [(x, -T, z) for x, z in arc_points(cx, half + 0.0, zs, rise, cx - half, cx + half, 24)]
        path = [(path[0][0], -T, zs - 0.06)] + path + [(path[-1][0], -T, zs - 0.06)]
        arcs.append(prim.sweep(path, band, up=(0.0, -1.0, 0.0)))
    asm.part("archivoltas", merge(*arcs), p.acabado, parent="muro")
    asm.part(
        "piso",
        prim.box(total + 0.4, p.profundidad + T, 0.04, center=(0.0, 0.5 * (p.profundidad - T), 0.02)),
        "piedra_caliza",
        parent="muro",
    )
    if not pilar:
        for i in range(n + 1):
            asm.use(
                "columna",
                name="columna",
                instance=i,
                at=(-hw + i * L, -0.5 * T, 0.04),
                parent="muro",
                params={
                    "orden": "toscano",
                    "alto": zs - IMP_H - 0.04 + 0.0,
                    "diametro": COL_D,
                    "plinto": True,
                    "segmentos": 24,
                    "acanaladuras": 0,
                },
            )
    asm.use(
        "entablamento",
        name="cornisa",
        at=(0.0, -T, ztop),
        parent="muro",
        params={
            "forma": "recto",
            "largo": total + 0.4,
            "alto": 0.55,
            "dentellones": True,
            "inscripcion": False,
            "piedra": "aplanado_pintado",
        },
    )
    asm.socket("SOCKET_portal", (0.0, -1.0, 0.0))
    return asm
