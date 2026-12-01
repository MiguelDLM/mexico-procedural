# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Discover asset packages, load their recipes under the policy, and build assemblies."""

from __future__ import annotations

import time
import tomllib
from contextvars import ContextVar
from dataclasses import dataclass, field
from pathlib import Path

from . import compose, policy, recipe_api
from .assembly import RESOLVER, Assembly
from .params import Params, Values
from .rng import Rng

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"

# Runtime budgets (docs/specs/recipe-api.md#restrictions, point 7)
MAX_BUILD_SECONDS = 10.0
MAX_VERTICES = 2_000_000


class BudgetError(RuntimeError):
    pass


@dataclass
class AssetDef:
    path: Path
    meta: dict
    params: Params
    build_fn: object
    presets: dict = field(default_factory=dict)

    @property
    def id(self) -> str:
        return self.meta["id"]

    @property
    def category(self) -> str:
        return self.meta["category"]

    @property
    def major(self) -> int:
        return int(self.meta["version"].split(".")[0])

    def name(self, lang: str = "es") -> str:
        return self.meta["name"].get(lang) or self.meta["name"]["es"]

    def part_meta(self, name: str) -> dict:
        for p in self.meta["parts"]:
            if p["name"] == name:
                return p
        raise KeyError(name)

    @property
    def root_part(self) -> str:
        return next(p["name"] for p in self.meta["parts"] if p["joint"] == "root")


def discover(root: Path | str = ASSETS_DIR) -> dict[str, Path]:
    """Map asset id → folder for every ``assets/<category>/<id>/asset.toml``."""
    out: dict[str, Path] = {}
    for toml_path in sorted(Path(root).glob("*/*/asset.toml")):
        out[toml_path.parent.name] = toml_path.parent
    return out


def exec_recipe(source: str, path: str, asset_id: str) -> dict:
    """Policy-check then execute recipe source with restricted builtins; return its namespace."""
    policy.enforce(source, path)
    code = compile(source, path, "exec")
    ns = {"__builtins__": recipe_api.safe_builtins(), "__name__": f"mxp_recipe_{asset_id}"}
    exec(code, ns)  # noqa: S102 — restricted namespace; see docs/security/threat-model.md (T1)
    return ns


def load(asset_dir: Path | str) -> AssetDef:
    asset_dir = Path(asset_dir)
    with open(asset_dir / "asset.toml", "rb") as f:
        meta = tomllib.load(f)
    recipe_path = asset_dir / meta.get("recipe", "recipe.py")
    source = recipe_path.read_text(encoding="utf-8")
    ns = exec_recipe(source, str(recipe_path), meta["id"])
    params = ns["PARAMS"]
    if not isinstance(params, Params):
        raise TypeError(f"{recipe_path}: PARAMS must be a Params(...) declaration")
    presets = {}
    pdir = asset_dir / "presets"
    if pdir.is_dir():
        for pp in sorted(pdir.glob("*.toml")):
            with open(pp, "rb") as f:
                presets[pp.stem] = tomllib.load(f)
    return AssetDef(asset_dir, meta, params, ns["build"], presets)


_USED: dict = {}                                       # (folder, file stamps) -> AssetDef
_STACK: ContextVar = ContextVar("mxp_build_stack", default=())


def _load_cached(asset_dir: Path) -> AssetDef:
    stamp = tuple(sorted((str(p), p.stat().st_mtime_ns) for p in asset_dir.rglob("*") if p.suffix in (".py", ".toml")))
    if (asset_dir, stamp) not in _USED:
        _USED[(asset_dir, stamp)] = load(asset_dir)
    return _USED[(asset_dir, stamp)]


def _resolver(parent: AssetDef, parent_seed: int):
    """The function behind ``Assembly.use`` while ``parent`` is being built."""
    declared = compose.declared_uses(parent.meta)
    siblings = parent.path.parent.parent                # assets/<category>/<id>

    def resolve(asset_id, preset, params, seed, name):
        if asset_id not in declared:
            raise compose.UsesError(f"{parent.id}: {asset_id!r} is not declared in [[uses]]")
        found = discover(siblings).get(asset_id)
        if found is None:
            raise compose.UsesError(f"{parent.id}: used asset {asset_id!r} not found")
        child = _load_cached(found)
        if not compose.satisfies(child.meta["version"], declared[asset_id]):
            raise compose.UsesError(
                f"{parent.id}: needs {asset_id} {declared[asset_id]}, found {child.meta['version']}")
        values = preset_values(child, preset) if preset else {}
        values.update(params or {})
        if seed is None:
            seed = compose.child_seed(parent_seed, name)
        return child, build(child, values, seed)

    return resolve


def build(asset: AssetDef, values: dict | None = None, seed: int = 0) -> Assembly:
    p: Values = asset.params.resolve(values)
    rng = Rng.for_asset(asset.id, asset.major, seed)
    stack = _STACK.get()
    if asset.id in stack or len(stack) >= compose.MAX_DEPTH:
        raise compose.UsesError(f"uses cycle or too deep: {' -> '.join((*stack, asset.id))}")
    tokens = _STACK.set((*stack, asset.id)), RESOLVER.set(_resolver(asset, seed))
    t0 = time.perf_counter()
    try:
        asm = asset.build_fn(p, rng)
    finally:
        _STACK.reset(tokens[0])
        RESOLVER.reset(tokens[1])
    dt = time.perf_counter() - t0
    if not isinstance(asm, Assembly):
        raise TypeError(f"{asset.id}: build() must return an Assembly")
    if dt > MAX_BUILD_SECONDS:
        raise BudgetError(f"{asset.id}: build took {dt:.1f}s (budget {MAX_BUILD_SECONDS}s)")
    if asm.vertex_count > MAX_VERTICES:
        raise BudgetError(f"{asset.id}: {asm.vertex_count} vertices (budget {MAX_VERTICES})")
    return asm


def preset_values(asset: AssetDef, preset: str) -> dict:
    return dict(asset.presets[preset].get("params", {}))
