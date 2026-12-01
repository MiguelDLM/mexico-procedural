# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Operators, Add-menu entries and the sidebar panel."""

from __future__ import annotations

import bpy
from bpy.props import StringProperty

from . import build, library, props


class MXP_OT_add_asset(bpy.types.Operator):
    bl_idname = "mxp.add_asset"
    bl_label = "Add México Procedural asset"
    bl_options = {"REGISTER", "UNDO"}

    asset_id: StringProperty()

    @classmethod
    def description(cls, context, properties):
        a = library.ASSETS.get(properties.asset_id)
        return a.meta["description"][library.lang()] if a else ""

    def execute(self, context):
        if self.asset_id not in library.ASSETS:
            self.report({"ERROR"}, f"Unknown asset {self.asset_id}")
            return {"CANCELLED"}
        if context.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
        root = build.add_asset(context, self.asset_id)
        for ob in context.selected_objects:
            ob.select_set(False)
        root.select_set(True)
        context.view_layer.objects.active = root
        return {"FINISHED"}


class MXP_OT_regenerate(bpy.types.Operator):
    bl_idname = "mxp.regenerate"
    bl_label = "Regenerate"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        root = build.find_root(context.active_object)
        if root is None:
            return {"CANCELLED"}
        build.generate(root)
        return {"FINISHED"}


class MXP_OT_apply_preset(bpy.types.Operator):
    bl_idname = "mxp.apply_preset"
    bl_label = "Apply preset"
    bl_options = {"REGISTER", "UNDO"}

    preset: StringProperty()

    def execute(self, context):
        root = build.find_root(context.active_object)
        if root is None:
            return {"CANCELLED"}
        asset = library.get(root.mxp_asset)
        vals = asset.params.defaults()
        vals.update(asset.presets[self.preset].get("params", {}))
        props.set_values(root, asset, vals)
        build.generate(root)
        return {"FINISHED"}


class MXP_OT_toggle_colliders(bpy.types.Operator):
    bl_idname = "mxp.toggle_colliders"
    bl_label = "Show/hide colliders"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        root = build.find_root(context.active_object)
        if root is None:
            return {"CANCELLED"}
        show = not root.get("mxp_show_colliders", False)
        root["mxp_show_colliders"] = show
        for ob in root.children_recursive:
            if "mxp_collider" in ob:
                ob.hide_viewport = not show
        return {"FINISHED"}


class MXP_MT_add(bpy.types.Menu):
    bl_idname = "MXP_MT_add"
    bl_label = "México Procedural"

    def draw(self, context):
        layout = self.layout
        for cat, assets in library.by_category().items():
            layout.label(text=library.label(library.CATEGORY_LABELS.get(cat, (cat, cat))))
            for a in assets:
                op = layout.operator(MXP_OT_add_asset.bl_idname, text=a.name(library.lang()))
                op.asset_id = a.id
            layout.separator()


class MXP_PT_panel(bpy.types.Panel):
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "México"
    bl_label = "México Procedural"

    def draw(self, context):
        layout = self.layout
        root = build.find_root(context.active_object)
        if root is None:
            layout.label(text=library.label(("Selecciona un asset o agrega uno:", "Select an asset or add one:")))
            layout.menu(MXP_MT_add.bl_idname, icon="ADD")
            if library.ERRORS:
                box = layout.box()
                for k, v in library.ERRORS.items():
                    box.label(text=f"{k}: {v.splitlines()[0]}", icon="ERROR")
            return
        asset = library.ASSETS.get(root.mxp_asset)
        if asset is None:
            layout.label(text=f"Missing asset {root.mxp_asset}", icon="ERROR")
            return
        layout.label(text=f"{asset.name(library.lang())}  v{asset.meta['version']}", icon="OBJECT_DATA")
        pg = getattr(root, props.prop_name(asset.id))
        col = layout.column(align=True)
        for spec in asset.params:
            col.prop(pg, spec.name)
        layout.prop(pg, "seed")
        if asset.presets:
            box = layout.box()
            box.label(text=library.label(("Presets", "Presets")))
            flow = box.grid_flow(columns=2, align=True)
            for key, pr in asset.presets.items():
                name = pr.get("preset", {}).get("name", {})
                op = flow.operator(MXP_OT_apply_preset.bl_idname, text=library.label(name) if name else key)
                op.preset = key
        row = layout.row(align=True)
        row.operator(MXP_OT_regenerate.bl_idname, icon="FILE_REFRESH")
        row.operator(MXP_OT_toggle_colliders.bl_idname, text="", icon="MOD_PHYSICS")
        layout.label(text=f"{root.get('mxp_triangles', 0)} tris")


def menu_func(self, context):
    self.layout.menu(MXP_MT_add.bl_idname, icon="WORLD")


CLASSES = (MXP_OT_add_asset, MXP_OT_regenerate, MXP_OT_apply_preset, MXP_OT_toggle_colliders, MXP_MT_add,
           MXP_PT_panel)


def register():
    for c in CLASSES:
        bpy.utils.register_class(c)
    bpy.types.VIEW3D_MT_add.append(menu_func)


def unregister():
    bpy.types.VIEW3D_MT_add.remove(menu_func)
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)
