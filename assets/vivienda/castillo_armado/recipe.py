# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Castillo / cadena armado: reinforced-concrete tie column or bond beam of Mexican confined masonry.

Corrugated bars with transverse ribs, hooked tie stirrups (or welded prefabricated cage), optional
concrete, plank formwork and the classic starter bars (varillas de espera) left "for the next floor",
straight, bent over or capped with upturned plastic bottles.
"""

import math

from mxp.recipe import Assembly, Choice, Float, Int, Params, merge, prim, shapes

PARAMS = Params(
    elemento=Choice(
        "castillo",
        ["castillo", "cadena"],
        label=("Elemento", "Element"),
        option_labels={
            "castillo": ("Castillo (vertical)", "Tie column (vertical)"),
            "cadena": ("Cadena / dala (horizontal)", "Bond beam (horizontal)"),
        },
    ),
    seccion=Choice(
        "15x15",
        ["12x12", "15x15", "15x20", "20x20", "12x20"],
        label=("Sección (cm)", "Section (cm)"),
        option_labels={
            "12x12": ("12 × 12", "12 × 12"),
            "15x15": ("15 × 15", "15 × 15"),
            "15x20": ("15 × 20", "15 × 20"),
            "20x20": ("20 × 20", "20 × 20"),
            "12x20": ("12 × 20", "12 × 20"),
        },
    ),
    longitud=Float(2.40, min=0.40, max=6.00, unit="m", label=("Longitud colada", "Cast length")),
    armado=Choice(
        "habilitado",
        ["habilitado", "electrosoldado"],
        label=("Tipo de armado", "Cage type"),
        option_labels={
            "habilitado": ("Habilitado en obra (varilla + estribos)", "Site-tied (rebar + hooked ties)"),
            "electrosoldado": ("Armadura electrosoldada prefabricada", "Prefabricated welded cage"),
        },
    ),
    varilla=Choice(
        "3",
        ["3", "4", "5"],
        label=("Varilla", "Bar size"),
        option_labels={
            "3": ('#3 (3/8")', "#3 (3/8 in)"),
            "4": ('#4 (1/2")', "#4 (1/2 in)"),
            "5": ('#5 (5/8")', "#5 (5/8 in)"),
        },
    ),
    n_varillas=Int(4, min=4, max=8, label=("Número de varillas", "Number of bars")),
    sep_estribos=Float(0.20, min=0.08, max=0.30, unit="m", label=("Separación de estribos", "Tie spacing")),
    espera=Float(0.70, min=0.0, max=1.50, unit="m", label=("Varillas de espera", "Starter bar length")),
    remate=Choice(
        "recto",
        ["recto", "doblado", "abierto"],
        label=("Remate de las esperas", "Starter bar ends"),
        option_labels={
            "recto": ("Rectas", "Straight"),
            "doblado": ("Dobladas (gancho)", "Bent over (hooked)"),
            "abierto": ("Abiertas / torcidas", "Splayed / bent by weather"),
        },
    ),
    corrugado=Choice(
        "visual",
        ["ninguno", "visual", "real"],
        label=("Detalle del corrugado", "Rib detail"),
        option_labels={
            "ninguno": ("Liso (LOD bajo)", "Plain (low LOD)"),
            "visual": ("Corrugado visual", "Visual ribs"),
            "real": ("Corrugado a escala (0.7 d)", "True-scale ribs (0.7 d)"),
        },
    ),
    concreto=Int(1, min=0, max=1, label=("Colado (0 = solo armado)", "Concrete cast (0 = cage only)")),
    cimbra=Int(0, min=0, max=1, label=("Cimbra de madera", "Timber formwork")),
    botellas=Int(0, min=0, max=1, label=("Botellas en las puntas", "Bottles on bar tips")),
)

BAR_D = {"3": 0.0095, "4": 0.0127, "5": 0.0159}
TIE_D = 0.00635  # 1/4" plain wire rod (alambrón)
WELDED_TIE_D = 0.0045  # prefabricated cage ties
COVER = 0.02
BOTTLE_OVER = 0.19  # length of bar that ends up inside the bottle


def section_size(code):
    a, b = code.split("x")
    return float(a) / 100.0, float(b) / 100.0


def align_z(mesh, d):
    """Rotate a mesh built along +Z so that +Z points along unit vector d."""
    tilt = math.degrees(math.acos(max(-1.0, min(1.0, d[2]))))
    azim = math.degrees(math.atan2(d[1], d[0]))
    return mesh.rotated(0.0, tilt, 0.0).rotated(0.0, 0.0, azim)


def unit(a, b):
    v = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    n = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    return (v[0] / n, v[1] / n, v[2] / n), n


def rebar(path, d, rib_step, ribbed_from=0.0, sides=8):
    """Corrugated bar along a polyline: core rod, two longitudinal ribs, inclined transverse ribs."""
    out = [prim.rod(path, 0.47 * d, sides=sides, bend_radius=3.0 * d, bend_segments=4)]
    if rib_step <= 0.0:
        return out
    rib = prim.cylinder(0.63 * d, 0.16 * d, segments=5, z0=-0.08 * d).rotated(12.0, 0.0, 0.0)
    fin = prim.box(0.14 * d, 1.1 * d, 1.0, center=(0.0, 0.0, 0.5))
    s_acc = 0.0
    for i in range(len(path) - 1):
        a, b = path[i], path[i + 1]
        u, n = unit(a, b)
        # Longitudinal ribs (one box spanning the segment, both sides)
        f = fin.scaled(1.0, 1.0, max(n - 4.0 * d, 0.001)).translated(0.0, 0.0, 2.0 * d)
        out.append(align_z(f, u).translated(a[0], a[1], a[2]))
        k = 0
        s = 2.0 * d
        while s < n - 2.0 * d:
            if s_acc + s >= ribbed_from:
                r = align_z(rib.rotated(0.0, 0.0, 180.0 * (k % 2)), u)
                out.append(r.translated(a[0] + u[0] * s, a[1] + u[1] * s, a[2] + u[2] * s))
                k += 1
            s += rib_step
        s_acc += n
    return out


def bar_positions(sx, sy, n, inset):
    hx, hy = 0.5 * sx - inset, 0.5 * sy - inset
    pts = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
    extra = n - 4
    # Long sides first (beams/columns get the middle bars on their deeper faces)
    long_y = sy >= sx
    mids = [(-hx, 0.0), (hx, 0.0), (0.0, -hy), (0.0, hy)] if long_y else [(0.0, -hy), (0.0, hy), (-hx, 0.0), (hx, 0.0)]
    pts += mids[:extra]
    return pts


def stirrup(sx, sy, inset, d, hooked):
    """One tie at z = 0: closed rectangle with two 135° hooks (site-tied) or a welded closed loop."""
    hx, hy = 0.5 * sx - inset, 0.5 * sy - inset
    if not hooked:
        return [
            prim.rod([(-hx, -hy, 0.0), (hx, -hy, 0.0), (hx, hy, 0.0), (-hx, hy, 0.0)], 0.5 * d, sides=6, closed=True)
        ]
    hook = 6.0 * d + 0.03
    k = hook / math.sqrt(2.0)
    path = [
        (-hx + k, hy - k, 0.006),
        (-hx, hy, 0.004),
        (-hx, -hy, 0.002),
        (hx, -hy, 0.0),
        (hx, hy, -0.002),
        (-hx, hy, -0.004),
        (-hx + k, hy - k, -0.006),
    ]
    return [prim.rod(path, 0.5 * d, sides=6, bend_radius=2.0 * d, bend_segments=3)]


def bottle(base, tip):
    """600 mL PET bottle pushed mouth-down over a bar tip: the bar goes in through the mouth.

    ``base`` → ``tip`` is the last straight run of the bar; the tip ends up near the bottom of the bottle.
    """
    # Along +Z from the open mouth (z = 0) to the bottom of the bottle; recessed mouth shows the opening
    prof = [
        (0.0, 0.022),
        (0.0105, 0.020),
        (0.0105, 0.0),
        (0.0140, 0.0),
        (0.0140, 0.014),
        (0.0165, 0.016),
        (0.0125, 0.020),
        (0.0130, 0.032),
        (0.0310, 0.075),
        (0.0330, 0.090),
        (0.0305, 0.120),
        (0.0330, 0.140),
        (0.0330, 0.200),
        (0.0300, 0.218),
        (0.0220, 0.226),
        (0.0, 0.218),
    ]
    u, _ = unit(base, tip)
    mouth = (tip[0] - u[0] * BOTTLE_OVER, tip[1] - u[1] * BOTTLE_OVER, tip[2] - u[2] * BOTTLE_OVER)
    return align_z(prim.lathe(prof, segments=12), u).translated(mouth[0], mouth[1], mouth[2])


def build(p, rng):
    asm = Assembly()
    sx, sy = section_size(p.seccion)
    L = p.longitud
    db = BAR_D[p.varilla]
    hooked = p.armado == "habilitado"
    dt = TIE_D if hooked else WELDED_TIE_D
    if not hooked:
        db = min(db, 0.0079)  # prefabricated cages use lighter high-strength bars
    inset_tie = COVER + 0.5 * dt
    inset_bar = COVER + dt + 0.5 * db
    rib_step = {"ninguno": 0.0, "visual": 2.0 * db, "real": 0.7 * db}[p.corrugado]

    # Bars: from 3 cm above the base to the top of the cast plus the starter length
    steel = []
    ties = []
    bars_top = []
    # A bottle needs a straight starter bar long enough to go inside it
    espera = max(p.espera, BOTTLE_OVER + 0.11) if p.botellas else p.espera
    remate = "recto" if p.botellas and p.remate == "doblado" else p.remate
    z_top = L + espera
    for i, (bx, by) in enumerate(bar_positions(sx, sy, p.n_varillas, inset_bar)):
        r = rng.child(f"bar{i}")
        path = [(bx, by, 0.03), (bx, by, L)]
        if espera > 0.02:
            if remate == "abierto":
                lean = r.uniform(0.04, 0.16) * espera
                ang = math.atan2(by, bx) + r.uniform(-0.6, 0.6)
                mid = (bx + 0.35 * lean * math.cos(ang), by + 0.35 * lean * math.sin(ang), L + 0.5 * espera)
                end = (bx + lean * math.cos(ang), by + lean * math.sin(ang), z_top - 0.06 * lean)
                path += [mid, end]
            elif remate == "doblado" and espera > 0.15:
                ang = math.atan2(-by, -bx) if i % 2 == 0 else math.atan2(by, bx) + math.pi * 0.5
                hk = min(0.18, 0.5 * espera)
                path += [(bx, by, z_top - hk), (bx + hk * math.cos(ang), by + hk * math.sin(ang), z_top - hk + 0.02)]
            else:
                tilt = r.uniform(0.0, 0.025) * espera
                ang = r.uniform(0.0, 2.0 * math.pi)
                path.append((bx + tilt * math.cos(ang), by + tilt * math.sin(ang), z_top))
        bars_top.append((path[-2], path[-1]))
        ribbed_from = L - 0.03 if p.concreto else 0.0
        steel += rebar(path, db, rib_step, ribbed_from=ribbed_from)

    # Ties along the cast length (also above the cast when the cage is still bare)
    n_ties = int((L - 0.10) / p.sep_estribos) + 1
    tie = merge(*stirrup(sx, sy, inset_tie, dt, hooked))
    for k in range(n_ties):
        z = 0.05 + k * p.sep_estribos
        ties.append(tie.rotated(0.0, 0.0, 180.0 * (k % 2) if hooked else 0.0).translated(0.0, 0.0, z))

    cast = []
    if p.concreto:
        # Concrete with slight cold-joint lip at the top and a mortar bead at the base
        outline = shapes.rounded_rect(sx, sy, 0.006, segments=1)
        cast.append(prim.extrude(outline, L - 0.012, z0=0.0))
        cast.append(prim.extrude(shapes.rounded_rect(sx + 0.008, sy + 0.008, 0.01, segments=1), 0.012, z0=L - 0.012))
        cast.append(prim.extrude(shapes.rounded_rect(sx + 0.02, sy + 0.02, 0.012, segments=1), 0.018, z0=0.0))

    form = []
    if p.cimbra:
        t = 0.019
        wide = sx + 2.0 * t
        # Two face boards + two side boards (duela 3/4"), clamped by yokes of 2×2" battens
        form.append(prim.box(wide, t, L, center=(0.0, -0.5 * sy - 0.5 * t, 0.5 * L)))
        form.append(prim.box(wide, t, L, center=(0.0, 0.5 * sy + 0.5 * t, 0.5 * L)))
        form.append(prim.box(t, sy, L, center=(-0.5 * sx - 0.5 * t, 0.0, 0.5 * L)))
        form.append(prim.box(t, sy, L, center=(0.5 * sx + 0.5 * t, 0.0, 0.5 * L)))
        n_y = max(2, int(L / 0.60) + 1)
        b = 0.045
        for k in range(n_y):
            z = 0.12 + k * (L - 0.24) / (n_y - 1)
            ox = 0.5 * sx + t + 0.5 * b
            oy = 0.5 * sy + t + 0.5 * b
            form.append(prim.box(wide + 2 * b + 0.10, b, b, center=(0.0, -oy, z)))
            form.append(prim.box(wide + 2 * b + 0.10, b, b, center=(0.0, oy, z)))
            form.append(prim.box(b, sy + 2 * t, b, center=(-ox, 0.0, z + b)))
            form.append(prim.box(b, sy + 2 * t, b, center=(ox, 0.0, z + b)))

    caps = []
    if p.botellas:
        caps = [bottle(base, tip) for base, tip in bars_top]

    horizontal = p.elemento == "cadena"

    def orient(m):
        # Cadena: length along +X, sitting on z = 0 (its local Z becomes asset X)
        if horizontal:
            return m.rotated(0.0, 90.0, 0.0).translated(0.0, 0.0, 0.5 * sx + 0.01)
        return m

    asm.part("armado", orient(merge(*steel)), "acero_corrugado")
    asm.part("estribos", orient(merge(*ties)), "alambre_recocido", parent="armado")
    if p.concreto:
        asm.part("concreto", orient(merge(*cast)), "concreto_aparente", parent="armado")
    if p.cimbra:
        asm.part("cimbra", orient(merge(*form)), "madera_cimbra", parent="armado")
    if p.botellas:
        asm.part("botellas", orient(merge(*caps)), "pet_verde", parent="armado")

    end = (L, 0.0, 0.5 * sx + 0.01) if horizontal else (0.0, 0.0, L)
    asm.socket("SOCKET_remate", end)
    return asm
