# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Procedural, seamlessly tiling PBR textures (pure NumPy, deterministic).

Each kind covers a fixed real-world tile (metres) so box-projected UVs in metres map them at true scale. Images
are returned bottom row first (v up, as Blender and the UVs expect): ``albedo`` is sRGB-encoded and tinted so
its surfaces keep the catalogue's linear ``base_color``; ``normal`` is an OpenGL-style tangent-space map.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

import numpy as np

SIZE = 512
MORTAR = (0.36, 0.34, 0.31)  # linear RGB of cement-sand joints


@dataclass(frozen=True)
class TextureSet:
    albedo: np.ndarray  # (H, W, 3) float32 in [0, 1], sRGB
    normal: np.ndarray  # (H, W, 3) float32 in [0, 1]
    tile: tuple  # (width_m, height_m) covered by one repetition


def _generator(key: str) -> np.random.Generator:
    seed = int.from_bytes(hashlib.blake2b(key.encode(), digest_size=8).digest(), "little")
    return np.random.Generator(np.random.PCG64(seed))


def value_noise(size: int, cells_x: int, cells_y: int, gen) -> np.ndarray:
    """Periodic value noise in [0, 1] on a ``size`` × ``size`` image."""
    grid = gen.random((cells_y, cells_x))

    def axis(cells):
        t = np.arange(size) * cells / size
        i = t.astype(int)
        f = t - i
        return i % cells, (i + 1) % cells, f * f * (3.0 - 2.0 * f)

    x0, x1, fx = axis(cells_x)
    y0, y1, fy = axis(cells_y)
    low = grid[np.ix_(y0, x0)] * (1 - fx) + grid[np.ix_(y0, x1)] * fx
    high = grid[np.ix_(y1, x0)] * (1 - fx) + grid[np.ix_(y1, x1)] * fx
    return low * (1 - fy)[:, None] + high * fy[:, None]


