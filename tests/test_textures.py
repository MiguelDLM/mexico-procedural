# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Procedural textures."""

import numpy as np
import pytest

from core import textures
from core.catalogs import materials

BASE = (0.42, 0.14, 0.08)


@pytest.mark.parametrize("kind", sorted(textures.KINDS))
def test_deterministic_bounded_and_seamless(kind):
    a = textures.generate(kind, BASE, size=128)
    b = textures.generate(kind, BASE, size=128)
    assert np.array_equal(a.albedo, b.albedo) and np.array_equal(a.normal, b.normal)
    for img in (a.albedo, a.normal):
        assert img.shape == (128, 128, 3) and img.min() >= 0.0 and img.max() <= 1.0
        # Wrapping from the last row/column to the first is no rougher than any step inside the image
        for axis in (0, 1):
            steps = np.abs(np.diff(img, axis=axis)).mean(axis=(1 - axis, 2))
            seam = np.abs(img.take(0, axis) - img.take(-1, axis)).mean()
            assert seam <= 1.5 * steps.max() + 1e-6


def test_catalogue_textures_exist():
    for name, spec in materials().items():
        assert spec.get("texture", "concreto") in textures.KINDS, name
