# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Assemblies: the output of a recipe — parts (meshes placed in asset space), sockets and joints."""

from __future__ import annotations

from contextvars import ContextVar
from dataclasses import dataclass, field

import numpy as np

from .geometry import Mesh, euler_matrix, matrix_euler

# Set by ``loader.build`` while a recipe runs: ``(asset_id, preset, params, seed, name) -> (AssetDef, Assembly)``
RESOLVER: ContextVar = ContextVar("mxp_resolver", default=None)


@dataclass
class Joint:
    kind: str  # hinge | slider | ball | fixed | free
    axis: tuple = (1.0, 0.0, 0.0)  # in the part's local space
    min: float = 0.0  # degrees (hinge) or metres (slider)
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
    rotation: tuple = (0.0, 0.0, 0.0)  # XYZ Euler, degrees


@dataclass
class Part:
    name: str  # declared part name (``asa``)
    object_name: str  # instance name (``asa_01``)
    mesh: Mesh  # local coordinates, origin = pivot
    material: str
    location: tuple
    rotation: tuple  # XYZ Euler, degrees
    parent: str | None = None  # object_name of the parent part (None = root/asset)
    instance: int | None = None
    colliders: list = field(default_factory=list)  # local-space meshes, each hulled separately
    joint: Joint | None = None
    materials: dict = field(default_factory=dict)  # optional per-face material overrides {slot: name}
    fuse: dict | None = None  # see moulded()
    texture: str | None = None  # optional asset-relative texture path
    uv_bounds: tuple | None = None  # optional (xmin, xmax, zmin, zmax) for planar -Y UVs
    meta: dict | None = None  # part metadata of a used asset (None = declared here)
    source: object = None  # folder of the used asset (for its textures)
    asset_id: str | None = None  # id of the used asset

    @property
    def triangle_count(self) -> int:
        n = self.mesh.triangle_count
        return min(n, self.fuse["target_tris"]) if self.fuse else n

    def matrix(self) -> np.ndarray:
        m = np.eye(4)
        m[:3, :3] = euler_matrix(*self.rotation)
        m[:3, 3] = self.location
        return m


@dataclass
class Used:
    """Handle returned by ``Assembly.use``: where the used asset ended up, in this asset's space."""

    name: str  # prefix of its object names
    root: str  # object name of its root part
    sockets: dict  # socket name -> location
    lo: tuple
    hi: tuple

    def socket(self, name: str) -> tuple:
        return self.sockets[name]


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
    def part(
        self,
        name: str,
        mesh: Mesh,
        material: str,
        at=(0.0, 0.0, 0.0),
        rot=(0.0, 0.0, 0.0),
        instance: int | None = None,
        parent: str | None = None,
        colliders=None,
        joint: Joint | None = None,
        fuse: dict | None = None,
        texture: str | None = None,
        uv_bounds: tuple | None = None,
    ) -> Part:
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
        p = Part(
            name,
            obj_name,
            mesh,
            material,
            loc,
            tuple(float(r) for r in rot),
            parent,
            instance,
            cols,
            joint,
            fuse=fuse,
            texture=texture,
            uv_bounds=uv_bounds,
        )
        self.parts.append(p)
        return p

    # ------------------------------------------------------------ composition
    def use(
        self,
        asset_id: str,
        name: str | None = None,
        params: dict | None = None,
        preset: str | None = None,
        at=(0.0, 0.0, 0.0),
        rot=(0.0, 0.0, 0.0),
        parent: str | None = None,
        instance: int | None = None,
        seed: int | None = None,
    ) -> Used:
        """Instantiate another asset declared in ``[[uses]]`` as a subtree of this one.

        Its parts keep their own metadata and are named ``<name>.<part>``; its root hangs from ``parent``
        (default: this asset's root). ``preset`` is applied first, then ``params``.
        """
        resolve = RESOLVER.get()
        if resolve is None:
            raise RuntimeError("Assembly.use() only works while the loader is building an asset")
        prefix = name or asset_id
        if instance is not None:
            prefix = f"{prefix}_{instance + 1:02d}"
        if any(p.object_name.startswith(prefix + ".") for p in self.parts):
            raise ValueError(f"duplicate use name {prefix!r}")
        child_def, child = resolve(asset_id, preset, params, seed, prefix)
        if isinstance(at, str):
            s = self.sockets[at]
            at, rot = s.location, tuple(a + b for a, b in zip(s.rotation, rot))
        turn = euler_matrix(*rot)
        offset = np.asarray(at, dtype=np.float64)

        def place(point):
            return tuple(float(x) for x in offset + turn @ np.asarray(point, dtype=np.float64))

        root_name = None
        for p in child.parts:
            meta = dict(p.meta or child_def.part_meta(p.name))
            is_root = p.meta is None and p.name == child_def.root_part
            obj = f"{prefix}.{p.object_name}"
            if is_root:
                root_name, meta["joint"] = obj, "fixed"
            self.parts.append(
                Part(
                    f"{prefix}.{p.name}",
                    obj,
                    p.mesh,
                    p.material,
                    place(p.location),
                    matrix_euler(turn @ euler_matrix(*p.rotation)),
                    None if p.parent is None else f"{prefix}.{p.parent}",
                    p.instance,
                    p.colliders,
                    p.joint,
                    fuse=p.fuse,
                    texture=p.texture,
                    uv_bounds=p.uv_bounds,
                    meta=meta,
                    source=p.source or child_def.path,
                    asset_id=p.asset_id or child_def.id,
                )
            )
        # Parts of the used asset without an explicit parent hang from its root; its root from ``parent``
        for p in self.parts:
            if p.object_name.startswith(prefix + "."):
                if p.object_name == root_name:
                    p.parent = parent
                elif p.parent is None:
                    p.parent = root_name
        mine = [p for p in self.parts if p.object_name.startswith(prefix + ".")]
        bounds = [self.world_mesh(p).bounds() for p in mine]
        lo = np.min([b[0] for b in bounds], axis=0)
        hi = np.max([b[1] for b in bounds], axis=0)
        sockets = {k: place(s.location) for k, s in child.sockets.items()}
        return Used(prefix, root_name, sockets, tuple(map(float, lo)), tuple(map(float, hi)))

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
