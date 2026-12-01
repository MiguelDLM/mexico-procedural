# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""México Procedural — Blender extension entry point.

Generation lives in ``core/`` (pure Python + NumPy, no bpy); this package only wires it into Blender.
"""

try:
    import bpy  # noqa: F401
    BLENDER_AVAILABLE = True
except ImportError:
    BLENDER_AVAILABLE = False

if BLENDER_AVAILABLE:
    from . import blender as _blender

    def register():
        _blender.register()

    def unregister():
        _blender.unregister()

else:
    def register():
        pass

    def unregister():
        pass
