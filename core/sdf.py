# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Signed-distance modelling for moulded, organic one-piece objects.

Shapes are trees of nodes evaluated on (N, 3) point arrays (negative inside). Smooth unions give every junction
its own fillet radius ``k``; holes are smooth subtractions. ``mesh()`` extracts a closed surface with surface
nets on a regular grid and projects the vertices onto the zero level set. Pure NumPy, no Blender.
"""

from __future__ import annotations

import math

import numpy as np

from .geometry import Mesh, axis_angle_matrix

PAD = 0.06          # nodes are evaluated exactly only inside their bounds grown by PAD


# ----------------------------------------------------------------------------- helpers
def _poly_sdf(q: np.ndarray, poly: np.ndarray) -> np.ndarray:
    """Signed distance from 2-D points ``q`` (N,2) to a closed polygon (M,2); negative inside.
    Vectorised over edges in blocks of points."""
    A = np.asarray(poly, float)
    keep = np.linalg.norm(A - np.roll(A, 1, axis=0), axis=1) > 1e-12      # drop repeated points
    A = A[keep]
    B = np.roll(A, 1, axis=0)
    E = B - A
    EE = np.einsum("ij,ij->i", E, E)
    out = np.empty(len(q))
    step = max(1, 400_000 // max(1, len(A)))
    for c0 in range(0, len(q), step):
        Q = q[c0:c0 + step]
        W = Q[:, None, :] - A[None]                                   # (C, M, 2)
        t = np.clip(np.einsum("cmk,mk->cm", W, E) / EE, 0.0, 1.0)
        D = W - t[..., None] * E
        d = np.einsum("cmk,cmk->cm", D, D).min(axis=1)
        c1 = Q[:, None, 1] >= A[None, :, 1]
        c2 = Q[:, None, 1] < B[None, :, 1]
        c3 = E[None, :, 0] * W[..., 1] > E[None, :, 1] * W[..., 0]
        flips = ((c1 & c2 & c3) | (~c1 & ~c2 & ~c3)).sum(axis=1) & 1
        out[c0:c0 + step] = np.where(flips == 1, -1.0, 1.0) * np.sqrt(d)
    return out


def _polyline_dist(q: np.ndarray, pts: np.ndarray) -> np.ndarray:
    d = np.full(len(q), np.inf)
    for i in range(len(pts) - 1):
        a, e = pts[i], pts[i + 1] - pts[i]
        w = q - a
        t = np.clip((w @ e) / float(e @ e), 0.0, 1.0)
        dd = w - np.outer(t, e)
        d = np.minimum(d, np.einsum("ij,ij->i", dd, dd))
    return np.sqrt(d)


def _round_rect(a, b, hw, hh, r):
    qx = np.abs(a) - hw + r
    qy = np.abs(b) - hh + r
    out = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2)
    return out + np.minimum(np.maximum(qx, qy), 0) - r


def _extrude(d2, dz, r):
    """Combine a 2-D distance and a slab distance into a solid with rounded edges of radius r."""
    a = d2 + r
    b = dz
    return np.sqrt(np.maximum(a, 0) ** 2 + np.maximum(b, 0) ** 2) + np.minimum(np.maximum(a, b), 0) - r


def smin(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b * (1 - h) + a * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


# ----------------------------------------------------------------------------- nodes
class Node:
    lo: np.ndarray
    hi: np.ndarray

    def __call__(self, p: np.ndarray) -> np.ndarray:
        lo, hi = self.lo - PAD, self.hi + PAD
        mask = np.all((p >= lo) & (p <= hi), axis=1)
        # outside the padded bounds: distance to the box (a lower bound, enough for blending)
        q = np.maximum(np.maximum(self.lo - p, p - self.hi), 0.0)
        out = np.sqrt(np.einsum("ij,ij->i", q, q))
        if mask.any():
            out[mask] = self.eval(p[mask])
        return out

    def eval(self, p):  # pragma: no cover - abstract
        raise NotImplementedError


class Slab(Node):
    """A 2-D outline (x, y) extruded between z0 and z1 with rounded edges; optional dish (sag at the centre)."""

    def __init__(self, outline, z0, z1, edge=0.005, dish=0.0, rect=None):
        # ``rect`` = (cx, cy, half_w, half_d, corner_radius): analytic rounded rectangle instead of a polygon
        self.rect = rect
        if rect is not None:
            cx, cy, hw, hd, _ = rect
            outline = [(cx - hw, cy - hd), (cx + hw, cy - hd), (cx + hw, cy + hd), (cx - hw, cy + hd)]
        self.poly = np.asarray(outline, float)
        self.z0, self.z1, self.r, self.dish = z0, z1, edge, dish
        self.hx, self.hy = np.abs(self.poly).max(axis=0)
        self.lo = np.array([*self.poly.min(axis=0), z0 - dish])
        self.hi = np.array([*self.poly.max(axis=0), z1])

    def eval(self, p):
        if self.rect is not None:
            cx, cy, hw, hd, r = self.rect
            d2 = _round_rect(p[:, 0] - cx, p[:, 1] - cy, hw, hd, r)
        else:
            d2 = _poly_sdf(p[:, :2], self.poly)
        u = np.clip(1 - (p[:, 0] / self.hx) ** 2 - (p[:, 1] / self.hy) ** 2, 0, 1)
        sag = self.dish * u
        zc = (self.z0 + self.z1) / 2 - sag
        dz = np.abs(p[:, 2] - zc) - ((self.z1 - self.z0) / 2 - self.r)
        return _extrude(d2, dz, self.r)


class Panel(Node):
    """A flat 2-D outline (u across, v up) with holes, of a given thickness, bent around a vertical axis
    (radius ``wrap``, concave towards −y), reclined by ``recline`` degrees about X and moved to ``origin``.
    ``rim`` (a polyline in (u, v)) adds a rolled, thicker edge of radius ``rim_r``."""

    def __init__(self, outline, thickness, origin, wrap=0.5, recline=0.0, holes=(), edge=0.004,
                 hole_round=0.004, rim=None, rim_r=0.0, rim_k=0.01):
        self.poly = np.asarray(outline, float)
        self.holes = [np.asarray(h, float) for h in holes]
        self.t, self.R, self.r = thickness, wrap, edge
        self.hole_round = hole_round
        self.rim = None if rim is None else np.asarray(rim, float)
        self.rim_r, self.rim_k = rim_r, rim_k
        self.origin = np.asarray(origin, float)
        self.inv = axis_angle_matrix((1, 0, 0), recline)        # undoes the recline (−recline applied)
        fwd = axis_angle_matrix((1, 0, 0), -recline)
        umin, vmin = self.poly.min(axis=0)
        umax, vmax = self.poly.max(axis=0)
        corners = []
        for u in (umin, 0.0, umax):
            for v in (vmin, vmax):
                for w in (-thickness - rim_r, thickness + rim_r):
                    th = u / self.R
                    x, y = (self.R + w) * math.sin(th), (self.R + w) * math.cos(th) - self.R
                    corners.append(fwd @ np.array([x, y, v]) + self.origin)
        c = np.asarray(corners)
        self.lo, self.hi = c.min(axis=0), c.max(axis=0)

    def local(self, p):
        q = (p - self.origin) @ self.inv.T
        rr = np.sqrt(q[:, 0] ** 2 + (q[:, 1] + self.R) ** 2)
        u = self.R * np.arctan2(q[:, 0], q[:, 1] + self.R)
        return u, q[:, 2], rr - self.R

    def eval(self, p):
        u, v, w = self.local(p)
        uv = np.stack([u, v], axis=1)
        d2 = _poly_sdf(uv, self.poly)
        for h in self.holes:
            hlo, hhi = h.min(axis=0) - 0.02, h.max(axis=0) + 0.02
            m = np.all((uv >= hlo) & (uv <= hhi), axis=1)
            if m.any():
                d2[m] = smax(d2[m], -_poly_sdf(uv[m], h), self.hole_round)
        d = _extrude(d2, np.abs(w) - (self.t / 2 - self.r), self.r)
        if self.rim is not None:
            dr = np.sqrt(_polyline_dist(uv, self.rim) ** 2 + w ** 2) - self.rim_r
            d = smin(d, dr, self.rim_k)
        return d


class Sweep(Node):
    """A section swept along a dense polyline, with a per-point guide for the section's width axis (no twisting)
    and per-point section parameters (interpolated along the path).

    ``kind="rect"``: sections are (half_width, half_height, corner_radius, unused).
    ``kind="L"``: an angle profile, as in moulded-chair legs: sections are (half_size, wall, bevel, fill). The
    outer corner of the L points along +guide and +up·``flip``; ``fill`` (0→1) fills the L into a slightly larger,
    rounded square (feet)."""

    def __init__(self, path, sections, guides, kind="rect", flip=1.0):
        self.pts = np.asarray(path, float)
        self.sec = np.asarray(sections, float)
        if self.sec.shape[1] == 3:
            self.sec = np.concatenate([self.sec, np.zeros((len(self.sec), 1))], axis=1)
        self.guide = np.asarray(guides, float)
        self.kind, self.flip = kind, float(flip)
        grow = self.sec[:, :2].max() * (1.5 if kind in ("L", "U") else 1.0)
        self.lo = self.pts.min(axis=0) - grow
        self.hi = self.pts.max(axis=0) + grow

    def section(self, a, b, sec):
        if self.kind == "rect":
            return _round_rect(a, b, sec[:, 0], sec[:, 1], np.minimum(sec[:, 2], sec[:, :2].min(axis=1) * 0.99))
        hs, wall, bevel, fill = sec[:, 0], sec[:, 1], sec[:, 2], sec[:, 3]
        sq = _round_rect(a, b, hs, hs, bevel)
        if self.kind == "U":                                           # channel open towards −guide
            cut = np.maximum(a - (hs - wall), np.abs(b) - (hs - wall))
        else:                                                          # L: inner quadrant removed
            cut = np.maximum(a - (hs - wall), b - (hs - wall))
        ell = smax(sq, -cut, 0.004)
        foot = _round_rect(a, b, hs * 1.12, hs * 1.12, bevel * 1.4)
        return ell * (1 - fill) + foot * fill

    def eval(self, p):
        A = self.pts[:-1]
        E = self.pts[1:] - A
        L = np.maximum(np.linalg.norm(E, axis=1), 1e-9)
        T = E / L[:, None]
        nseg = len(A)
        out = np.empty(len(p))
        P = self.pts
        P2 = np.einsum("ij,ij->i", P, P)
        for c0 in range(0, len(p), 50_000):
            q = p[c0:c0 + 50_000]
            # nearest path vertex via one matrix product, then the better of its two adjacent segments
            dv = P2[None, :] - 2.0 * (q @ P.T)
            v = np.argmin(dv, axis=1)
            cand = np.stack([np.clip(v - 1, 0, nseg - 1), np.clip(v, 0, nseg - 1)], axis=1)
            best = None
            for j in range(2):
                sg = cand[:, j]
                wj = q - A[sg]
                axj = np.einsum("ij,ij->i", wj, T[sg])
                sj = np.clip(axj / L[sg], 0.0, 1.0)
                rj = wj - (sj * L[sg])[:, None] * T[sg]
                dj = np.einsum("ij,ij->i", rj, rj)
                if best is None:
                    best, seg = dj, sg.copy()
                else:
                    take = dj < best
                    best = np.where(take, dj, best)
                    seg = np.where(take, sg, seg)
            W = q - A[seg]
            ax_seg = np.einsum("ij,ij->i", W, T[seg])
            s_seg = np.clip(ax_seg / L[seg], 0.0, 1.0)
            w = W
            t = T[seg]
            axs = ax_seg
            ss = s_seg[:, None]
            g = self.guide[seg] * (1 - ss) + self.guide[seg + 1] * ss
            g = g - np.einsum("ij,ij->i", g, t)[:, None] * t
            g /= np.maximum(np.linalg.norm(g, axis=1), 1e-9)[:, None]
            up = np.cross(t, g)
            sec = self.sec[seg] * (1 - ss) + self.sec[seg + 1] * ss
            d2 = self.section(np.einsum("ij,ij->i", w, g), np.einsum("ij,ij->i", w, up) * self.flip, sec)
            da = np.full(len(q), -1.0)                                # flat caps only at the path's two ends
            first, last = seg == 0, seg == nseg - 1
            da[first] = -axs[first]
            da[last] = np.maximum(da[last], axs[last] - L[seg[last]])
            out[c0:c0 + 50_000] = (np.sqrt(np.maximum(d2, 0) ** 2 + np.maximum(da, 0) ** 2)
                                   + np.minimum(np.maximum(d2, da), 0))
        return out


class Wall(Node):
    """A thin wall standing on a plan curve, like the back and sides of a moulded tub chair.

    ``plan``: (x, y) polyline; the outside is on its left. Wall coordinates are (s, z): s = arc length along the
    plan, z = height. The wall's unrolled shape is the region ``bottom(s) ≤ z ≤ top(s)`` (piecewise-linear
    profiles of (s, z) points) minus ``holes`` (polygons in (s, z)). ``lean`` (per plan point, metres per metre)
    tilts the wall outwards with height above ``base_z``. ``flange`` ((s, width) points) widens the top edge
    outwards into a flat band (armrests, rolled rim) while the inner face stays continuous. Constant
    ``thickness`` with naturally rounded edges.

    Leaning is done by shearing space, not by offsetting the plan, so curved corners stay clean: above
    ``base_z`` the wall reclines by ``recline`` degrees where y ≥ ``recline_y`` (blending in from
    ``recline_y0``) and the sides lean out by ``side_lean`` (m per m). Below ``base_z`` (parts of the wall that
    reach the floor, e.g. front posts that become legs) the wall splays out by ``splay`` sideways and
    ``splay_front`` forwards (where y < 0), m per m."""

    def __init__(self, plan, top, bottom, thickness, base_z=0.0, holes=(), hole_round=0.004, flange=None,
                 recline=0.0, recline_y0=0.0, recline_y=0.0, side_lean=0.0, splay=0.0, splay_front=0.0):
        self.plan = np.asarray(plan, float)
        seg = np.linalg.norm(np.diff(self.plan, axis=0), axis=1)
        self.s = np.concatenate([[0.0], np.cumsum(seg)])
        self.S = float(self.s[-1])
        self.top = np.asarray(top, float)
        self.bottom = np.asarray(bottom, float)
        # unrolled outline: top edge left → right, then the bottom edge back
        self.domain = np.concatenate([self.top, self.bottom[::-1]])
        self.t = thickness
        self.base_z = base_z
        self.tan_r = math.tan(math.radians(recline))
        self.ry0, self.ry1 = recline_y0, max(recline_y, recline_y0 + 1e-6)
        self.side_lean = side_lean
        self.splay, self.splay_front = splay, splay_front
        self.holes = [np.asarray(h, float) for h in holes]
        self.hole_round = hole_round
        self.flange = None if flange is None else np.asarray(flange, float)
        zmax, zmin = self.top[:, 1].max(), self.bottom[:, 1].min()
        reach = max(self.tan_r, side_lean) * (zmax - base_z) + max(splay, splay_front) * (base_z - zmin) + \
            thickness + \
            (0.0 if self.flange is None else float(self.flange[:, 1].max()))
        self.lo = np.array([*(self.plan.min(axis=0) - reach), zmin - thickness])
        self.hi = np.array([*(self.plan.max(axis=0) + reach), zmax + thickness])

    def eval(self, p):
        h = np.maximum(p[:, 2] - self.base_z, 0.0)
        down = np.maximum(self.base_z - p[:, 2], 0.0)
        wy = np.clip((p[:, 1] - self.ry0) / (self.ry1 - self.ry0), 0.0, 1.0)
        wy = wy * wy * (3 - 2 * wy)
        p = p.copy()
        p[:, 1] -= self.tan_r * h * wy
        p[:, 1] += self.splay_front * down * (p[:, 1] < 0)
        p[:, 0] -= np.sign(p[:, 0]) * (self.side_lean * h * (1 - wy) + self.splay * down)
        P, A = self.plan, self.plan[:-1]
        E = P[1:] - A
        L = np.maximum(np.linalg.norm(E, axis=1), 1e-12)
        T = E / L[:, None]
        nseg = len(A)
        q = p[:, :2]
        dv = np.einsum("ij,ij->i", P, P)[None, :] - 2.0 * (q @ P.T)
        v = np.argmin(dv, axis=1)
        best = seg = None
        for sg in (np.clip(v - 1, 0, nseg - 1), np.clip(v, 0, nseg - 1)):
            w = q - A[sg]
            t = np.clip(np.einsum("ij,ij->i", w, T[sg]) / L[sg], 0.0, 1.0)
            r = w - (t * L[sg])[:, None] * T[sg]
            dd = np.einsum("ij,ij->i", r, r)
            if best is None:
                best, seg = dd, sg
            else:
                take = dd < best
                best, seg = np.where(take, dd, best), np.where(take, sg, seg)
        w = q - A[seg]
        ax = np.einsum("ij,ij->i", w, T[seg])
        tt = np.clip(ax / L[seg], 0.0, 1.0)
        s = self.s[seg] + tt * L[seg]
        nrm = np.stack([-T[seg][:, 1], T[seg][:, 0]], axis=1)          # left normal = outside
        n = np.einsum("ij,ij->i", w, nrm)
        over = np.where(seg == 0, -ax, 0.0)                            # beyond the curve's ends
        over = np.where(seg == nseg - 1, np.maximum(over, ax - L[seg]), over)
        over = np.maximum(over, 0.0)
        z = p[:, 2]
        top = np.interp(s, self.top[:, 0], self.top[:, 1])
        bot = np.interp(s, self.bottom[:, 0], self.bottom[:, 1])
        dn = n
        st = np.stack([s, z], axis=1)
        dom = np.maximum(bot - z, z - top)
        # near the outline use true 2-D distances in the unrolled wall (edges can be steep or vertical: back
        # corners, front posts); vertical differences there would stack the edge into steps
        ends = (s < 0.075) | (s > self.S - 0.075)
        near = (np.abs(z - top) < 0.05) | (np.abs(z - bot) < 0.05) | ends
        if near.any():
            dom[near] = _poly_sdf(st[near], self.domain)
        for hp in self.holes:
            hlo, hhi = hp.min(axis=0) - 0.02, hp.max(axis=0) + 0.02
            m = np.all((st >= hlo) & (st <= hhi), axis=1)
            if m.any():
                dom[m] = smax(dom[m], -_poly_sdf(st[m], hp), self.hole_round)
        dom = np.sqrt(np.maximum(dom, 0) ** 2 + over ** 2) + np.minimum(dom, 0) * (over <= 0)
        d = np.sqrt(dn ** 2 + np.maximum(dom, 0) ** 2) - self.t / 2
        if self.flange is not None:
            fw = np.interp(s, self.flange[:, 0], self.flange[:, 1])
            edge = np.abs(z - top)
            m = (edge < 0.06) | ends
            if m.any():
                edge[m] = _polyline_dist(st[m], self.top)
            # the band grows outwards only: its inner face stays flush with the wall's inner face
            nc = n - (fw - self.t) / 2
            df = np.sqrt(np.maximum(np.abs(nc) - (fw - self.t) / 2, 0) ** 2 + edge ** 2 + over ** 2) - self.t / 2
            d = smin(d, df, self.t * 0.6)
        return d


class Union(Node):
    def __init__(self, nodes, k=0.0):
        self.nodes, self.k = list(nodes), k
        self.lo = np.min([n.lo for n in self.nodes], axis=0)
        self.hi = np.max([n.hi for n in self.nodes], axis=0)

    def __call__(self, p):
        d = self.nodes[0](p)
        for n in self.nodes[1:]:
            d = smin(d, n(p), self.k)
        return d

    eval = __call__


class Subtract(Node):
    def __init__(self, a, b, k=0.0):
        self.a, self.b, self.k = a, b, k
        self.lo, self.hi = a.lo, a.hi

    def __call__(self, p):
        return smax(self.a(p), -self.b(p), self.k)

    eval = __call__


# ----------------------------------------------------------------------------- public builders
def slab(outline, z0, z1, edge=0.005, dish=0.0, rect=None):
    return Slab(outline, z0, z1, edge, dish, rect)


def panel(outline, thickness, origin, wrap=0.5, recline=0.0, holes=(), edge=0.004, hole_round=0.004, rim=None,
          rim_r=0.0, rim_k=0.01):
    return Panel(outline, thickness, origin, wrap, recline, holes, edge, hole_round, rim, rim_r, rim_k)


def sweep(path, sections, guides, bend_radius=0.0, bend_segments=8, kind="rect", flip=1.0):
    """Sweep with per-control-point sections and guides; corners are rounded and resampled densely.
    See ``Sweep`` for ``kind`` ("rect" or "L") and the meaning of each section tuple."""
    from .prim import fillet_path

    ctrl = np.asarray(path, float)
    dense = np.asarray(fillet_path(ctrl, bend_radius, bend_segments) if bend_radius > 0 else ctrl, float)
    # resample to ≤ 3 cm segments (sections and guides are interpolated along them)
    pts = [dense[0]]
    for a, b in zip(dense[:-1], dense[1:]):
        k = max(1, int(math.ceil(np.linalg.norm(b - a) / 0.03)))
        pts += [a + (b - a) * (j / k) for j in range(1, k + 1)]
    pts = np.asarray(pts)
    # parameterise control data by arc length and interpolate onto the dense path
    def arc(x):
        s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(x, axis=0), axis=1))])
        return s / s[-1]
    sc, sd = arc(ctrl), arc(pts)
    secs = np.asarray(sections, float)
    sec = np.stack([np.interp(sd, sc, secs[:, j]) for j in range(secs.shape[1])], axis=1)
    gd = np.stack([np.interp(sd, sc, np.asarray(guides, float)[:, j]) for j in range(3)], axis=1)
    return Sweep(pts, sec, gd, kind, flip)


def wall(plan, top, bottom, thickness, base_z=0.0, holes=(), hole_round=0.004, flange=None, recline=0.0,
         recline_y0=0.0, recline_y=0.0, side_lean=0.0, splay=0.0, splay_front=0.0):
    return Wall(plan, top, bottom, thickness, base_z, holes, hole_round, flange, recline, recline_y0, recline_y,
                side_lean, splay, splay_front)


def union(nodes, k=0.0):
    return Union(nodes, k)


def subtract(a, b, k=0.0):
    return Subtract(a, b, k)


# ----------------------------------------------------------------------------- meshing
_CORNERS = np.array([[i, j, k] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
_EDGES = [(a, b) for a in range(8) for b in range(a + 1, 8) if np.abs(_CORNERS[a] - _CORNERS[b]).sum() == 1]


def _hierarchical(node, lo, shape, cell, levels=3):
    """Evaluate the field on the fine grid, refining only cells that can contain the surface.

    Starts on a grid 2**levels coarser; at each level, cells with a corner closer to the surface than the cell
    diagonal are split and their new corners evaluated. Elsewhere values are inherited from the coarser level
    (far from the surface, so their sign is right)."""
    step = 2 ** levels
    cur = node(_grid_points(lo, (shape - 1) // step + 1, cell * step)).reshape((shape - 1) // step + 1)
    offs = np.array([[i, j, k] for i in range(3) for j in range(3) for k in range(3)
                     if (i % 2, j % 2, k % 2) != (0, 0, 0)])
    while step > 1:
        dims = np.array(cur.shape)
        near = np.abs(cur) < 1.0 * step * cell        # ≥ half the cell diagonal (0.87) plus a margin
        cells = near[:-1, :-1, :-1].copy()
        for c in _CORNERS[1:]:
            cells |= near[c[0]:dims[0] - 1 + c[0], c[1]:dims[1] - 1 + c[1], c[2]:dims[2] - 1 + c[2]]
        step //= 2
        ndims = (dims - 1) * 2 + 1
        up = cur[np.ix_(np.arange(ndims[0]) // 2, np.arange(ndims[1]) // 2, np.arange(ndims[2]) // 2)]
        cid = np.argwhere(cells)
        if len(cid):
            pts = (2 * cid[:, None, :] + offs[None]).reshape(-1, 3)
            lin = np.unique(np.ravel_multi_index(pts.T, ndims))
            pts = np.stack(np.unravel_index(lin, ndims), axis=1)
            vals = np.concatenate([node(lo + pts[i:i + 200_000] * (cell * step))
                                   for i in range(0, len(pts), 200_000)])
            up[pts[:, 0], pts[:, 1], pts[:, 2]] = vals
        cur = up
    return cur


def _grid_points(lo, dims, h):
    axes = [lo[i] + h * np.arange(dims[i]) for i in range(3)]
    return np.stack(np.meshgrid(*axes, indexing="ij"), axis=-1).reshape(-1, 3)


def mesh(node: Node, cell: float = 0.005, project: int = 1) -> Mesh:
    """Surface-nets extraction of ``node`` on a grid of ``cell`` metres, vertices projected onto the surface."""
    if cell < 0.003:
        raise ValueError("sdf.mesh: cell must be ≥ 3 mm (runtime budget)")
    levels = 3
    lo = node.lo - 2 * cell
    n = np.ceil((node.hi + 2 * cell - lo) / cell).astype(int)
    shape = (np.ceil(n / 2 ** levels).astype(int)) * 2 ** levels + 1
    f = _hierarchical(node, lo, shape, cell, levels)
    inside = f < 0
    s = shape
    sl = [inside[c[0]:s[0] - 1 + c[0], c[1]:s[1] - 1 + c[1], c[2]:s[2] - 1 + c[2]] for c in _CORNERS]
    anyin, allin = sl[0].copy(), sl[0].copy()
    for x in sl[1:]:
        anyin |= x
        allin &= x
    cells = np.argwhere(anyin & ~allin)
    cvals = np.stack([f[cells[:, 0] + c[0], cells[:, 1] + c[1], cells[:, 2] + c[2]] for c in _CORNERS], axis=1)
    acc = np.zeros((len(cells), 3))
    cnt = np.zeros(len(cells))
    for a, b in _EDGES:
        fa, fb = cvals[:, a], cvals[:, b]
        ch = (fa < 0) != (fb < 0)
        t = np.where(ch, fa / np.where(ch, fa - fb, 1.0), 0.0)
        acc += np.where(ch[:, None], _CORNERS[a] + t[:, None] * (_CORNERS[b] - _CORNERS[a]), 0.0)
        cnt += ch
    verts = lo + (cells + acc / cnt[:, None]) * cell
    cdims = s - 1
    clin = np.ravel_multi_index(cells.T, cdims)            # sorted (argwhere is C-ordered)

    faces = []
    for axis in range(3):
        o1, o2 = [ax for ax in range(3) if ax != axis]
        sl0 = [slice(None)] * 3
        sl1 = [slice(None)] * 3
        sl0[axis] = slice(0, s[axis] - 1)
        sl1[axis] = slice(1, s[axis])
        e = np.argwhere(inside[tuple(sl0)] != inside[tuple(sl1)])
        e = e[(e[:, o1] > 0) & (e[:, o2] > 0) & (e[:, o1] < s[o1] - 1) & (e[:, o2] < s[o2] - 1)]
        if not len(e):
            continue
        quad = []
        for d1, d2 in ((1, 1), (0, 1), (0, 0), (1, 0)):
            c = e.copy()
            c[:, o1] -= d1
            c[:, o2] -= d2
            lin = np.ravel_multi_index(c.T, cdims)
            pos = np.searchsorted(clin, lin)
            pos = np.minimum(pos, len(clin) - 1)
            quad.append(np.where(clin[pos] == lin, pos, -1))
        q = np.stack(quad, axis=1)
        # winding: normal along +axis (axes 0, 2) or −axis (axis 1); it must point from the inside end of the
        # edge to the outside end
        lower_inside = inside[e[:, 0], e[:, 1], e[:, 2]]
        rev = ~lower_inside if axis != 1 else lower_inside
        q[rev] = q[rev][:, ::-1]
        faces.append(q[np.all(q >= 0, axis=1)])
    faces = np.concatenate(faces) if faces else np.zeros((0, 4), dtype=np.int64)

    for _ in range(project):
        # one field evaluation per vertex; the direction comes from the mesh's own area-weighted normals
        fv = verts[faces]
        fn = np.cross(fv[:, 2] - fv[:, 0], fv[:, 3] - fv[:, 1])
        vn = np.zeros_like(verts)
        for k in range(4):
            np.add.at(vn, faces[:, k], fn)
        vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:, None]
        d = node(verts)
        verts = verts - np.clip(d, -cell, cell)[:, None] * vn
    return Mesh(verts, faces)


def partition(m: Mesh, nodes) -> list:
    """Split a mesh's vertices by the node that is closest to each (convex-decomposition collider pieces)."""
    v = m.verts[:: max(1, len(m.verts) // 8000)]           # colliders need the outline, not every vertex
    d = np.stack([n(v) for n in nodes], axis=1)
    owner = np.argmin(d, axis=1)
    return [Mesh(v[owner == i], []) for i in range(len(nodes)) if np.count_nonzero(owner == i) >= 4]
