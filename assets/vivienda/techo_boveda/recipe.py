# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Techo de vigas y bóveda: Mexican roof/floor slab systems seen from below and above.

- ``boveda_cuna``: western Mexico (Jalisco, Colima, Michoacán) bóveda de cuña — rows of brick laid in a
  shallow segmental arch between steel I-beams (or precast concrete beams) spaced about a metre apart,
  then levelled with fill and a compression topping.
- ``vigueta_bovedilla``: nationwide precast system — open-web joists (concrete heel + welded truss)
  at 70 cm centres, polystyrene or concrete infill blocks and a 5 cm topping with welded mesh.
- ``terrado``: traditional roof of timber beams, planks, earth fill and a brick-tiled top, with the
  beam ends (canes) projecting past the wall.

Beams run along Y (``largo`` = span between bearing walls); bays repeat along X (``ancho``).
The origin is the centre of the soffit (underside of the beams) at z = 0.
"""

import math

from mxp.recipe import Assembly, Choice, Float, Int, Params, merge, prim

PARAMS = Params(
    sistema=Choice(
        "boveda_cuna",
        ["boveda_cuna", "vigueta_bovedilla", "terrado"],
        label=("Sistema", "System"),
        option_labels={
            "boveda_cuna": ("Bóveda de cuña (ladrillo entre vigas)", "Brick segmental vault between beams"),
            "vigueta_bovedilla": ("Vigueta y bovedilla", "Precast joist and infill block"),
            "terrado": ("Terrado de vigas de madera", "Timber-beam earth roof"),
        },
    ),
    ancho=Float(4.0, min=1.5, max=8.0, unit="m", label=("Ancho (dirección de las bóvedas)", "Width (across beams)")),
    largo=Float(3.5, min=1.5, max=6.0, unit="m", label=("Claro de las vigas", "Beam span")),
    sep_vigas=Float(
        1.00,
        min=0.50,
        max=1.40,
        unit="m",
        label=("Separación de vigas (bóveda / terrado)", "Beam spacing (vault / timber)"),
    ),
    viga=Choice(
        "acero_ipr",
        ["acero_ipr", "concreto"],
        label=("Viga de la bóveda", "Vault beam"),
        option_labels={
            "acero_ipr": ("Acero IPR", "Steel wide-flange"),
            "concreto": ("Concreto prefabricado", "Precast concrete"),
        },
    ),
    flecha=Float(0.09, min=0.03, max=0.25, unit="m", label=("Flecha de la bóveda", "Vault rise")),
    intrados=Choice(
        "aparente",
        ["aparente", "encalado"],
        label=("Acabado inferior", "Soffit finish"),
        option_labels={
            "aparente": ("Ladrillo aparente", "Exposed brick"),
            "encalado": ("Encalado / pintado", "Whitewashed"),
        },
    ),
    bovedilla=Choice(
        "poliestireno",
        ["poliestireno", "concreto"],
        label=("Bovedilla", "Infill block"),
        option_labels={
            "poliestireno": ("Poliestireno (EPS)", "Expanded polystyrene"),
            "concreto": ("Concreto / cemento-arena", "Concrete block"),
        },
    ),
    voladizo=Float(0.0, min=0.0, max=0.60, unit="m", label=("Vuelo de vigas (canes)", "Beam-end overhang")),
    relleno=Int(
        1,
        min=0,
        max=1,
        label=("Relleno y capa de compresión (0 = en obra)", "Fill and topping (0 = under construction)"),
    ),
)

BRICK_L = 0.24  # along the arc
BRICK_W = 0.12  # along the beams (one row)
BRICK_T = 0.055  # vault thickness (brick laid flat)
JOINT = 0.010


def steel_profile(span):
    """Wide-flange size from span (depth ≈ span / 24, rounded to 4, 6 or 8 in). Returns (d, bf, tf, tw)."""
    d = span / 24.0
    if d <= 0.115:
        return 0.106, 0.103, 0.0088, 0.0071  # W4×13
    if d <= 0.165:
        return 0.152, 0.102, 0.0071, 0.0058  # W6×9
    return 0.203, 0.133, 0.0084, 0.0058  # W8×15


def i_beam(length, d, bf, tf, tw):
    """I-section extruded along Y, centred on y = 0, bottom at z = 0."""
    hb, hw = 0.5 * bf, 0.5 * tw
    prof = [
        (-hb, 0.0),
        (hb, 0.0),
        (hb, tf),
        (hw, tf),
        (hw, d - tf),
        (hb, d - tf),
        (hb, d),
        (-hb, d),
        (-hb, d - tf),
        (-hw, d - tf),
        (-hw, tf),
        (-hb, tf),
    ]
    return prim.extrude(prof, length).rotated(90.0, 0.0, 0.0).translated(0.0, 0.5 * length, 0.0)


def ledge_beam(length, d, b):
    """Precast concrete beam with bearing ledges (inverted T) for the vault springers."""
    hb = 0.5 * b
    prof = [
        (-hb, 0.0),
        (hb, 0.0),
        (hb, 0.05),
        (0.32 * b, 0.06),
        (0.32 * b, d),
        (-0.32 * b, d),
        (-0.32 * b, 0.06),
        (-hb, 0.05),
    ]
    return prim.extrude(prof, length).rotated(90.0, 0.0, 0.0).translated(0.0, 0.5 * length, 0.0)


def arc_points(x0, x1, z0, rise, n):
    """Segmental arc from (x0, z0) to (x1, z0) with the given rise; returns [(x, z, tangent_deg)]."""
    half = 0.5 * (x1 - x0)
    R = (half * half + rise * rise) / (2.0 * rise)
    cx = 0.5 * (x0 + x1)
    cz = z0 + rise - R
    a0 = math.asin(half / R)
    pts = []
    for i in range(n + 1):
        a = -a0 + 2.0 * a0 * i / n
        pts.append((cx + R * math.sin(a), cz + R * math.cos(a), math.degrees(a)))
    return pts, R, (cx, cz), a0


def vault_bay(x0, x1, z0, rise, length, rng, bricks, joints, fill_profiles, z_fill_top):
    """Bricks of one bay, its mortar backing shell and the fill profile above it."""
    pts, R, (cx, cz), a0 = arc_points(x0, x1, z0, rise, 24)
    arc_len = 2.0 * a0 * R
    n_b = max(2, int(round(arc_len / (BRICK_L + JOINT))))
    da = 2.0 * a0 / n_b
    n_rows = max(1, int(length / (BRICK_W + JOINT)))
    row_w = length / n_rows
    for r in range(n_rows):
        y = -0.5 * length + (r + 0.5) * row_w
        shift = 0.5 * da if r % 2 else 0.0
        k_lo = 0 if r % 2 == 0 else -1
        for k in range(k_lo, n_b):
            a_s = max(-a0, -a0 + k * da + shift)
            a_e = min(a0, -a0 + (k + 1) * da + shift)
            if a_e - a_s < 0.2 * da:
                continue
            a = 0.5 * (a_s + a_e)
            seg = R * (a_e - a_s) - JOINT
            rc = R + 0.5 * BRICK_T
            b = prim.box(seg, row_w - JOINT, BRICK_T - 0.004, center=(0.0, 0.0, 0.0))
            jitter = rng.uniform(-0.002, 0.002)
            b = b.rotated(0.0, math.degrees(a), 0.0)
            bricks.append(b.translated(cx + rc * math.sin(a), y, cz + rc * math.cos(a) + jitter))
    # Mortar backing shell (fills the joints when seen from below) as an extruded arch band
    inner = [
        (cx + (R + 0.006) * math.sin(-a0 + 2 * a0 * i / 24), cz + (R + 0.006) * math.cos(-a0 + 2 * a0 * i / 24))
        for i in range(25)
    ]
    r_j = R + BRICK_T - 0.008
    outer = [
        (cx + r_j * math.sin(-a0 + 2 * a0 * i / 24), cz + r_j * math.cos(-a0 + 2 * a0 * i / 24))
        for i in reversed(range(25))
    ]
    band = inner + outer
    joints.append(prim.extrude(band, length).rotated(90.0, 0.0, 0.0).translated(0.0, 0.5 * length, 0.0))
    # Fill above the extrados up to the levelling plane
    r_f = R + BRICK_T + 0.004
    top = [
        (cx + r_f * math.sin(-a0 + 2 * a0 * i / 24), cz + r_f * math.cos(-a0 + 2 * a0 * i / 24))
        for i in reversed(range(25))
    ]
    prof = list(reversed(top)) + [(x1 + 0.002, z_fill_top), (x0 - 0.002, z_fill_top)]
    fill_profiles.append(prof)


def extrude_xz(prof, length, y_c=0.0):
    return prim.extrude(prof, length).rotated(90.0, 0.0, 0.0).translated(0.0, y_c + 0.5 * length, 0.0)


def beam_positions(width, spacing, margin):
    n = max(2, int(round((width - 2.0 * margin) / spacing)) + 1)
    step = (width - 2.0 * margin) / (n - 1)
    return [-0.5 * width + margin + i * step for i in range(n)]


def build_cuna(p, rng, asm):
    W, Lb = p.ancho, p.largo
    beam_len = Lb + 2.0 * (0.15 + p.voladizo)
    beams, bricks, joints, fills = [], [], [], []
    if p.viga == "acero_ipr":
        d, bf, tf, tw = steel_profile(Lb)
        spring_dx, z_spring = 0.5 * tw + 0.004, tf
        beam_mat = "acero_pintado_negro"
    else:
        d, bf = max(0.15, Lb / 20.0), 0.16
        spring_dx, z_spring = 0.32 * bf + 0.002, 0.06
        beam_mat = "concreto_aparente"
    xs = beam_positions(W, p.sep_vigas, 0.5 * bf)
    for x in xs:
        mesh = i_beam(beam_len, d, bf, tf, tw) if p.viga == "acero_ipr" else ledge_beam(beam_len, d, bf)
        beams.append(mesh.translated(x, 0.0, 0.0))
    rise = p.flecha
    z_top = max(d, z_spring + rise + BRICK_T + 0.02) + 0.03
    for i in range(len(xs) - 1):
        x0, x1 = xs[i] + spring_dx, xs[i + 1] - spring_dx
        vault_bay(x0, x1, z_spring, rise, Lb, rng.child(f"bay{i}"), bricks, joints, fills, z_top)
    asm.part("vigas", merge(*beams), beam_mat)
    soffit = "tabique_pieza" if p.intrados == "aparente" else "aplanado_pintado"
    asm.part("boveda", merge(*bricks), soffit, parent="vigas")
    asm.part(
        "juntas", merge(*joints), "mortero_cemento" if p.intrados == "aparente" else "aplanado_pintado", parent="vigas"
    )
    if p.relleno:
        parts = [extrude_xz(f, Lb) for f in fills]
        parts.append(prim.box(W, Lb, 0.05, center=(0.0, 0.0, z_top + 0.025)))  # topping
        asm.part("relleno", merge(*parts), "concreto_aparente", parent="vigas")
        return z_top + 0.05
    return z_top


def joist(length, h):
    """Open-web precast joist: concrete heel 12 × 5 cm with an embedded welded truss on top."""
    heel = extrude_xz([(-0.06, 0.0), (0.06, 0.0), (0.06, 0.035), (0.045, 0.05), (-0.045, 0.05), (-0.06, 0.035)], length)
    steel = []
    top_z = h - 0.01
    steel.append(prim.rod([(0.0, -0.5 * length, top_z), (0.0, 0.5 * length, top_z)], 0.005, sides=6))
    for sx in (-0.035, 0.035):
        steel.append(prim.rod([(sx, -0.5 * length, 0.03), (sx, 0.5 * length, 0.03)], 0.0035, sides=6))
        n = int(length / 0.20)
        pts = []
        for k in range(n + 1):
            y = -0.5 * length + k * length / n
            pts.append((sx, y, 0.045) if k % 2 == 0 else (0.0, y, top_z))
        steel.append(prim.rod(pts, 0.0025, sides=5))
    return heel, steel


def build_vigueta(p, rng, asm):
    W, Lb = p.ancho, p.largo
    spacing = 0.70
    h_blk = 0.15
    topping = 0.05
    xs = beam_positions(W, spacing, 0.06)
    heels, steel, blocks, mesh = [], [], [], []
    for x in xs:
        heel, st = joist(Lb + 0.20, h_blk + 0.02)
        heels.append(heel.translated(x, 0.0, 0.0))
        steel += [s.translated(x, 0.0, 0.0) for s in st]
    # Infill blocks: 1.22 m (EPS) or 0.25 m (concrete) long, resting on the heels, with a shallow vault soffit
    blk_len = 1.22 if p.bovedilla == "poliestireno" else 0.25
    for i in range(len(xs) - 1):
        x0, x1 = xs[i] + 0.045, xs[i + 1] - 0.045
        n = max(1, int(math.ceil(Lb / blk_len)))
        for k in range(n):
            y0 = -0.5 * Lb + k * blk_len
            y1 = min(0.5 * Lb, y0 + blk_len)
            prof = [
                (x0, 0.035),
                (x0 + 0.03, 0.035),
                (x0 + 0.06, 0.05),
                (x1 - 0.06, 0.05),
                (x1 - 0.03, 0.035),
                (x1, 0.035),
                (x1, h_blk),
                (x0, h_blk),
            ]
            blocks.append(extrude_xz(prof, y1 - y0 - 0.004, y_c=0.5 * (y0 + y1)))
    z_top = h_blk + topping
    asm.part("vigas", merge(*heels), "concreto_aparente")
    asm.part(
        "boveda", merge(*blocks), "poliestireno" if p.bovedilla == "poliestireno" else "block_pieza", parent="vigas"
    )
    # Welded mesh 6×6-10/10 (15 cm grid) sitting on the truss tops
    z_m = h_blk + 0.018
    nx = int(W / 0.15)
    ny = int(Lb / 0.15)
    for i in range(nx + 1):
        x = -0.5 * W + i * W / nx
        mesh.append(prim.box(0.0034, Lb, 0.0034, center=(x, 0.0, z_m)))
    for j in range(ny + 1):
        y = -0.5 * Lb + j * Lb / ny
        mesh.append(prim.box(W, 0.0034, 0.0034, center=(0.0, y, z_m + 0.0034)))
    asm.part("juntas", merge(*(steel + mesh)), "acero_corrugado", parent="vigas")
    if p.relleno:
        asm.part(
            "relleno",
            prim.box(W, Lb, topping + 0.012, center=(0.0, 0.0, h_blk - 0.006 + 0.5 * (topping + 0.012))),
            "concreto_aparente",
            parent="vigas",
        )
    return z_top


def build_terrado(p, rng, asm):
    W, Lb = p.ancho, p.largo
    spacing = min(p.sep_vigas, 0.90)
    bw, bd = 0.10, 0.20
    beam_len = Lb + 2.0 * (0.15 + p.voladizo)
    xs = beam_positions(W, spacing, 0.5 * bw)
    beams, planks, bricks = [], [], []
    for i, x in enumerate(xs):
        r = rng.child(f"viga{i}")
        # Hand-hewn beams: slight twist/size variation; canes get a rounded (cut) end profile
        w = bw * r.uniform(0.92, 1.08)
        h = bd * r.uniform(0.94, 1.0)
        beams.append(prim.box(w, beam_len, h, center=(x, 0.0, 0.5 * h)))
        if p.voladizo > 0.05:
            for s in (-1.0, 1.0):
                beams.append(
                    prim.box(
                        w * 0.98,
                        0.06,
                        h * 0.55,
                        center=(x, s * (0.5 * beam_len + 0.03), 0.5 * h * 0.55 + 0.5 * h * 0.45),
                    )
                )
    # Planks (tablas) across the beams
    z_p = bd
    n_t = int(Lb / 0.20)
    for k in range(n_t):
        y = -0.5 * Lb + (k + 0.5) * Lb / n_t
        planks.append(prim.box(W, Lb / n_t - 0.008, 0.022, center=(0.0, y, z_p + 0.011)))
    z_earth = z_p + 0.022
    t_earth = 0.15
    # Top enladrillado: square tiles 0.25 m laid on the earth (terrado) with joints
    z_br = z_earth + t_earth
    nx, ny = int(W / 0.25), int(Lb / 0.25)
    if p.relleno:
        for i in range(nx):
            for j in range(ny):
                x = -0.5 * W + (i + 0.5) * W / nx
                y = -0.5 * Lb + (j + 0.5) * Lb / ny
                bricks.append(prim.box(W / nx - 0.01, Lb / ny - 0.01, 0.025, center=(x, y, z_br + 0.0125)))
    asm.part("vigas", merge(*beams), "madera_viga")
    asm.part("boveda", merge(*planks), "madera_cimbra", parent="vigas")
    asm.part(
        "juntas",
        prim.box(W, Lb, 0.006, center=(0.0, 0.0, z_br + 0.003))
        if p.relleno
        else prim.box(W, Lb, 0.004, center=(0.0, 0.0, z_earth + 0.002)),
        "mortero_cemento",
        parent="vigas",
    )
    if p.relleno:
        earth = prim.box(W, Lb, t_earth, center=(0.0, 0.0, z_earth + 0.5 * t_earth))
        asm.part("relleno", merge(earth, *bricks), "tabique_pieza", parent="vigas")
        return z_br + 0.025
    return z_earth


def build(p, rng):
    asm = Assembly()
    if p.sistema == "boveda_cuna":
        z_top = build_cuna(p, rng, asm)
    elif p.sistema == "vigueta_bovedilla":
        z_top = build_vigueta(p, rng, asm)
    else:
        z_top = build_terrado(p, rng, asm)
    asm.socket("SOCKET_azotea", (0.0, 0.0, z_top))
    return asm
