# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Polygon mesh container and transforms.

A ``Mesh`` holds vertex positions (N×3 float64, metres) and polygon faces (tuples of vertex indices,
counter-clockwise seen from outside). Meshes are immutable by convention: every operation returns a new mesh.
"""

from __future__ import annotations

import hashlib
import math

import numpy as np


def _as_vec3(v) -> np.ndarray:
    a = np.asarray(v, dtype=np.float64).reshape(3)
    return a


def euler_matrix(rx: float = 0.0, ry: float = 0.0, rz: float = 0.0) -> np.ndarray:
    """3×3 rotation for XYZ Euler angles in **degrees** (Blender convention: R = Rz·Ry·Rx)."""
    ax, ay, az = (math.radians(rx), math.radians(ry), math.radians(rz))
    cx, sx, cy, sy, cz, sz = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az)
    mx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    my = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    mz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return mz @ my @ mx


def matrix_euler(m) -> tuple:
    """Inverse of ``euler_matrix``: XYZ Euler angles in degrees of a rotation matrix."""
    s = max(-1.0, min(1.0, -float(m[2][0])))
    if abs(s) > 1.0 - 1e-9:                       # gimbal lock: put the whole twist on X
        rx, ry, rz = math.atan2(-m[1][2], m[1][1]), math.asin(s), 0.0
    else:
        rx = math.atan2(m[2][1], m[2][2])
        ry = math.asin(s)
        rz = math.atan2(m[1][0], m[0][0])
    return tuple(round(math.degrees(a), 9) + 0.0 for a in (rx, ry, rz))


def axis_angle_matrix(axis, angle_deg: float) -> np.ndarray:
    a = _as_vec3(axis)
    a = a / np.linalg.norm(a)
    t = math.radians(angle_deg)
    c, s = math.cos(t), math.sin(t)
    x, y, z = a
    return np.array([
        [c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
        [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
        [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)],
    ])


class Mesh:
    """Polygon mesh. ``verts``: (N,3) float64; ``faces``: list of int tuples."""

    __slots__ = ("verts", "faces")

    def __init__(self, verts, faces):
        v = np.asarray(verts, dtype=np.float64)
        if v.size == 0:
            v = v.reshape(0, 3)
        if v.ndim != 2 or v.shape[1] != 3:
            raise ValueError("verts must be an (N, 3) array")
        self.verts = v
        if isinstance(faces, np.ndarray):
            self.faces = list(map(tuple, faces.astype(np.int64).tolist()))
        else:
            self.faces = [tuple(int(i) for i in f) for f in faces]

    # ------------------------------------------------------------------ info
    @property
    def vertex_count(self) -> int:
        return int(self.verts.shape[0])

    @property
    def triangle_count(self) -> int:
        return int(sum(len(f) - 2 for f in self.faces))

    def bounds(self):
        """((minx, miny, minz), (maxx, maxy, maxz))."""
        if self.vertex_count == 0:
            return (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)
        lo, hi = self.verts.min(axis=0), self.verts.max(axis=0)
        return tuple(float(x) for x in lo), tuple(float(x) for x in hi)

    def size(self):
        lo, hi = self.bounds()
        return tuple(b - a for a, b in zip(lo, hi))

    def signed_volume(self) -> float:
        """Signed volume (m³); positive for closed meshes with outward faces."""
        v = self.verts
        total = 0.0
        for f in self.faces:
            a = v[f[0]]
            for i in range(1, len(f) - 1):
                total += float(np.dot(a, np.cross(v[f[i]], v[f[i + 1]])))
        return total / 6.0

    def volume(self) -> float:
        return abs(self.signed_volume())

    def is_closed(self) -> bool:
        """Every edge is shared by exactly two faces with opposite directions."""
        edges: dict[tuple[int, int], int] = {}
        for f in self.faces:
            n = len(f)
            for i in range(n):
                e = (f[i], f[(i + 1) % n])
                edges[e] = edges.get(e, 0) + 1
        for (a, b), c in edges.items():
            if c != 1 or edges.get((b, a), 0) != 1:
                return False
        return True

    # ------------------------------------------------------------ transforms
    def transformed(self, matrix3=None, offset=(0.0, 0.0, 0.0)) -> Mesh:
        v = self.verts
        if matrix3 is not None:
            m = np.asarray(matrix3, dtype=np.float64)
            v = v @ m.T
            if np.linalg.det(m) < 0:  # mirroring flips orientation
                return Mesh(v + _as_vec3(offset), [tuple(reversed(f)) for f in self.faces])
        return Mesh(v + _as_vec3(offset), self.faces)

    def translated(self, x: float = 0.0, y: float = 0.0, z: float = 0.0) -> Mesh:
        return Mesh(self.verts + np.array([x, y, z], dtype=np.float64), self.faces)

    def rotated(self, rx: float = 0.0, ry: float = 0.0, rz: float = 0.0) -> Mesh:
        """Rotate about the origin by XYZ Euler angles in degrees."""
        return self.transformed(euler_matrix(rx, ry, rz))

    def rotated_axis(self, axis, angle: float, pivot=(0.0, 0.0, 0.0)) -> Mesh:
        p = _as_vec3(pivot)
        m = axis_angle_matrix(axis, angle)
        return Mesh((self.verts - p) @ m.T + p, self.faces)

    def scaled(self, sx: float = 1.0, sy: float | None = None, sz: float | None = None) -> Mesh:
        sy = sx if sy is None else sy
        sz = sx if sz is None else sz
        return self.transformed(np.diag([sx, sy, sz]))

    def flipped(self) -> Mesh:
        return Mesh(self.verts, [tuple(reversed(f)) for f in self.faces])

    def ensure_outward(self) -> Mesh:
        """Flip a closed mesh whose faces point inwards."""
        return self.flipped() if self.signed_volume() < 0 else self

    # ---------------------------------------------------------------- misc
    def vertex_normals(self) -> np.ndarray:
        v = self.verts
        n = np.zeros_like(v)
        for f in self.faces:
            a = v[f[0]]
            fn = np.zeros(3)
            for i in range(1, len(f) - 1):
                fn += np.cross(v[f[i]] - a, v[f[i + 1]] - a)
            for i in f:
                n[i] += fn
        ln = np.linalg.norm(n, axis=1)
        ln[ln == 0] = 1.0
        return n / ln[:, None]

    def triangulated(self) -> Mesh:
        """Triangulate every face; concave polygons (e.g. notched extrude caps) use ear clipping."""
        tris = []
        for f in self.faces:
            if len(f) == 3:
                tris.append(f)
            else:
                tris.extend(_ear_clip(self.verts, f))
        return Mesh(self.verts, tris)

    def triangles(self) -> list[tuple[int, int, int]]:
        """Fan triangulation (faces are convex or near-convex by construction, except extrude caps)."""
        out = []
        for f in self.faces:
            for i in range(1, len(f) - 1):
                out.append((f[0], f[i], f[i + 1]))
        return out

    def __repr__(self) -> str:
        return f"Mesh(verts={self.vertex_count}, faces={len(self.faces)}, tris={self.triangle_count})"


def _ear_clip(verts: np.ndarray, face) -> list[tuple[int, int, int]]:
    pts = verts[list(face)]
    n = np.zeros(3)
    for i in range(len(face)):                     # Newell normal
        a, b = pts[i], pts[(i + 1) % len(face)]
        n += np.array([(a[1] - b[1]) * (a[2] + b[2]), (a[2] - b[2]) * (a[0] + b[0]), (a[0] - b[0]) * (a[1] + b[1])])
    ax = int(np.argmax(np.abs(n)))
    i0, i1 = [(1, 2), (2, 0), (0, 1)][ax]
    p2 = pts[:, [i0, i1]]
    if n[ax] < 0:
        p2 = p2[:, ::-1]                            # make the projected polygon counter-clockwise
    idx = list(range(len(face)))
    out = []

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        m = len(idx)
        for k in range(m):
            ia, ib, ic = idx[k - 1], idx[k], idx[(k + 1) % m]
            a, b, c = p2[ia], p2[ib], p2[ic]
            if cross(a, b, c) <= 1e-14:
                continue
            if any(cross(a, b, p2[j]) >= 0 and cross(b, c, p2[j]) >= 0 and cross(c, a, p2[j]) >= 0
                   for j in idx if j not in (ia, ib, ic)):
                continue
            out.append((face[ia], face[ib], face[ic]))
            idx.pop(k)
            break
        else:                                       # degenerate polygon: fall back to a fan
            break
    for k in range(1, len(idx) - 1):
        out.append((face[idx[0]], face[idx[k]], face[idx[k + 1]]))
    return out


def merge(*meshes: Mesh) -> Mesh:
    """Concatenate meshes into one (no welding)."""
    flat: list[Mesh] = []
    for m in meshes:
        if isinstance(m, (list, tuple)):
            flat.extend(m)
        else:
            flat.append(m)
    verts, faces, base = [], [], 0
    for m in flat:
        verts.append(m.verts)
        faces.extend(tuple(i + base for i in f) for f in m.faces)
        base += m.vertex_count
    if not verts:
        return Mesh(np.zeros((0, 3)), [])
    return Mesh(np.vstack(verts), faces)


def geometry_digest(named_meshes, precision: float = 1e-4) -> str:
    """Stable digest of (name, positions rounded to ``precision`` m, topology) tuples, for golden tests."""
    h = hashlib.blake2b(digest_size=16)
    for name, mesh, matrix in sorted(named_meshes, key=lambda t: t[0]):
        h.update(name.encode())
        q = np.round(np.asarray(mesh.verts) / precision).astype(np.int64)
        h.update(q.tobytes())
        for f in mesh.faces:
            h.update(np.asarray(f, dtype=np.int64).tobytes())
            h.update(b"|")
        h.update(np.round(np.asarray(matrix) / precision).astype(np.int64).tobytes())
    return h.hexdigest()
