# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Composition through [[uses]]."""

import numpy as np
import pytest

from core import compose, loader, validate
from core.geometry import euler_matrix, matrix_euler

CHILD = """
from mxp.recipe import Assembly, Float, Params, prim

PARAMS = Params(lado=Float(1.0, min=0.5, max=2.0))


def build(p, rng):
    asm = Assembly()
    asm.part("caja", prim.box(p.lado, 0.2, 0.2, center=(0.0, 0.0, 0.1)), "concreto_aparente")
    asm.part("tapa", prim.box(0.1, 0.1, 0.1), "concreto_aparente", at=(0.5, 0.0, 0.25))
    asm.socket("SOCKET_fin", (0.5, 0.0, 0.0))
    return asm
"""

PARENT = """
from mxp.recipe import Assembly, Params, prim

PARAMS = Params()


def build(p, rng):
    asm = Assembly()
    asm.part("piso", prim.box(1.0, 1.0, 0.1, center=(0.0, 0.0, 0.05)), "concreto_aparente")
    used = asm.use("hijo", name="h", params={"lado": 2.0}, at=(0.0, 0.0, 1.0), rot=(0.0, 0.0, 90.0))
    asm.socket("SOCKET_copia", used.socket("SOCKET_fin"))
    return asm
"""


def package(root, asset_id, recipe, parts, uses=""):
    folder = root / "vivienda" / asset_id
    folder.mkdir(parents=True)
    body = "".join(
        f'[[parts]]\nname = "{n}"\nrole = "body"\ncollision = "box"\nphysics_material = "concreto"\n'
        f'mass = "derived"\njoint = "{j}"\ndetachable = false\n'
        for n, j in parts
    )
    sockets = "SOCKET_fin" if asset_id == "hijo" else "SOCKET_copia"
    (folder / "asset.toml").write_text(
        f'id = "{asset_id}"\ncategory = "vivienda"\nversion = "0.2.1"\n[name]\nes = "x"\nen = "x"\n'
        f'[budget]\nlod0 = 1000\n{body}[[sockets]]\nname = "{sockets}"\npurpose = "t"\n{uses}'
    )
    (folder / "recipe.py").write_text(recipe)
    return folder


def family(tmp_path, spec="^0.2", recipe=PARENT):
    package(tmp_path, "hijo", CHILD, [("caja", "root"), ("tapa", "fixed")])
    uses = f'[[uses]]\nid = "hijo"\nversion = "{spec}"\n' if spec else ""
    return loader.load(package(tmp_path, "padre", recipe, [("piso", "root")], uses))


def test_used_parts_are_placed_renamed_and_keep_metadata(tmp_path):
    parent = family(tmp_path)
    asm = loader.build(parent)
    assert validate.check_assembly(parent, asm, parent.params.resolve()) == []
    root, lid = asm.get("h.caja"), asm.get("h.tapa")
    assert root.parent is None and lid.parent == "h.caja"
    assert root.meta["joint"] == "fixed" and root.asset_id == "hijo"
    assert np.allclose(lid.location, (0.0, 0.5, 1.25))
    assert np.allclose(asm.sockets["SOCKET_copia"].location, (0.0, 0.5, 1.0))
    assert np.allclose(asm.world_mesh(root).size(), (0.2, 2.0, 0.2))
    assert validate.part_mass(parent, asm, "h.caja") == pytest.approx(2.0 * 0.04 * 2400)


def test_undeclared_and_incompatible_uses_fail(tmp_path):
    with pytest.raises(compose.UsesError, match="not declared"):
        loader.build(family(tmp_path / "a", spec=None))
    with pytest.raises(compose.UsesError, match="needs hijo"):
        loader.build(family(tmp_path / "b", spec="^0.3"))


def test_cycle_is_rejected(tmp_path):
    recipe = PARENT.replace('asm.use("hijo", name="h", params={"lado": 2.0},', 'asm.use("padre", name="h",')
    folder = package(tmp_path, "padre", recipe, [("piso", "root")], '[[uses]]\nid = "padre"\nversion = "0.2"\n')
    with pytest.raises(compose.UsesError, match="cycle"):
        loader.build(loader.load(folder))
    assert any(
        "cycle" in e for e in compose.check_graph({"a": {"version": "1.0.0", "uses": [{"id": "a", "version": "1"}]}})
    )


@pytest.mark.parametrize(
    ("version", "spec", "ok"),
    [
        ("0.2.1", "^0.2", True),
        ("0.3.0", "^0.2", False),
        ("1.4.0", "^1.2", True),
        ("2.0.0", "^1.2", False),
        ("1.2.9", "~1.2.3", True),
        ("1.3.0", "~1.2.3", False),
        ("1.2.0", "1.2", True),
        ("0.0.4", "^0.0.3", False),
    ],
)
def test_version_ranges(version, spec, ok):
    assert compose.satisfies(version, spec) is ok


@pytest.mark.parametrize("angles", [(0, 0, 0), (10, 20, 30), (-95, 5, 170), (30, 90, 0), (0, -90, 45)])
def test_euler_round_trip(angles):
    m = euler_matrix(*angles)
    assert np.allclose(euler_matrix(*matrix_euler(m)), m, atol=1e-7)
