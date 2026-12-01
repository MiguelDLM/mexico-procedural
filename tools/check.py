# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Single entry point for all local checks (docs/ci/pipeline.md).

    python -m tools.check                       # everything available
    python -m tools.check --only CHK-POLICY,CHK-BUILD
    python -m tools.check --update-golden       # rewrite assets/**/tests/golden.toml
    python -m tools.check silla_plastica        # restrict asset checks to some assets

Checks whose tool is not installed (jsonschema, reuse, ruff, pytest) are reported as SKIP, not as failures.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from core import compose, loader, policy, validate  # noqa: E402
from core.geometry import geometry_digest  # noqa: E402

SKIP_DIRS = {".git", "__pycache__", ".venv", ".pytest_cache", ".ruff_cache", "build", "dist", "out"}
ALLOWED_EXT = {".md", ".txt", ".toml", ".json", ".py", ".yml", ".yaml", ".jpg", ".jpeg", ".png", ".webp",
               ".designspace", ".plist", ".glif", ".fea", ""}
FORBIDDEN_EXT = {".blend", ".blend1", ".exe", ".dll", ".so", ".zip", ".7z", ".tar", ".gz", ".pyc", ".ipynb",
                 ".svg", ".ttf", ".otf"}
MAX_REFERENCE_BYTES = 2 * 1024 * 1024
MAX_TEXTURE_BYTES = 8 * 1024 * 1024
ROOT_FILES = {"LICENSE", "NOTICE", ".gitignore", ".gitattributes", "CODEOWNERS"}


class Result:
    def __init__(self, cid):
        self.id = cid
        self.errors: list[str] = []
        self.notes: list[str] = []
        self.skipped = False

    @property
    def status(self):
        return "SKIP" if self.skipped else ("FAIL" if self.errors else "PASS")


def repo_files():
    for p in sorted(REPO.rglob("*")):
        if p.is_file() and not (set(p.relative_to(REPO).parts) & SKIP_DIRS):
            yield p


# ----------------------------------------------------------------------------- checks
def chk_files(r: Result, _assets):
    for p in repo_files():
        rel = p.relative_to(REPO).as_posix()
        ext = p.suffix.lower()
        with open(p, "rb") as f:
            magic = f.read(7)
        if magic == b"BLENDER" or ext in FORBIDDEN_EXT or ext.startswith(".blend"):
            r.errors.append(f"{rel}: forbidden file type")
        elif ext not in ALLOWED_EXT and not p.name.startswith("."):
            r.errors.append(f"{rel}: extension {ext!r} not in the allowlist")
        elif ext == "" and p.name not in ROOT_FILES and not p.name.startswith("."):
            r.errors.append(f"{rel}: files without extension are not allowed")
        if "/references/" in rel and p.stat().st_size > MAX_REFERENCE_BYTES:
            r.errors.append(f"{rel}: reference larger than 2 MB")
        if "/textures/" in rel and p.stat().st_size > MAX_TEXTURE_BYTES:
            r.errors.append(f"{rel}: texture larger than 8 MB")


def chk_schema(r: Result, assets):
    try:
        import jsonschema
    except ImportError:
        jsonschema = None
        r.notes.append("jsonschema not installed: structural checks only")
    schema = json.loads((REPO / "schemas/asset.schema.json").read_text())
    seen = {}
    for asset_id, path in assets.items():
        with open(path / "asset.toml", "rb") as f:
            meta = tomllib.load(f)
        if jsonschema is not None:
            v = jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker())
            for e in v.iter_errors(meta):
                loc = "/".join(str(x) for x in e.absolute_path)
                r.errors.append(f"{asset_id}: {loc}: {e.message}")
        if meta.get("id") != path.name:
            r.errors.append(f"{asset_id}: id {meta.get('id')!r} != folder name")
        if meta.get("category") != path.parent.name:
            r.errors.append(f"{asset_id}: category {meta.get('category')!r} != parent folder")
        if meta.get("id") in seen:
            r.errors.append(f"duplicate asset id {meta.get('id')!r}")
        seen[meta.get("id")] = path
        for pp in sorted((path / "presets").glob("*.toml")) if (path / "presets").is_dir() else []:
            with open(pp, "rb") as f:
                pr = tomllib.load(f)
            if "params" not in pr or "preset" not in pr:
                r.errors.append(f"{asset_id}: preset {pp.name} needs [preset] and [params]")


    metas = {}
    for asset_id, path in loader.discover().items():
        with open(path / "asset.toml", "rb") as f:
            metas[asset_id] = tomllib.load(f)
    r.errors.extend(compose.check_graph(metas))


def chk_policy(r: Result, assets):
    for asset_id, path in assets.items():
        for py in sorted(path.rglob("*.py")):
            for v in policy.check_source(py.read_text(encoding="utf-8"), str(py)):
                r.errors.append(f"{asset_id}/{py.name}: {v}")


