# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Materialise a core Assembly under an asset root empty: part objects, sockets, colliders, metadata."""

from __future__ import annotations

import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix

from ..core import loader, validate
from ..core.geometry import Mesh as CoreMesh
from . import library, materials, props

MAX_HULL_VERTS = 64
SMOOTH_ANGLE = math.radians(35.0)


# ----------------------------------------------------------------------------- helpers
def fast_mesh(mesh: CoreMesh, name: str) -> bpy.types.Mesh:
    """Build a Blender mesh with foreach_set (no Python lists per element)."""
    me = bpy.data.meshes.new(name)
    faces = mesh.faces
    sizes = np.fromiter((len(f) for f in faces), dtype=np.int32, count=len(faces))
    loops = np.fromiter((i for f in faces for i in f), dtype=np.int32, count=int(sizes.sum()))
    starts = np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(np.int32)
    me.vertices.add(mesh.vertex_count)
    me.vertices.foreach_set("co", mesh.verts.astype(np.float32).ravel())
    me.loops.add(len(loops))
    me.loops.foreach_set("vertex_index", loops)
    me.polygons.add(len(faces))
    me.polygons.foreach_set("loop_start", starts)
    me.update(calc_edges=True)
    return me


def to_blender_mesh(mesh: CoreMesh, name: str, material, raw: bool = False,
                    planar_uv_bounds: tuple | None = None) -> bpy.types.Mesh:
    me = fast_mesh(mesh, name)
    if raw:                                  # input to fusion/decimation: UVs and shading are redone after
        return me
    if planar_uv_bounds is not None:
        _planar_front_uvs_bpy(me, planar_uv_bounds)
    else:
        _box_uvs_bpy(me)
    me.shade_smooth()
    if hasattr(me, "set_sharp_from_angle"):
        me.set_sharp_from_angle(angle=SMOOTH_ANGLE)
    me.materials.append(material)
    me.update()
    return me


def _planar_front_uvs_bpy(me: bpy.types.Mesh, bounds: tuple):
    """Planar [0, 1] UVs in X/Z for front-facing (-Y) sign faces."""
    xmin, xmax, zmin, zmax = bounds
    w = max(xmax - xmin, 1e-6)
    h = max(zmax - zmin, 1e-6)
    co = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    lv = np.empty(len(me.loops), dtype=np.int32)
    me.loops.foreach_get("vertex_index", lv)
    p = co[lv]
    u = np.clip((p[:, 0] - xmin) / w, 0.005, 0.995)
    v = np.clip((p[:, 2] - zmin) / h, 0.005, 0.995)
    uv = me.uv_layers.new(name="UVMap") if not me.uv_layers else me.uv_layers[0]
    uv.data.foreach_set("uv", np.stack([u, v], axis=1).astype(np.float32).ravel())


def _box_uvs_bpy(me: bpy.types.Mesh):
    """Box-projection UVs (metres) for a Blender mesh, e.g. after voxel fusion."""
    n_loops = len(me.loops)
    co = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    lv = np.empty(n_loops, dtype=np.int32)
    me.loops.foreach_get("vertex_index", lv)
    pn = np.empty(len(me.polygons) * 3, dtype=np.float32)
    me.polygons.foreach_get("normal", pn)
    pn = pn.reshape(-1, 3)
    ls = np.empty(len(me.polygons), dtype=np.int32)
    me.polygons.foreach_get("loop_start", ls)
    lt = np.empty(len(me.polygons), dtype=np.int32)
    me.polygons.foreach_get("loop_total", lt)
    axis = np.repeat(np.argmax(np.abs(pn), axis=1), lt)
    p = co[lv]
    a = np.choose(axis, [p[:, 1], p[:, 0], p[:, 0]])
    b = np.choose(axis, [p[:, 2], p[:, 2], p[:, 1]])
    uv = me.uv_layers.new(name="UVMap") if not me.uv_layers else me.uv_layers[0]
    uv.data.foreach_set("uv", np.stack([a, b], axis=1).astype(np.float32).ravel())


def fuse_mesh(raw: bpy.types.Mesh, fuse: dict, name: str, material) -> bpy.types.Mesh:
    """One moulded shell: voxel union → volume-preserving smoothing (fillets) → decimation to the budget."""
    tmp = bpy.data.objects.new("_mxp_fuse_tmp", raw)
    bpy.context.scene.collection.objects.link(tmp)
    try:
        if fuse["voxel"] > 0:                       # pieces → one surface (voxel union + fillets)
            rm = tmp.modifiers.new("remesh", "REMESH")
            rm.mode = "VOXEL"
            rm.voxel_size = fuse["voxel"]
            rm.adaptivity = 0.0
            sm = tmp.modifiers.new("fillet", "LAPLACIANSMOOTH")
            sm.lambda_factor = 0.5
            sm.iterations = max(1, round(2.0 * fuse["fillet"] / fuse["voxel"]))
            sm.use_volume_preserve = True
            sm.use_normalized = True
        raw.shade_smooth()
        dg = bpy.context.evaluated_depsgraph_get()
        tris = sum(len(pl.vertices) - 2 for pl in tmp.evaluated_get(dg).data.polygons)
        if tris > fuse["target_tris"]:
            dec = tmp.modifiers.new("budget", "DECIMATE")
            dec.decimate_type = "COLLAPSE"
            dec.ratio = fuse["target_tris"] / tris
        # face-area weighted normals keep large, decimated faces flat-looking (no shading smudges)
        wn = tmp.modifiers.new("normals", "WEIGHTED_NORMAL")
        wn.weight = 50
        wn.keep_sharp = True
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg), depsgraph=dg)
    finally:
        bpy.data.objects.remove(tmp, do_unlink=True)
        bpy.data.meshes.remove(raw)
    me.name = name
    me.materials.clear()
    me.materials.append(material)
    _box_uvs_bpy(me)
    return me


