# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""2-D profiles (lists of (x, y) tuples, counter-clockwise) used by extrude/sweep/loft."""

from __future__ import annotations

import math


def circle(radius: float, segments: int = 16, start_deg: float = 0.0):
    s = max(3, int(segments))
    a0 = math.radians(start_deg)
    return [(radius * math.cos(a0 + 2 * math.pi * i / s), radius * math.sin(a0 + 2 * math.pi * i / s))
            for i in range(s)]


def ellipse(rx: float, ry: float, segments: int = 16):
    s = max(3, int(segments))
    return [(rx * math.cos(2 * math.pi * i / s), ry * math.sin(2 * math.pi * i / s)) for i in range(s)]


def rect(width: float, depth: float):
    w, d = width / 2, depth / 2
    return [(-w, -d), (w, -d), (w, d), (-w, d)]


def rounded_rect(width: float, depth: float, radius: float, segments: int = 4):
    """Rectangle with quarter-circle corners; ``segments`` per corner (0 = sharp)."""
    w, d = width / 2, depth / 2
    r = max(0.0, min(radius, w, d))
    if r <= 1e-9 or segments <= 0:
        return rect(width, depth)
    pts = []
    corners = [(w - r, -d + r, -90.0), (w - r, d - r, 0.0), (-w + r, d - r, 90.0), (-w + r, -d + r, 180.0)]
    for cx, cy, a0 in corners:
        for i in range(segments + 1):
            a = math.radians(a0 + 90.0 * i / segments)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def superellipse(width: float, depth: float, exponent: float = 4.0, segments: int = 32):
    """|x/a|^n + |y/b|^n = 1 — rounded squares that read as moulded plastic."""
    a, b = width / 2, depth / 2
    s = max(8, int(segments))
    e = 2.0 / exponent
    pts = []
    for i in range(s):
        t = 2 * math.pi * i / s
        c, si = math.cos(t), math.sin(t)
        pts.append((a * math.copysign(abs(c) ** e, c), b * math.copysign(abs(si) ** e, si)))
    return pts


def scale(profile, sx: float, sy: float | None = None):
    sy = sx if sy is None else sy
    return [(x * sx, y * sy) for x, y in profile]


def offset(profile, dx: float, dy: float):
    return [(x + dx, y + dy) for x, y in profile]


def area(profile) -> float:
    """Signed area (positive when counter-clockwise)."""
    n = len(profile)
    return 0.5 * sum(profile[i][0] * profile[(i + 1) % n][1] - profile[(i + 1) % n][0] * profile[i][1]
                     for i in range(n))


def ccw(profile):
    return list(profile) if area(profile) >= 0 else list(reversed(profile))


def arc(radius: float, start_deg: float, end_deg: float, segments: int = 8, center=(0.0, 0.0)):
    """Open polyline along a circular arc (for paths and lathe profiles)."""
    s = max(1, int(segments))
    cx, cy = center
    return [(cx + radius * math.cos(math.radians(start_deg + (end_deg - start_deg) * i / s)),
             cy + radius * math.sin(math.radians(start_deg + (end_deg - start_deg) * i / s)))
            for i in range(s + 1)]
