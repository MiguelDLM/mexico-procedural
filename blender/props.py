# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""One PropertyGroup per asset, generated from the recipe's PARAMS and stored on the asset's root object."""

from __future__ import annotations

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty, StringProperty

from . import library

_CLASSES: list = []
_BUSY = {"flag": False}


def prop_name(asset_id: str) -> str:
    return f"mxp_{asset_id}"


def _on_update(self, context):
    if _BUSY["flag"]:
        return
    ob = self.id_data
    if ob is not None and getattr(ob, "mxp_asset", ""):
        from . import build
        build.generate(ob)


def _float(spec):
    kw = dict(name=library.label(spec.label), default=spec.default, min=spec.min, max=spec.max,
              update=_on_update, precision=3)
    if spec.unit == "m":
        kw.update(subtype="DISTANCE", unit="LENGTH")
    elif spec.unit == "deg":
        kw.update(precision=1)
    return FloatProperty(**kw)


def _choice(spec):
    items = []
    for o in spec.options:
        lab = spec.option_labels.get(o)
        items.append((o, library.label(lab) if lab else o, ""))
    return EnumProperty(name=library.label(spec.label), items=items, default=spec.default, update=_on_update)


def make_group(asset):
    ann = {}
    for spec in asset.params:
        if spec.kind == "float":
            ann[spec.name] = _float(spec)
        elif spec.kind == "int":
            ann[spec.name] = IntProperty(name=library.label(spec.label), default=spec.default, min=spec.min,
                                         max=spec.max, update=_on_update)
        elif spec.kind == "bool":
            ann[spec.name] = BoolProperty(name=library.label(spec.label), default=spec.default,
                                          update=_on_update)
        elif spec.kind == "choice":
            ann[spec.name] = _choice(spec)
    ann["seed"] = IntProperty(name=library.label(("Semilla", "Seed")), default=0, min=0, update=_on_update)
    return type(f"MXP_PG_{asset.id}", (bpy.types.PropertyGroup,), {"__annotations__": ann})


def values(ob, asset) -> tuple[dict, int]:
    pg = getattr(ob, prop_name(asset.id))
    return {s.name: getattr(pg, s.name) for s in asset.params}, int(pg.seed)


def set_values(ob, asset, vals: dict):
    pg = getattr(ob, prop_name(asset.id))
    _BUSY["flag"] = True
    try:
        for k, v in vals.items():
            setattr(pg, k, v)
    finally:
        _BUSY["flag"] = False


def register():
    bpy.types.Object.mxp_asset = StringProperty(name="México Procedural asset", default="")
    for asset in library.ASSETS.values():
        cls = make_group(asset)
        bpy.utils.register_class(cls)
        _CLASSES.append(cls)
        setattr(bpy.types.Object, prop_name(asset.id), PointerProperty(type=cls))


def unregister():
    for cls in reversed(_CLASSES):
        name = "mxp_" + cls.__name__[len("MXP_PG_"):]
        if hasattr(bpy.types.Object, name):
            delattr(bpy.types.Object, name)
        bpy.utils.unregister_class(cls)
    _CLASSES.clear()
    if hasattr(bpy.types.Object, "mxp_asset"):
        del bpy.types.Object.mxp_asset