def to_matrix(m4) -> Matrix:
    return Matrix([list(row) for row in np.asarray(m4)])


def find_root(ob):
    while ob is not None:
        if getattr(ob, "mxp_asset", ""):
            return ob
        ob = ob.parent
    return None


def clear_children(root):
    meshes = set()
    for child in list(root.children_recursive):
        if child.type == "MESH" and child.data is not None:
            meshes.add(child.data)
        bpy.data.objects.remove(child, do_unlink=True)
    for me in meshes:
        if me.users == 0:
            bpy.data.meshes.remove(me)


# ----------------------------------------------------------------------------- colliders
def _hull(points: np.ndarray, name: str) -> bpy.types.Mesh:
    pts = np.asarray(points, dtype=np.float64)
    if len(pts) > 3000:                       # dense pieces (e.g. from sdf.partition): thin out first
        pts = np.unique(np.round(pts / 0.004) * 0.004, axis=0)
    cell = 0.0
    while True:
        q = pts if cell == 0.0 else np.unique(np.round(pts / cell) * cell, axis=0)
        bm = bmesh.new()
        for p in q:
            bm.verts.new(p)
        res = bmesh.ops.convex_hull(bm, input=bm.verts)
        for g in res.get("geom_interior", []) + res.get("geom_unused", []):
            if isinstance(g, bmesh.types.BMVert) and g.is_valid:
                bm.verts.remove(g)
        if len(bm.verts) <= MAX_HULL_VERTS or cell > 0.1:
            break
        bm.free()
        cell = 0.004 if cell == 0.0 else cell * 1.6
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


def _box(mesh: CoreMesh, name: str):
    lo, hi = mesh.bounds()
    pts = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    return _hull(pts, name)


def _cylinder(mesh: CoreMesh, name: str, sides: int = 12):
    v = mesh.verts
    r = float(np.max(np.linalg.norm(v[:, :2], axis=1)))
    z0, z1 = float(v[:, 2].min()), float(v[:, 2].max())
    r /= math.cos(math.pi / sides)   # circumscribed polygon so it encloses the round surface
    ring = [(r * math.cos(2 * math.pi * i / sides), r * math.sin(2 * math.pi * i / sides)) for i in range(sides)]
    pts = np.array([(x, y, z) for x, y in ring for z in (z0, z1)])
    return _hull(pts, name)


def _sphere(mesh: CoreMesh, name: str):
    lo, hi = mesh.bounds()
    c = (np.array(lo) + np.array(hi)) / 2
    r = float(np.max(np.linalg.norm(mesh.verts - c, axis=1)))
    pts = [c + r * np.array([math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)])
           for a in np.linspace(0, 2 * math.pi, 10, endpoint=False) for b in np.linspace(-1.2, 1.2, 5)]
    pts += [c + (0, 0, r), c - (0, 0, r)]
    return _hull(np.array(pts), name)


def collider_meshes(part, shape: str, base: str):
    """List of (shape_tag, bpy mesh) in the part's local space."""
    if shape == "none":
        return []
    if shape == "convex_decomposition":
        pieces = part.colliders or [part.mesh]
        return [("CNV", _hull(p.verts, f"{base}_{i}")) for i, p in enumerate(pieces)]
    if part.colliders and shape == "convex":
        return [("CNV", _hull(np.vstack([p.verts for p in part.colliders]), base))]
    if shape == "box":
        return [("BOX", _box(part.mesh, base))]
    if shape == "cylinder":
        return [("CYL", _cylinder(part.mesh, base))]
    if shape == "sphere":
        return [("SPH", _sphere(part.mesh, base))]
    if shape == "mesh":
        me = bpy.data.meshes.new(base)
        me.from_pydata(part.mesh.verts.tolist(), [], [list(f) for f in part.mesh.faces])
        return [("MSH", me)]
    return [("CNV", _hull(part.mesh.verts, base))]          # convex, capsule (approximated)


