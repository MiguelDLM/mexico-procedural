# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Assemblies: the output of a recipe — parts (meshes placed in asset space), sockets and joints."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .geometry import Mesh, euler_matrix


@dataclass
class Joint:
    kind: str                       # hinge | slider | ball | fixed | free
    axis: tuple = (1.0, 0.0, 0.0)   # in the part's local space
    min: float = 0.0                # degrees (hinge) or metres (slider)
    max: float = 0.0


def hinge(axis=(1.0, 0.0, 0.0), min_deg: float = -90.0, max_deg: float = 90.0) -> Joint:
    return Joint("hinge", tuple(float(a) for a in axis), float(min_deg), float(max_deg))


def moulded(voxel: float = 0.003, fillet: float = 0.006, target_tris: int = 5000) -> dict:
    """Mark a part as one moulded shell: the host fuses its overlapping pieces into a single watertight surface
    (voxel union of ``voxel`` metres), rounds the junctions with fillets of roughly ``fillet`` metres and reduces
    it to ``target_tris`` triangles. Colliders still use the individual pieces. With ``voxel=0`` the mesh is
    already one surface (e.g. from ``sdf.mesh``) and the host only reduces it to the budget."""
    return {"voxel": float(voxel), "fillet": float(fillet), "target_tris": int(target_tris)}


def slider(axis=(1.0, 0.0, 0.0), min_m: float = 0.0, max_m: float = 0.1) -> Joint:
    return Joint("slider", tuple(float(a) for a in axis), float(min_m), float(max_m))


@dataclass
class Socket:
    name: str
    location: tuple
    rotation: tuple = (0.0, 0.0, 0.0)   # XYZ Euler, degrees


@dataclass
class Part:
    name: str                        # declared part name (``asa``)
    object_name: str                 # instance name (``asa_01``)
    mesh: Mesh                       # local coordinates, origin = pivot
    material: str
    location: tuple
    rotation: tuple                  # XYZ Euler, degrees
    parent: str | None = None        # object_name of the parent part (None = root/asset)
    instance: int | None = None
    colliders: list = field(default_factory=list)   # local-space meshes, each hulled separately
    joint: Joint | None = None
    materials: dict = field(default_factory=dict)   # optional per-face material overrides {slot: name}
    fuse: dict | None = None                         # see moulded()
    texture: str | None = None                       # optional asset-relative texture path
    uv_bounds: tuple | None = None                   # optional (xmin, xmax, zmin, zmax) for planar -Y UVs

    @property
    def triangle_count(self) -> int:
        n = self.mesh.triangle_count
        return min(n, self.fuse["target_tris"]) if self.fuse else n

    def matrix(self) -> np.ndarray:
        m = np.eye(4)
        m[:3, :3] = euler_matrix(*self.rotation)
        m[:3, 3] = self.location
        return m


class Assembly:
    """Collects parts and sockets produced by ``build()``."""

    def __init__(self):
        self.parts: list[Part] = []
        self.sockets: dict[str, Socket] = {}

    # ---------------------------------------------------------------- sockets
    def socket(self, name: str, at=(0.0, 0.0, 0.0), rot=(0.0, 0.0, 0.0)) -> Socket:
        if not name.startswith("SOCKET_"):
            raise ValueError("socket names must start with SOCKET_")
        if name in self.sockets:
            raise ValueError(f"duplicate socket {name}")
        s = Socket(name, tuple(float(a) for a in at), tuple(float(r) for r in rot))
        self.sockets[name] = s
        return s

    # ------------------------------------------------------------------ parts
    def part(self, name: str, mesh: Mesh, material: str, at=(0.0, 0.0, 0.0), rot=(0.0, 0.0, 0.0),
             instance: int | None = None, parent: str | None = None, colliders=None,
             joint: Joint | None = None, fuse: dict | None = None,
             texture: str | None = None, uv_bounds: tuple | None = None) -> Part:
        """Add a part. ``at`` may be a socket name; ``instance`` (0-based) makes ``name_01``…"""
        if isinstance(at, str):
            s = self.sockets[at]
            loc, base_rot = s.location, s.rotation
            rot = tuple(a + b for a, b in zip(base_rot, rot))
        else:
            loc = tuple(float(a) for a in at)
        obj_name = name if instance is None else f"{name}_{instance + 1:02d}"
        if any(p.object_name == obj_name for p in self.parts):
            raise ValueError(f"duplicate part {obj_name}")
        cols = list(colliders) if colliders else []
        p = Part(name, obj_name, mesh, material, loc, tuple(float(r) for r in rot), parent, instance, cols, joint,
                 fuse=fuse, texture=texture, uv_bounds=uv_bounds)
        self.parts.append(p)
        return p

    # ---------------------------------------------------------------- queries
    def get(self, object_name: str) -> Part:
        for p in self.parts:
            if p.object_name == object_name:
                return p
        raise KeyError(object_name)

    def count(self, name: str) -> int:
        return sum(1 for p in self.parts if p.name == name)

    @property
    def triangle_count(self) -> int:
        return sum(p.triangle_count for p in self.parts)

    @property
    def vertex_count(self) -> int:
        return sum(p.mesh.vertex_count for p in self.parts)

    def world_mesh(self, part: Part) -> Mesh:
        """Part mesh in asset space (parents are placed in asset space too, so no chaining needed)."""
        m = part.matrix()
        return part.mesh.transformed(m[:3, :3], offset=m[:3, 3])

    def bounds(self):
        lo = np.full(3, np.inf)
        hi = np.full(3, -np.inf)
        for p in self.parts:
            b0, b1 = self.world_mesh(p).bounds()
            lo, hi = np.minimum(lo, b0), np.maximum(hi, b1)
        return tuple(float(x) for x in lo), tuple(float(x) for x in hi)
