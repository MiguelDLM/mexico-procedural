# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared catalogues: render materials and physics materials."""

from __future__ import annotations

import functools
import tomllib
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"


@functools.cache
def materials() -> dict:
    with open(DATA / "materials.toml", "rb") as f:
        return tomllib.load(f)


@functools.cache
def physics_materials() -> dict:
    with open(DATA / "physics_materials.toml", "rb") as f:
        return tomllib.load(f)