# ----------------------------------------------------------------------------- main
def generate(root, values: dict | None = None, seed: int | None = None):
    """(Re)build the asset whose root empty is ``root``. Returns the Assembly."""
    asset = library.get(root.mxp_asset)
    vals, sd = props.values(root, asset)
    if values:
        vals.update(values)
    if seed is not None:
        sd = seed
    asm = loader.build(asset, vals, sd)
    resolved = asset.params.resolve(vals)

    clear_children(root)
    coll = root.users_collection[0] if root.users_collection else bpy.context.scene.collection
    root_name = asset.root_part
    objs, meshes = {}, {}
    prefix = asset.id

    for part in asm.parts:
        tex_path = str((part.source or asset.path) / part.texture) if part.texture else None
        key = (id(part.mesh), tex_path, part.material)
        if key not in meshes:
            mat = materials.get(part.material, tex_path)
            uv_bounds = part.uv_bounds
            if uv_bounds is None and tex_path is not None:
                lo, hi = part.mesh.bounds()
                uv_bounds = (lo[0], hi[0], lo[2], hi[2])
            if part.fuse:
                raw = to_blender_mesh(part.mesh, f"{prefix}.{part.name}", mat, raw=True)
                meshes[key] = fuse_mesh(raw, part.fuse, f"{prefix}.{part.name}", mat)
            else:
                meshes[key] = to_blender_mesh(part.mesh, f"{prefix}.{part.name}", mat, planar_uv_bounds=uv_bounds)
        ob = bpy.data.objects.new(f"{prefix}.{part.object_name}", meshes[key])
        coll.objects.link(ob)
        objs[part.object_name] = ob

    asset_space = {}
    for part in asm.parts:
        asset_space[part.object_name] = part.matrix()

    for part in asm.parts:
        ob = objs[part.object_name]
        if part.name == root_name:
            parent, parent_m = root, np.eye(4)
        else:
            pname = part.parent or root_name
            parent, parent_m = objs[pname], asset_space[pname]
        ob.parent = parent
        ob.matrix_parent_inverse = Matrix.Identity(4)
        ob.matrix_basis = to_matrix(np.linalg.inv(parent_m) @ part.matrix())

        pm = part.meta or asset.part_meta(part.name)
        ob["mxp_asset"] = asset.id
        if part.asset_id:
            ob["mxp_used_asset"] = part.asset_id
        ob["mxp_asset_version"] = asset.meta["version"]
        ob["mxp_part"] = part.name
        ob["mxp_role"] = pm["role"]
        ob["mxp_physics_material"] = pm["physics_material"]
        ob["mxp_mass_kg"] = round(validate.part_mass(asset, asm, part.object_name), 3)
        ob["mxp_collision"] = pm["collision"]
        ob["mxp_detachable"] = bool(pm["detachable"])
        if "break_impulse" in pm:
            ob["mxp_break_impulse"] = float(pm["break_impulse"])
        ob["mxp_joint"] = pm["joint"]
        if part.joint is not None:
            ob["mxp_joint_axis"] = list(part.joint.axis)
            ob["mxp_joint_limits"] = [part.joint.min, part.joint.max]
            if part.joint.kind == "hinge" and part.joint.axis == (1.0, 0.0, 0.0):
                c = ob.constraints.new("LIMIT_ROTATION")
                c.name = "mxp_hinge"
                c.use_limit_x = True
                c.min_x, c.max_x = math.radians(part.joint.min), math.radians(part.joint.max)
                c.use_limit_y = c.use_limit_z = True
                c.min_y = c.max_y = part.rotation[1] * math.pi / 180.0
                c.min_z = c.max_z = part.rotation[2] * math.pi / 180.0
                c.owner_space = "LOCAL"

        for k, (tag, me) in enumerate(collider_meshes(part, pm["collision"], f"{prefix}.{part.object_name}.COL")):
            col = bpy.data.objects.new(f"{prefix}.{part.object_name}.COL_{tag}_{k + 1:02d}", me)
            coll.objects.link(col)
            col.parent = ob
            col.matrix_parent_inverse = Matrix.Identity(4)
            col.display_type = "WIRE"
            col.hide_render = True
            col.hide_viewport = not root.get("mxp_show_colliders", False)
            col["mxp_collider"] = tag

    root_m = asset_space[root_name]
    for s in asm.sockets.values():
        e = bpy.data.objects.new(s.name, None)
        e.empty_display_type = "ARROWS"
        e.empty_display_size = 0.05
        coll.objects.link(e)
        e.parent = objs[root_name]
        e.matrix_parent_inverse = Matrix.Identity(4)
        from ..core.geometry import euler_matrix
        sm = np.eye(4)
        sm[:3, :3] = euler_matrix(*s.rotation)
        sm[:3, 3] = s.location
        e.matrix_basis = to_matrix(np.linalg.inv(root_m) @ sm)
        e["mxp_socket"] = s.name

    root["mxp_triangles"] = sum(sum(len(pl.vertices) - 2 for pl in objs[p.object_name].data.polygons)
                                for p in asm.parts)
    root["mxp_params"] = str(resolved.as_dict())
    root["mxp_seed"] = sd
    return asm


def add_asset(context, asset_id: str, values: dict | None = None):
    asset = library.get(asset_id)
    root = bpy.data.objects.new(asset_id, None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.25
    context.collection.objects.link(root)
    root.location = context.scene.cursor.location
    root.mxp_asset = asset_id
    if values:
        props.set_values(root, asset, values)
    generate(root)
    return root