def variants(asset):
    """(label, values) pairs: defaults, presets, and each parameter at its extremes."""
    out = [("default", {})]
    out += [(f"preset:{k}", loader.preset_values(asset, k)) for k in asset.presets]
    for spec in asset.params:
        for x in spec.extremes():
            if x != spec.default:
                out.append((f"{spec.name}={x}", {spec.name: x}))
    return out


def chk_build(r: Result, assets):
    for asset_id, path in assets.items():
        try:
            a = loader.load(path)
        except Exception as e:  # noqa: BLE001
            r.errors.append(f"{asset_id}: load failed: {e}")
            continue
        n = 0
        for label, vals in variants(a):
            try:
                asm = loader.build(a, vals)
                errs = validate.check_assembly(a, asm, a.params.resolve(vals))
            except Exception as e:  # noqa: BLE001
                errs = [f"build failed: {type(e).__name__}: {e}"]
            r.errors.extend(f"{asset_id} [{label}]: {e}" for e in errs)
            n += 1
        r.notes.append(f"{asset_id}: {n} variants")


def digest(asset, vals, seed=0):
    asm = loader.build(asset, vals, seed)
    return geometry_digest([(p.object_name, p.mesh, p.matrix()) for p in asm.parts])


def golden_entries(a):
    out = {"default": digest(a, {})}
    for k in a.presets:
        out[f"preset.{k}"] = digest(a, loader.preset_values(a, k))
    return out


def chk_golden(r: Result, assets, update=False):
    for asset_id, path in assets.items():
        a = loader.load(path)
        current = golden_entries(a)
        if digest(a, {}) != current["default"]:
            r.errors.append(f"{asset_id}: build is not deterministic")
        gpath = path / "tests" / "golden.toml"
        if update:
            gpath.parent.mkdir(exist_ok=True)
            lines = ["# SPDX-FileCopyrightText: 2026 México Procedural contributors",
                     "# SPDX-License-Identifier: CC0-1.0",
                     "# Generated by `python -m tools.check --update-golden`. Do not edit by hand.",
                     f'version = "{a.meta["version"]}"', "", "[digests]"]
            lines += [f'"{k}" = "{v}"' for k, v in current.items()]
            gpath.write_text("\n".join(lines) + "\n")
            r.notes.append(f"{asset_id}: golden updated")
            continue
        if not gpath.exists():
            r.errors.append(f"{asset_id}: missing tests/golden.toml (run --update-golden)")
            continue
        with open(gpath, "rb") as f:
            g = tomllib.load(f)
        changed = [k for k, v in current.items() if g.get("digests", {}).get(k) != v]
        if changed:
            if g.get("version") == a.meta["version"]:
                r.errors.append(f"{asset_id}: geometry changed for {changed} without a version bump "
                                f"(bump version in asset.toml per GOVERNANCE.md, then --update-golden)")
            else:
                r.errors.append(f"{asset_id}: version bumped; refresh golden with --update-golden")


def _external(r: Result, cmd, name):
    exe = shutil.which(cmd[0]) or (Path(sys.executable).parent / cmd[0]).as_posix()
    if not Path(exe).exists():
        r.skipped = True
        r.notes.append(f"{name} not installed")
        return
    proc = subprocess.run([exe] + cmd[1:], cwd=REPO, capture_output=True, text=True)
    if proc.returncode != 0:
        tail = (proc.stdout + proc.stderr).strip().splitlines()[-15:]
        r.errors.extend(tail)


def chk_reuse(r, _assets):
    _external(r, ["reuse", "lint", "-q"], "reuse")


def chk_lint(r, _assets):
    _external(r, ["ruff", "check", "core", "tools", "tests", "blender"], "ruff")


def chk_unit(r, _assets):
    _external(r, ["pytest", "-q", "tests"], "pytest")


CHECKS = {
    "CHK-FILES": chk_files, "CHK-SCHEMA": chk_schema, "CHK-POLICY": chk_policy, "CHK-BUILD": chk_build,
    "CHK-GOLDEN": chk_golden, "CHK-REUSE": chk_reuse, "CHK-LINT": chk_lint, "CHK-UNIT": chk_unit,
}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", default="")
    ap.add_argument("--update-golden", action="store_true")
    ap.add_argument("--verbose", "-v", action="store_true")
    ap.add_argument("assets", nargs="*")
    args = ap.parse_args(argv)
    all_assets = loader.discover()
    assets = {k: v for k, v in all_assets.items() if not args.assets or k in args.assets}
    selected = [c.strip() for c in args.only.split(",") if c.strip()] or list(CHECKS)
    if args.update_golden:
        selected = ["CHK-GOLDEN"]
    failed = False
    for cid in selected:
        r = Result(cid)
        if cid == "CHK-GOLDEN":
            chk_golden(r, assets, update=args.update_golden)
        else:
            CHECKS[cid](r, assets)
        print(f"{r.status:4}  {cid}")
        for e in r.errors:
            print(f"      ✗ {e}")
        if args.verbose or r.skipped:
            for n in r.notes:
                print(f"      · {n}")
        failed |= r.status == "FAIL"
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
