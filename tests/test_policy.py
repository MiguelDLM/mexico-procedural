# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""The recipe policy linter and the restricted executor."""

import pytest

from core import loader, policy

OK = """
import math
from mxp.recipe import Params, Float, Assembly, prim
PARAMS = Params(a=Float(1.0, min=0.5, max=2.0))
def build(p, rng):
    asm = Assembly()
    asm.part("x", prim.box(p.a, 1, 1, center=(0, 0, 0.5)), "plastico_blanco")
    return asm
"""


def test_ok_recipe_passes_and_runs():
    assert policy.check_source(OK) == []
    ns = loader.exec_recipe(OK, "<t>", "t")
    assert "build" in ns


@pytest.mark.parametrize("snippet", [
    "import os",
    "import numpy",
    "from os import path",
    "from mxp.recipe import *",
    "x = open('f')",
    "x = eval('1')",
    "x = (1).__class__",
    "x = getattr(1, 'real')",
    "def g():\n    yield 1",
    "class A:\n    pass",
    "x = [].__len__",
    "def f(m):\n    m.verts.tofile('x')",
    "def f(g):\n    return g.gi_frame",
    "try:\n    pass\nexcept Exception:\n    pass",
    "global x",
    "from . import helpers",
])
def test_forbidden_constructs(snippet):
    src = OK + "\n" + snippet + "\n"
    assert policy.check_source(src), snippet


def test_missing_entry_points():
    assert any("PARAMS" in v.message for v in policy.check_source("def build(p, rng):\n    return 1\n"))


def test_restricted_import_at_runtime():
    # Even if the linter were bypassed, the executor's __import__ refuses other modules.
    from core.recipe_api import safe_builtins
    b = safe_builtins()
    with pytest.raises(ImportError):
        b["__import__"]("os")
    assert "open" not in b and "eval" not in b
