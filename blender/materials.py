# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Procedural render materials from core/data/materials.toml (Principled BSDF + a small detail layer)."""

from __future__ import annotations

from pathlib import Path

import bpy
import numpy as np

from ..core import textures
from ..core.catalogs import materials as catalogue

PREFIX = "MXP_"


def get(name: str, texture_path: str | None = None) -> bpy.types.Material:
    mat_name = f"{PREFIX}{name}__{Path(texture_path).stem}" if texture_path else PREFIX + name
    mat = bpy.data.materials.get(mat_name)
    if mat is not None:
        return mat
    spec = catalogue()[name]
    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    r, g, b = spec["base_color"]
    bsdf.inputs["Base Color"].default_value = (r, g, b, 1.0)
    bsdf.inputs["Metallic"].default_value = spec.get("metallic", 0.0)
    bsdf.inputs["Roughness"].default_value = spec.get("roughness", 0.5)
    alpha = spec.get("alpha", 1.0)
    if alpha < 1.0 and "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
    emission = spec.get("emission", 0.0)
    if emission > 0.0 and "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (r, g, b, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission
    mat.diffuse_color = (r, g, b, alpha)          # viewport solid colour
    mat.metallic = spec.get("metallic", 0.0)
    mat.roughness = spec.get("roughness", 0.5)
    if texture_path:
        tex = nodes.new("ShaderNodeTexImage")
        tex.location = (-350, 150)
        tex.extension = "EXTEND"
        tex.image = bpy.data.images.load(texture_path, check_existing=True)
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if "texture" in spec and not texture_path:
        _tiled(nt, bsdf, name, spec)
    else:
        _detail(nt, bsdf, spec)
    return mat


def _image(name: str, pixels: np.ndarray, data: bool) -> bpy.types.Image:
    """Packed image from an (H, W, 3) array, so it is saved with the .blend and exported with glTF."""
    img = bpy.data.images.get(name)
    if img is not None:
        return img
    h, w = pixels.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=True)
    if data:
        img.colorspace_settings.name = "Non-Color"
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[..., :3] = pixels
    img.pixels.foreach_set(rgba.ravel())
    img.pack()
    return img


def _tiled(nt, bsdf, name, spec):
    """UV (metres) → true-scale repetition of the material's albedo and normal maps."""
    maps = textures.generate(spec["texture"], spec["base_color"])
    uv = nt.nodes.new("ShaderNodeUVMap")
    uv.uv_map = "UVMap"
    uv.location = (-1100, 0)
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (-900, 0)
    mapping.inputs["Scale"].default_value = (1.0 / maps.tile[0], 1.0 / maps.tile[1], 1.0)
    nt.links.new(uv.outputs["UV"], mapping.inputs["Vector"])
    for kind, pixels, y in (("albedo", maps.albedo, 200), ("normal", maps.normal, -250)):
        node = nt.nodes.new("ShaderNodeTexImage")
        node.location = (-650, y)
        node.image = _image(f"{PREFIX}{name}_{kind}", pixels, data=kind == "normal")
        nt.links.new(mapping.outputs["Vector"], node.inputs["Vector"])
        if kind == "albedo":
            nt.links.new(node.outputs["Color"], bsdf.inputs["Base Color"])
        else:
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.location = (-300, y)
            nt.links.new(node.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])


def _coords(nt):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-900, 0)
    return tc.outputs["Object"]


def _bump(nt, bsdf, height_socket, strength):
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-250, -250)
    bump.inputs["Strength"].default_value = strength
    nt.links.new(height_socket, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def _roughness_noise(nt, bsdf, coords, scale, lo, hi):
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-700, 250)
    noise.inputs["Scale"].default_value = scale
    nt.links.new(coords, noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.location = (-450, 250)
    ramp.inputs["To Min"].default_value = lo
    ramp.inputs["To Max"].default_value = hi
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Value"])
    nt.links.new(ramp.outputs["Result"], bsdf.inputs["Roughness"])


def _detail(nt, bsdf, spec):
    pattern = spec.get("pattern", "none")
    if pattern == "none":
        return
    size = spec.get("scale", 0.01)
    rough = spec.get("roughness", 0.5)
    co = _coords(nt)
    if pattern == "hammered":
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.location = (-600, -250)
        vor.feature = "SMOOTH_F1"
        vor.inputs["Scale"].default_value = 1.0 / size
        nt.links.new(co, vor.inputs["Vector"])
        _bump(nt, bsdf, vor.outputs["Distance"], 0.35)
        _roughness_noise(nt, bsdf, co, 8.0, rough * 0.7, rough * 1.4)
    elif pattern == "brushed":
        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.location = (-750, -250)
        mapping.inputs["Scale"].default_value = (1.0 / size, 1.0 / size, 4.0)
        nt.links.new(co, mapping.inputs["Vector"])
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.location = (-550, -250)
        noise.inputs["Scale"].default_value = 1.0
        nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
        _bump(nt, bsdf, noise.outputs["Fac"], 0.05)
        _roughness_noise(nt, bsdf, co, 20.0, rough * 0.8, rough * 1.2)
    elif pattern in ("moulded", "painted_metal", "vinyl"):
        tex = nt.nodes.new("ShaderNodeTexVoronoi" if pattern == "vinyl" else "ShaderNodeTexNoise")
        tex.location = (-600, -250)
        tex.inputs["Scale"].default_value = 1.0 / size
        nt.links.new(co, tex.inputs["Vector"])
        out = tex.outputs["Distance"] if pattern == "vinyl" else tex.outputs["Fac"]
        _bump(nt, bsdf, out, {"moulded": 0.04, "painted_metal": 0.06, "vinyl": 0.15}[pattern])
        _roughness_noise(nt, bsdf, co, 6.0, rough * 0.8, rough * 1.25)
