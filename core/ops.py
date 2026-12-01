# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Mesh operations available to recipes."""

from __future__ import annotations

import math

import numpy as np

from .geometry import Mesh, euler_matrix, merge  # noqa: F401  (merge re-exported)


def mirror(mesh: Mesh, axis: str = "x", keep_original: bool = True) -> Mesh:
    """Mirror across the plane through the origin normal to ``axis``."""
    i = "xyz".index(axis)
    s = [1.0, 1.0, 1.0]
    s[i] = -1.0
    m = mesh.transformed(np.diag(s))
    return merge(mesh, m) if keep_original else m


def array_linear(mesh: Mesh, count: int, step=(1.0, 0.0, 0.0)) -> Mesh:
    sx, sy, sz = step
    return merge(*[mesh.translated(sx * i, sy * i, sz * i) for i in range(max(1, int(count)))])


def array_radial(mesh: Mesh, count: int, start_deg: float = 0.0, total_deg: float = 360.0) -> Mesh:
    """Copies rotated about +Z through the origin."""
    c = max(1, int(count))
    full = abs(total_deg - 360.0) < 1e-6
    step = total_deg / (c if full else max(1, c - 1))
    return merge(*[mesh.rotated(rz=start_deg + step * i) for i in range(c)])


def place(mesh: Mesh, at=(0.0, 0.0, 0.0), rot=(0.0, 0.0, 0.0)) -> Mesh:
    """Rotate (XYZ Euler, degrees) then translate."""
    return mesh.transformed(euler_matrix(*rot), offset=at)


def dent(mesh: Mesh, rng, count: int = 3, depth: float = 0.005, radius: float = 0.05,
         mode: str = "radial") -> Mesh:
    """Smooth Gaussian dents at random vertices.

    ``mode="radial"`` pushes towards the Z axis (both skins of a thin wall move together, so walls never
    self-intersect — use it for lathed objects); ``mode="normal"`` pushes inwards along vertex normals
    (solid objects only).
    """
    if count <= 0 or depth <= 0 or mesh.vertex_count == 0:
        return mesh
    v = mesh.verts.copy()
    if mode == "radial":
        d = v.copy()
        d[:, 2] = 0.0
        ln = np.linalg.norm(d, axis=1)
        ln[ln < 1e-9] = 1.0
        direction = d / ln[:, None]
    else:
        direction = mesh.vertex_normals()
    for _ in range(int(count)):
        c = v[rng.integers(0, mesh.vertex_count - 1)]
        dist = np.linalg.norm(v - c, axis=1)
        w = np.exp(-(dist / radius) ** 2) * depth * rng.uniform(0.5, 1.0)
        v -= direction * w[:, None]
    return Mesh(v, mesh.faces)


def refine(mesh: Mesh, max_edge: float) -> Mesh:
    """Triangulate, then split only triangles with an edge longer than ``max_edge`` (red-green refinement:
    neighbours are bisected conformingly, so a closed mesh stays closed). Use before bending large faces."""
    m = mesh.triangulated()
    verts = m.verts.tolist()
    tris = [tuple(t) for t in m.faces]
    l2max = max_edge * max_edge

    def key(i, j):
        return (i, j) if i < j else (j, i)

    for _ in range(16):
        arr = np.asarray(verts)
        t = np.asarray(tris)
        e = arr[t[:, [1, 2, 0]]] - arr[t]
        red = (e * e).sum(axis=2).max(axis=1) > l2max
        if not red.any():
            break
        mid = {}
        for a, b, c in t[red].tolist():
            for k in (key(a, b), key(b, c), key(c, a)):
                if k not in mid:
                    mid[k] = len(verts)
                    verts.append(((arr[k[0]] + arr[k[1]]) / 2).tolist())
        new = []
        for a, b, c in tris:
            ab, bc, ca = mid.get(key(a, b)), mid.get(key(b, c)), mid.get(key(c, a))
            n = (ab is not None) + (bc is not None) + (ca is not None)
            if n == 0:
                new.append((a, b, c))
            elif n == 3:
                new += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
            elif n == 1:
                if ab is not None:
                    new += [(a, ab, c), (ab, b, c)]
                elif bc is not None:
                    new += [(b, bc, a), (bc, c, a)]
                else:
                    new += [(c, ca, b), (ca, a, b)]
            else:
                if ca is None:      # ab, bc split
                    new += [(ab, b, bc), (a, ab, bc), (a, bc, c)]
                elif ab is None:    # bc, ca split
                    new += [(bc, c, ca), (b, bc, ca), (b, ca, a)]
                else:               # ca, ab split
                    new += [(ca, a, ab), (c, ca, ab), (c, ab, b)]
        tris = new
    return Mesh(np.asarray(verts), tris)


def wrap_cylinder(mesh: Mesh, radius: float, max_edge: float = 0.02) -> Mesh:
    """Bend a panel lying in the XZ plane (thickness along Y) around a vertical axis at y = -radius.

    x is treated as arc length, so the panel keeps its width; edges curve towards −y (concave towards the
    front). The panel is first refined so that no edge is longer than ``max_edge`` — large flat faces would
    otherwise stay flat and crease. Used for chair backrests, curved signs and shop-front canopies.
    """
    mesh = refine(mesh, max_edge)
    v = mesh.verts.copy()
    th = v[:, 0] / radius
    r = radius + v[:, 1]
    v[:, 0] = r * np.sin(th)
    v[:, 1] = r * np.cos(th) - radius
    return Mesh(v, mesh.faces)


def sag(mesh: Mesh, amount: float, length: float, axis: str = "x") -> Mesh:
    """Parabolic sag along ``axis`` (centred, span ``length``) — canvas, long shelves."""
    i = "xyz".index(axis)
    v = mesh.verts.copy()
    u = np.clip(v[:, i] / (length / 2), -1.0, 1.0)
    v[:, 2] -= amount * (1 - u * u)
    return Mesh(v, mesh.faces)


def taper_z(mesh: Mesh, bottom: float, top: float) -> Mesh:
    """Scale XY linearly with height between the mesh's min and max Z."""
    v = mesh.verts.copy()
    z0, z1 = v[:, 2].min(), v[:, 2].max()
    t = (v[:, 2] - z0) / ((z1 - z0) or 1.0)
    s = bottom + (top - bottom) * t
    v[:, 0] *= s
    v[:, 1] *= s
    return Mesh(v, mesh.faces)


def radians(deg: float) -> float:
    return math.radians(deg)
