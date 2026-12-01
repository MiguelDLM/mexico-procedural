# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""The curated ``mxp.recipe`` module that recipes import.

Recipes never get real modules: ``prim``, ``ops`` and ``shapes`` are namespaces holding only the public
functions, so module globals (NumPy, os…) are not reachable through attribute access.
"""

from __future__ import annotations

import math
import types

from . import ops as _ops
from . import prim as _prim
from . import sdf as _sdf
from . import shapes as _shapes
from .assembly import Assembly, hinge, moulded, slider
from .geometry import Mesh, merge
from .params import Bool, Choice, Float, Int, Params


def _namespace(module, names):
    return types.SimpleNamespace(**{n: getattr(module, n) for n in names})


def V3(x: float = 0.0, y: float = 0.0, z: float = 0.0):
    return (float(x), float(y), float(z))


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def clamp(x: float, lo: float, hi: float) -> float:
    return lo if x < lo else hi if x > hi else x


def smoothstep(e0: float, e1: float, x: float) -> float:
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


PUBLIC = {
    "Params": Params, "Float": Float, "Int": Int, "Bool": Bool, "Choice": Choice,
    "Assembly": Assembly, "Mesh": Mesh, "hinge": hinge, "slider": slider, "moulded": moulded,
    "V3": V3, "lerp": lerp, "clamp": clamp, "smoothstep": smoothstep, "merge": merge,
    "prim": _namespace(_prim, ["box", "extrude", "cylinder", "tube", "lathe", "loft", "sweep", "rod",
                               "fillet_path"]),
    "ops": _namespace(_ops, ["merge", "mirror", "array_linear", "array_radial", "place", "dent", "sag",
                             "wrap_cylinder", "refine", "taper_z"]),
    "sdf": _namespace(_sdf, ["slab", "panel", "sweep", "wall", "union", "subtract", "mesh", "partition"]),
    "shapes": _namespace(_shapes, ["circle", "ellipse", "rect", "rounded_rect", "superellipse", "scale",
                                   "offset", "arc", "ccw", "area"]),
}


def build_modules():
    """Fresh ``mxp`` and ``mxp.recipe`` module objects for one recipe execution."""
    recipe = types.ModuleType("mxp.recipe")
    for k, v in PUBLIC.items():
        setattr(recipe, k, v)
    root = types.ModuleType("mxp")
    root.recipe = recipe
    return root, recipe


SAFE_BUILTIN_NAMES = [
    "abs", "all", "any", "bool", "dict", "divmod", "enumerate", "filter", "float", "frozenset", "int",
    "isinstance", "len", "list", "map", "max", "min", "pow", "range", "reversed", "round", "set", "sorted",
    "str", "sum", "tuple", "zip", "print", "ValueError", "KeyError", "IndexError", "RuntimeError",
    "AssertionError", "Exception", "ZeroDivisionError", "True", "False", "None",
]


def safe_builtins() -> dict:
    import builtins

    root, recipe = build_modules()

    def restricted_import(name, globals=None, locals=None, fromlist=(), level=0):  # noqa: A002
        if level:
            raise ImportError("relative imports are not allowed in recipes")
        if name == "math":
            return math
        if name == "mxp.recipe":
            return recipe if fromlist else root
        if name == "mxp":
            return root
        raise ImportError(f"recipes may only import math and mxp.recipe (got {name!r})")

    b = {n: getattr(builtins, n) for n in SAFE_BUILTIN_NAMES if hasattr(builtins, n)}
    b["__import__"] = restricted_import
    b["__build_class__"] = None
    return b