def fbm(size: int, cells: int, octaves: int, gen, aspect: int = 1) -> np.ndarray:
    """Fractal sum of periodic noise, roughly in [-0.5, 0.5]. ``aspect`` stretches features along u."""
    out, amp, total = np.zeros((size, size)), 1.0, 0.0
    for k in range(octaves):
        c = min(cells * 2**k, size)
        out += amp * (value_noise(size, max(1, c // aspect), c, gen) - 0.5)
        total += amp
        amp *= 0.55
    return out / total


def _coursed(size, tile, per_row, rows, joint, gen):
    """Running-bond masonry: (mask of unit faces with soft arrises, per-unit random values (3, H, W))."""
    w, h = tile
    u = np.arange(size) / size * w
    v = np.arange(size) / size * h
    uu, vv = np.meshgrid(u, v)
    unit_w, course = w / per_row, h / rows
    # Slightly irregular edges
    uu_w = uu + 0.006 * fbm(size, 24, 3, gen)
    vv_w = vv + 0.005 * fbm(size, 24, 3, gen)
    row = np.floor(vv_w / course).astype(int) % rows
    shifted = uu_w + (row % 2) * 0.5 * unit_w
    col = np.floor(shifted / unit_w).astype(int) % per_row
    du = np.minimum(shifted % unit_w, unit_w - shifted % unit_w)
    dv = np.minimum(vv_w % course, course - vv_w % course)
    edge = np.minimum(du, dv) - 0.5 * joint
    mask = np.clip(edge / 0.004 + 0.5, 0.0, 1.0)
    values = gen.random((3, rows, per_row))
    return mask, values[:, row, col]


def _masonry(base, gen, size, tile, per_row, rows, joint, tone, grain, relief, mortar_rgb=MORTAR):
    mask, val = _coursed(size, tile, per_row, rows, joint, gen)
    mottling = fbm(size, 10, 5, gen)
    speck = fbm(size, 128, 2, gen)
    shade = 1.0 + tone * (val[0] - 0.5) + 0.35 * grain * mottling + grain * speck
    color = base[None, None, :] * shade[..., None]
    # Some units fired darker or redder than their neighbours
    color[..., 1] *= 1.0 + 0.5 * tone * (val[1] - 0.5)
    mortar = np.asarray(mortar_rgb)[None, None, :] * (1.0 + 0.5 * fbm(size, 96, 3, gen))[..., None]
    color = mortar + (color - mortar) * mask[..., None]
    height = mask * (relief + 0.004 * mottling + 0.0015 * speck + 0.001 * (val[2] - 0.5)) + (1 - mask) * 0.0015 * speck
    return color, height


def _ladrillo(base, gen, size):
    tile = (1.0, 0.52)  # 24 × 5.5 cm faces + 1 cm joints: 4 bricks × 8 courses
    return (*_masonry(base, gen, size, tile, 4, 8, 0.010, 0.55, 0.45, 0.006), tile)


def _block(base, gen, size):
    tile = (0.82, 0.84)  # 40 × 20 cm block faces + 1 cm joints: 2 blocks × 4 courses
    return (*_masonry(base, gen, size, tile, 2, 4, 0.014, 0.22, 0.40, 0.005, (0.20, 0.19, 0.17)), tile)


def _speckled(base, gen, size, mottle, speck, pores, relief):
    broad = fbm(size, 4, 5, gen)
    fine = fbm(size, 96, 3, gen)
    holes = np.clip((value_noise(size, 160, 160, gen) - (1.0 - pores)) * 6.0, 0.0, 1.0)
    shade = 1.0 + mottle * broad + speck * fine - 0.25 * holes
    return base[None, None, :] * shade[..., None], relief * (fine + 0.4 * broad) - 0.6 * relief * holes


def _aplanado(base, gen, size):
    tile = (2.0, 2.0)  # trowelled stucco: sand grain over broad weathering
    color, height = _speckled(base, gen, size, 0.20, 0.10, 0.04, 0.004)
    streaks = value_noise(size, 48, 3, gen) - 0.5  # rain streaks along v
    return color * (1.0 + 0.07 * streaks)[..., None], height, tile


def _concreto(base, gen, size):
    tile = (1.5, 1.5)
    return (*_speckled(base, gen, size, 0.30, 0.18, 0.07, 0.003), tile)


def _barro(base, gen, size):
    tile = (0.5, 0.5)  # fired clay of individually modelled bricks and tiles (no joints)
    return (*_speckled(base, gen, size, 0.50, 0.30, 0.09, 0.003), tile)


def _piedra(base, gen, size):
    tile = (0.8, 0.8)
    return (*_speckled(base, gen, size, 0.55, 0.35, 0.10, 0.010), tile)


def _madera(base, gen, size):
    tile = (1.2, 0.6)  # grain runs along u
    warp = fbm(size, 4, 3, gen)
    v = np.arange(size)[:, None] / size
    rings = np.sin(2.0 * np.pi * (14 * v + 2.2 * warp))
    fibres = fbm(size, 128, 3, gen, aspect=16)
    shade = 1.0 + 0.16 * rings + 0.55 * fibres + 0.25 * warp
    return base[None, None, :] * shade[..., None], 0.0012 * rings + 0.002 * fibres, tile


KINDS = {
    "ladrillo": _ladrillo,
    "block": _block,
    "aplanado": _aplanado,
    "concreto": _concreto,
    "barro": _barro,
    "piedra": _piedra,
    "madera": _madera,
}


def srgb(linear: np.ndarray) -> np.ndarray:
    x = np.clip(linear, 0.0, 1.0)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1.0 / 2.4) - 0.055)


def normal_map(height: np.ndarray, tile: tuple) -> np.ndarray:
    """Tangent-space normals of a periodic height field given in metres."""
    size_y, size_x = height.shape
    du = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) / (2.0 * tile[0] / size_x)
    dv = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) / (2.0 * tile[1] / size_y)
    n = np.stack([-du, -dv, np.ones_like(height)], axis=-1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return 0.5 * n + 0.5


def generate(kind: str, base_color, size: int = SIZE) -> TextureSet:
    """Texture set of ``kind`` tinted with the linear RGB ``base_color``. Same inputs → same pixels."""
    gen = _generator(f"texture|{kind}")
    color, height, tile = KINDS[kind](np.asarray(base_color, dtype=np.float64), gen, size)
    return TextureSet(srgb(color).astype(np.float32), normal_map(height, tile).astype(np.float32), tile)
