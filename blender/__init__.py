# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Blender integration layer (bpy). Thin: converts core assemblies into Blender data and draws UI."""

from . import library, props, ui


def register():
    library.reload()
    props.register()
    ui.register()


def unregister():
    ui.unregister()
    props.unregister()
