# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Headless preview renders (CHK-PREVIEW, local).

    blender -b --factory-startup --python-exit-code 1 -P tools/blender_preview.py -- \
        --out /tmp/previews [--colliders] [asset_id[:preset] ...]

Loads the add-on straight from the repository, generates each asset (default parameters, or a preset with
``id:preset``) and renders a 3/4 view with EEVEE.
"""

from __future__ import annotations

import argparse
import importlib.util
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

REPO = Path(__file__).resolve().parent.parent


def load_addon():
    spec = importlib.util.spec_from_file_location(
        "mexico_procedural", REPO / "__init__.py", submodule_search_locations=[str(REPO)]
    )
    mod = importlib.util.module_from_spec(spec)
    sys.modules["mexico_procedural"] = mod
    spec.loader.exec_module(mod)
    mod.register()
    return mod


def setup_scene(scene):
    for engine in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT", "BLENDER_WORKBENCH"):
        try:
            scene.render.engine = engine
            break
        except TypeError:
            continue
    scene.render.resolution_x = scene.render.resolution_y = 720
    scene.render.film_transparent = False
    scene.view_settings.view_transform = (
        "AgX"
        if "AgX" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items]
        else "Filmic"
    )
    world = bpy.data.worlds.new("mxp_world")
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes["Background"]
    bg.inputs["Strength"].default_value = 0.8
    # Simple sky/ground gradient so metals have something to reflect.
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    ramp.color_ramp.elements[0].position = 0.45
    ramp.color_ramp.elements[0].color = (0.30, 0.29, 0.27, 1)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (0.75, 0.85, 1.0, 1)
    mid = ramp.color_ramp.elements.new(0.5)
    mid.color = (0.9, 0.85, 0.75, 1)
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    scene.world = world
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.5
    sun.data.angle = math.radians(8)
    sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(35))
    scene.collection.objects.link(sun)
    ground = bpy.data.meshes.new("ground")
    s = 20.0
    ground.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
    gob = bpy.data.objects.new("ground", ground)
    gm = bpy.data.materials.new("ground")
    gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.35, 0.33, 0.30, 1)
    gm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
    ground.materials.append(gm)
    scene.collection.objects.link(gob)


def frame_camera(scene, lo, hi, azimuth=-35.0, elevation=22.0):
    lo, hi = Vector(lo), Vector(hi)
    center = (lo + hi) / 2
    radius = (hi - lo).length / 2
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = 50
    scene.collection.objects.link(cam)
    scene.camera = cam
    dist = radius / math.sin(math.radians(17)) * 1.05
    az, el = math.radians(azimuth), math.radians(elevation)
    direction = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    cam.location = center + direction * dist
    cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--colliders", action="store_true")
    ap.add_argument("--gltf", action="store_true", help="also export each asset to .glb (CHK-EXPORT, local)")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--no-ground", action="store_true", help="hide the ground plane (views from below)")
    ap.add_argument("--azimuth", type=float, default=-35.0)
    ap.add_argument("--elevation", type=float, default=22.0)
    ap.add_argument("--set", action="append", default=[], help="param=value overrides")
    ap.add_argument("assets", nargs="*")
    args = ap.parse_args(argv)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    mod = load_addon()
    library = sys.modules["mexico_procedural.blender.library"]
    build = sys.modules["mexico_procedural.blender.build"]
    if library.ERRORS:
        print("LOAD ERRORS:", library.ERRORS)
        sys.exit(1)
    targets = args.assets or sorted(library.ASSETS)
    overrides = {}
    for s in args.set:
        k, v = s.split("=", 1)
        overrides[k] = v  # coerced per asset from the parameter type below

    for target in targets:
        asset_id, _, preset = target.partition(":")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        mod.register() if not hasattr(bpy.types.Object, "mxp_asset") else None
        scene = bpy.context.scene
        setup_scene(scene)
        if args.no_ground:
            bpy.data.objects["ground"].hide_render = True
        asset = library.get(asset_id)
        vals = dict(asset.presets[preset]["params"]) if preset else {}
        for k, v in overrides.items():
            kind = type(asset.params.specs[k]).__name__ if k in asset.params.specs else "Choice"
            vals[k] = {"Int": int, "Float": float, "Bool": lambda x: x in ("True", "true", "1")}.get(kind, str)(v)
        root = build.add_asset(bpy.context, asset_id, vals)
        if args.colliders:
            root["mxp_show_colliders"] = True
            build.generate(root)
        asm = build.loader.build(asset, {**asset.params.defaults(), **vals})
        lo, hi = asm.bounds()
        frame_camera(scene, lo, hi, args.azimuth, args.elevation)
        name = asset_id + (f"__{preset}" if preset else "") + ("__col" if args.colliders else "")
        if args.gltf:
            for ob in bpy.context.scene.objects:
                ob.select_set(False)
            for ob in [root] + list(root.children_recursive):
                ob.hide_viewport = False
                ob.select_set(True)
            bpy.ops.export_scene.gltf(
                filepath=str(out / f"{name}.glb"),
                use_selection=True,
                export_extras=True,
                export_yup=True,
                export_apply=False,
            )
        if not args.no_render:
            scene.render.filepath = str(out / f"{name}.png")
            bpy.ops.render.render(write_still=True)
        print(f"RENDERED {name}: {asm.triangle_count} tris, bounds {lo} {hi}")


if __name__ == "__main__":
    main()
