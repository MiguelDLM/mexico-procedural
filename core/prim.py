# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Primitive builders. All return closed, outward-facing meshes unless stated otherwise."""

from __future__ import annotations

import math

import numpy as np

from . import shapes
from .geometry import Mesh

EPS = 1e-9


# --------------------------------------------------------------------------- basic solids
def box(sx: float, sy: float, sz: float, center=(0.0, 0.0, 0.0)) -> Mesh:
    """Axis-aligned box of size (sx, sy, sz) centred on ``center``."""
    cx, cy, cz = center
    x, y, z = sx / 2, sy / 2, sz / 2
    v = [(cx - x, cy - y, cz - z), (cx + x, cy - y, cz - z), (cx + x, cy + y, cz - z), (cx - x, cy + y, cz - z),
         (cx - x, cy - y, cz + z), (cx + x, cy - y, cz + z), (cx + x, cy + y, cz + z), (cx - x, cy + y, cz + z)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return Mesh(v, f)


def extrude(profile, height: float, z0: float = 0.0) -> Mesh:
    """Extrude a closed 2-D profile (x, y) along +Z from ``z0``."""
    p = shapes.ccw(profile)
    r0 = [(x, y, z0) for x, y in p]
    r1 = [(x, y, z0 + height) for x, y in p]
    return loft([r0, r1], cap_start=True, cap_end=True)


def cylinder(radius: float, height: float, segments: int = 16, z0: float = 0.0) -> Mesh:
    return extrude(shapes.circle(radius, segments), height, z0)


def tube(r_outer: float, r_inner: float, height: float, segments: int = 16, z0: float = 0.0) -> Mesh:
    """Hollow cylinder (pipe section) along +Z."""
    prof = [(r_inner, z0), (r_outer, z0), (r_outer, z0 + height), (r_inner, z0 + height)]
    return lathe(prof, segments, closed=True)


# --------------------------------------------------------------------------- lathe
def lathe(profile, segments: int = 32, closed: bool = False) -> Mesh:
    """Surface of revolution about +Z.

    ``profile`` is a list of (r, z). Points with r = 0 become poles. The outside of the surface is on the
    right-hand side when walking along the profile in the (r right, z up) plane. A profile that starts and ends
    on the axis, or ``closed=True``, yields a closed solid (made outward-facing automatically).
    """
    s = max(3, int(segments))
    verts: list[tuple[float, float, float]] = []
    rings: list = []
    for r, z in profile:
        if r <= EPS:
            rings.append(len(verts))
            verts.append((0.0, 0.0, float(z)))
        else:
            start = len(verts)
            for j in range(s):
                a = 2 * math.pi * j / s
                verts.append((r * math.cos(a), r * math.sin(a), float(z)))
            rings.append(list(range(start, start + s)))
    pairs = list(zip(rings[:-1], rings[1:]))
    if closed:
        pairs.append((rings[-1], rings[0]))
    faces = []
    for a, b in pairs:
        if isinstance(a, int) and isinstance(b, int):
            continue
        for j in range(s):
            k = (j + 1) % s
            if isinstance(a, int):
                faces.append((a, b[k], b[j]))
            elif isinstance(b, int):
                faces.append((a[j], a[k], b))
            else:
                faces.append((a[j], a[k], b[k], b[j]))
    mesh = Mesh(verts, faces)
    ends_on_axis = isinstance(rings[0], int) and isinstance(rings[-1], int)
    if closed or ends_on_axis:
        mesh = mesh.ensure_outward()
    return mesh


# --------------------------------------------------------------------------- loft / sweep
def loft(rings, cap_start: bool = True, cap_end: bool = True, wrap: bool = False) -> Mesh:
    """Skin a sequence of closed 3-D rings with the same vertex count.

    ``wrap`` connects the last ring to the first (closed path; no caps).
    """
    rings = [np.asarray(r, dtype=np.float64) for r in rings]
    m = len(rings[0])
    if any(len(r) != m for r in rings):
        raise ValueError("all rings must have the same number of points")
    verts = np.vstack(rings)
    faces = []
    n = len(rings)
    last = n if wrap else n - 1
    for i in range(last):
        a, b = i * m, ((i + 1) % n) * m
        for j in range(m):
            k = (j + 1) % m
            faces.append((a + j, a + k, b + k, b + j))
    if not wrap:
        if cap_start:
            faces.append(tuple(reversed(range(0, m))))
        if cap_end:
            faces.append(tuple(range((n - 1) * m, n * m)))
    mesh = Mesh(verts, faces)
    if wrap or (cap_start and cap_end):
        mesh = mesh.ensure_outward()
    return mesh


def _dedupe(points):
    out = [points[0]]
    for p in points[1:]:
        if np.linalg.norm(p - out[-1]) > 1e-7:
            out.append(p)
    return out


def fillet_path(points, radius: float, segments: int = 6, closed: bool = False):
    """Round the corners of a polyline with quadratic Bézier fillets of approximately ``radius``."""
    pts = _dedupe([np.asarray(p, dtype=np.float64) for p in points])
    n = len(pts)
    if radius <= 0 or n < 3:
        return pts
    out = []
    idx = range(n) if closed else range(n)
    for i in idx:
        if not closed and (i == 0 or i == n - 1):
            out.append(pts[i])
            continue
        a, p, b = pts[(i - 1) % n], pts[i], pts[(i + 1) % n]
        d1, d2 = p - a, b - p
        l1, l2 = np.linalg.norm(d1), np.linalg.norm(d2)
        u1, u2 = d1 / l1, d2 / l2
        c = float(np.clip(np.dot(u1, u2), -1.0, 1.0))
        if c > 0.9999:
            out.append(p)
            continue
        turn = math.acos(c)
        t = min(radius * math.tan(turn / 2), 0.5 * l1, 0.5 * l2)
        s, e = p - u1 * t, p + u2 * t
        for k in range(segments + 1):
            u = k / segments
            out.append((1 - u) ** 2 * s + 2 * u * (1 - u) * p + u ** 2 * e)
    return _dedupe(out)


def _arc_params(points):
    s = [0.0]
    for i in range(1, len(points)):
        s.append(s[-1] + float(np.linalg.norm(np.asarray(points[i], float) - np.asarray(points[i - 1], float))))
    total = s[-1] or 1.0
    return [x / total for x in s]


def _interp_vec(params, vecs, t):
    for i in range(1, len(params)):
        if t <= params[i] or i == len(params) - 1:
            a, b = params[i - 1], params[i]
            w = 0.0 if b <= a else min(1.0, max(0.0, (t - a) / (b - a)))
            return (1 - w) * np.asarray(vecs[i - 1], float) + w * np.asarray(vecs[i], float)
    return np.asarray(vecs[-1], float)


def sweep(path, profile, closed: bool = False, caps: bool = True, bend_radius: float = 0.0,
          bend_segments: int = 6, up=None, taper=(1.0, 1.0), profile_end=None, morph=(0.0, 1.0)) -> Mesh:
    """Sweep a closed 2-D ``profile`` along a 3-D polyline ``path``.

    Profile x maps to the frame normal, y to the binormal. With a single ``up`` vector (or None) the frames are
    rotation-minimising, starting from ``up`` projected off the tangent. With ``up`` given as a list (one vector
    per path point, interpolated along the path) the normal follows that guide at every point instead: the
    profile never twists, which is what moulded arms and legs need. Corners get mitre compensation, or fillets
    with ``bend_radius``. ``taper`` scales the profile linearly from start to end. ``profile_end`` (same point
    count) morphs the section from ``profile`` to ``profile_end`` between the normalised arc lengths ``morph``.
    """
    guides = None
    if up is not None and len(up) and isinstance(up[0], (list, tuple)):
        guides = [np.asarray(u, float) for u in up]
        guide_params = _arc_params(path)
        up = guides[0]
    prof = shapes.ccw(profile)
    prof_end = None
    if profile_end is not None:
        flip = shapes.area(profile) < 0
        prof_end = list(reversed(profile_end)) if flip else list(profile_end)
        if len(prof_end) != len(prof):
            raise ValueError("profile_end must have the same number of points as profile")
    pts = fillet_path(path, bend_radius, bend_segments, closed) if bend_radius > 0 else \
        _dedupe([np.asarray(p, dtype=np.float64) for p in path])
    n = len(pts)
    if n < 2:
        raise ValueError("sweep path needs at least two distinct points")
    seg = [pts[(i + 1) % n] - pts[i] for i in range(n if closed else n - 1)]
    seg_u = [s / np.linalg.norm(s) for s in seg]

    tangents, bends = [], []
    for i in range(n):
        if closed:
            d_in, d_out = seg_u[i - 1], seg_u[i]
        elif i == 0:
            d_in = d_out = seg_u[0]
        elif i == n - 1:
            d_in = d_out = seg_u[-1]
        else:
            d_in, d_out = seg_u[i - 1], seg_u[i]
        t = d_in + d_out
        nt = np.linalg.norm(t)
        t = d_out if nt < 1e-9 else t / nt
        tangents.append(t)
        cos_half = float(np.clip(np.dot(t, d_out), 0.25, 1.0))
        bend_dir = d_out - d_in
        bl = np.linalg.norm(bend_dir)
        bends.append((1.0 / cos_half, bend_dir / bl if bl > 1e-9 else None))

    t0 = tangents[0]
    ref = np.asarray(up if up is not None else (0.0, 0.0, 1.0), dtype=np.float64)
    if abs(float(np.dot(ref, t0))) > 0.99:
        ref = np.array([0.0, 1.0, 0.0]) if abs(t0[1]) < 0.99 else np.array([1.0, 0.0, 0.0])
    nrm = ref - np.dot(ref, t0) * t0
    nrm /= np.linalg.norm(nrm)

    # arc-length parameter for taper
    lengths = [0.0]
    for i in range(1, n):
        lengths.append(lengths[-1] + float(np.linalg.norm(pts[i] - pts[i - 1])))
    total = lengths[-1] or 1.0

    rings = []
    params = [x / total for x in lengths]
    for i in range(n):
        t = tangents[i]
        if guides is not None:
            g = _interp_vec(guide_params, guides, params[i])
            cand = g - np.dot(g, t) * t
            if np.linalg.norm(cand) > 1e-6:
                nrm = cand
        if i > 0 or guides is not None:
            nrm = nrm - np.dot(nrm, t) * t
            ln = np.linalg.norm(nrm)
            if ln < 1e-9:
                nrm = np.cross(t, np.array([1.0, 0.0, 0.0]))
                ln = np.linalg.norm(nrm)
            nrm = nrm / ln
        bnm = np.cross(t, nrm)
        sc = taper[0] + (taper[1] - taper[0]) * (lengths[i] / total)
        k, mdir = bends[i]
        ring = []
        section = prof
        if prof_end is not None:
            m0, m1 = morph
            w = min(1.0, max(0.0, (params[i] - m0) / ((m1 - m0) or 1.0)))
            w = w * w * (3 - 2 * w)
            section = [(a[0] + (b[0] - a[0]) * w, a[1] + (b[1] - a[1]) * w) for a, b in zip(prof, prof_end)]
        for x, y in section:
            o = (x * sc) * nrm + (y * sc) * bnm
            if mdir is not None and k > 1.0001:
                o = o + (k - 1.0) * np.dot(o, mdir) * mdir
            ring.append(pts[i] + o)
        rings.append(ring)
    return loft(rings, cap_start=caps, cap_end=caps, wrap=closed)


def rod(path, radius: float, sides: int = 12, closed: bool = False, bend_radius: float = 0.0,
        bend_segments: int = 6, caps: bool = True) -> Mesh:
    """Round bar or tube (outer surface) along a polyline — metal furniture, frames, handles."""
    return sweep(path, shapes.circle(radius, sides), closed=closed, caps=caps, bend_radius=bend_radius,
                 bend_segments=bend_segments)
