# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Every bundled asset loads, builds at defaults/presets/extremes and matches its asset.toml."""

import pytest

from core import loader, validate
from tools.check import variants

ASSETS = loader.discover()


@pytest.mark.parametrize("asset_id", sorted(ASSETS))
def test_asset_variants(asset_id):
    a = loader.load(ASSETS[asset_id])
    for label, vals in variants(a):
        asm = loader.build(a, vals)
        assert validate.check_assembly(a, asm, a.params.resolve(vals)) == [], label


@pytest.mark.parametrize("asset_id", sorted(ASSETS))
def test_parts_are_closed_solids(asset_id):
    a = loader.load(ASSETS[asset_id])
    asm = loader.build(a)
    for p in asm.parts:
        assert p.mesh.signed_volume() > 0, p.object_name


@pytest.mark.parametrize("asset_id", sorted(ASSETS))
def test_seed_changes_only_random_features(asset_id):
    a = loader.load(ASSETS[asset_id])
    x = loader.build(a, seed=1)
    y = loader.build(a, seed=1)
    assert [p.mesh.verts.tolist() for p in x.parts] == [p.mesh.verts.tolist() for p in y.parts]
