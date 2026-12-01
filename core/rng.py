# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Deterministic random streams for recipes (PCG64 seeded from BLAKE2b digests)."""

from __future__ import annotations

import hashlib

import numpy as np


def _seed_from(key: str) -> int:
    return int.from_bytes(hashlib.blake2b(key.encode(), digest_size=8).digest(), "little")


class Rng:
    """Seeded random stream. ``child(name)`` gives an independent, stable sub-stream."""

    __slots__ = ("key", "gen")

    def __init__(self, key: str):
        self.key = key
        self.gen = np.random.Generator(np.random.PCG64(_seed_from(key)))

    @classmethod
    def for_asset(cls, asset_id: str, major_version: int, seed: int) -> Rng:
        return cls(f"{asset_id}|{major_version}|{int(seed)}")

    def child(self, name: str) -> Rng:
        return Rng(f"{self.key}/{name}")

    def random(self) -> float:
        return float(self.gen.random())

    def uniform(self, a: float = 0.0, b: float = 1.0) -> float:
        return float(self.gen.uniform(a, b))

    def normal(self, mean: float = 0.0, sigma: float = 1.0) -> float:
        return float(self.gen.normal(mean, sigma))

    def integers(self, low: int, high: int) -> int:
        """Integer in [low, high] (inclusive)."""
        return int(self.gen.integers(low, high + 1))

    def choice(self, seq):
        return seq[int(self.gen.integers(0, len(seq)))]

    def chance(self, p: float) -> bool:
        return bool(self.gen.random() < p)
