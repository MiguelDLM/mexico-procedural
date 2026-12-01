# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Local reference helper for querying 3D Warehouse and inspecting downloaded .glb/.skp dimensions.

Reference files are downloaded into ``references/3dw/`` for measurement/proportion study only;
never commit third-party models or copyrighted material to the repository (docs/policies/provenance.md).

Usage:
    python3 -m tools.warehouse_ref search "puesto de tacos" [--limit 10]
    python3 -m tools.warehouse_ref fetch <entity_id> [--out references/3dw]
    python3 -m tools.warehouse_ref inspect <file.glb|file.skp>
"""

from __future__ import annotations

import argparse
import json
import struct
import sys
import urllib.parse
import urllib.request
from pathlib import Path

API_BASE = "https://3dwarehouse.sketchup.com/warehouse/v1.0/entities"
HEADERS = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}


def _get_json(url: str) -> dict:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))


def _download(url: str, dest: Path) -> int:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read()
    dest.write_bytes(data)
    return len(data)


def cmd_search(args):
    q = urllib.parse.quote(args.query)
    url = f"{API_BASE}?q={q}&contentType=3dw"
    data = _get_json(url)
    entries = data.get("entries", [])[: args.limit]
    print(f"Found {data.get('total', len(entries))} results (showing {len(entries)}):")
    for e in entries:
        eid = e.get("id", "")
        title = (e.get("title") or "").strip()
        print(f"  {eid}  |  {title}")


def cmd_fetch(args):
    eid = args.id.strip()
    meta = _get_json(f"{API_BASE}/{eid}")
    out_dir = Path(args.out) / eid
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "metadata.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

    skp = (meta.get("attributes") or {}).get("skp") or {}
    w = (skp.get("modelWidthmm") or {}).get("value")
    d = (skp.get("modelDepthmm") or {}).get("value")
    h = (skp.get("modelHeightmm") or {}).get("value")
    print(f"Title: {meta.get('title')}")
    if w and d and h:
        print(f"Dimensions (m): {w / 1000:.2f} x {d / 1000:.2f} x {h / 1000:.2f}")
    print(f"Polygons: {(skp.get('polygons') or {}).get('value')}, Materials: {(skp.get('materials') or {}).get('value')}")

    binaries = meta.get("binaries") or {}
    if "glb" in binaries and binaries["glb"].get("url"):
        try:
            n = _download(binaries["glb"]["url"], out_dir / "model.glb")
            print(f"Saved model.glb ({n} bytes)")
        except Exception as ex:
            print(f"Could not download model.glb ({ex})")
    elif "zip" in binaries and binaries["zip"].get("url"):
        print(f"No .glb binary; zip available at: {binaries['zip']['url']}")
    for thumb_key in ("bot_lt", "bot_st"):
        if thumb_key in binaries and binaries[thumb_key].get("url"):
            n = _download(binaries[thumb_key]["url"], out_dir / "thumb.jpg")
            print(f"Saved thumb.jpg ({n} bytes)")
            break


def inspect_glb(path: Path):
    raw = path.read_bytes()
    if raw[:4] != b"glTF":
        raise ValueError(f"{path} is not a valid binary glTF (.glb)")
    chunk0_len, chunk0_type = struct.unpack_from("<II", raw, 12)
    if chunk0_type != 0x4E4F534A:
        raise ValueError("Missing JSON chunk in .glb")
    gltf = json.loads(raw[20 : 20 + chunk0_len].decode("utf-8"))
    accessors = gltf.get("accessors", [])
    meshes = gltf.get("meshes", [])
    nodes = gltf.get("nodes", [])
    print(f"glTF 2.0: {len(nodes)} nodes, {len(meshes)} meshes")
    for idx, m in enumerate(meshes):
        name = m.get("name") or f"mesh_{idx}"
        mins, maxs = [], []
        for prim in m.get("primitives", []):
            pos_idx = (prim.get("attributes") or {}).get("POSITION")
            if pos_idx is not None and pos_idx < len(accessors):
                acc = accessors[pos_idx]
                if "min" in acc and "max" in acc:
                    mins.append(acc["min"])
                    maxs.append(acc["max"])
        if mins:
            lo = [min(v[i] for v in mins) for i in range(3)]
            hi = [max(v[i] for v in maxs) for i in range(3)]
            sz = [hi[i] - lo[i] for i in range(3)]
            print(f"  {name}: size=({sz[0]:.3f}, {sz[1]:.3f}, {sz[2]:.3f}) m")


def inspect_skp(path: Path):
    data = path.read_bytes()
    start = data.find(b"\x89PNG\r\n\x1a\n")
    end = data.find(b"IEND\xaeB`\x82", start) if start != -1 else -1
    print(f"SKP file: {path.name} ({len(data)} bytes), embedded_png={'yes' if end != -1 else 'no'}")


def cmd_inspect(args):
    p = Path(args.path)
    if p.suffix.lower() == ".glb":
        inspect_glb(p)
    elif p.suffix.lower() == ".skp":
        inspect_skp(p)
    else:
        print(f"Unsupported extension: {p.suffix}", file=sys.stderr)
        sys.exit(1)


def main():
    ap = argparse.ArgumentParser(description="3D Warehouse reference search/fetch/inspect helper.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_s = sub.add_parser("search", help="Search 3D Warehouse")
    p_s.add_argument("query")
    p_s.add_argument("--limit", type=int, default=10)
    p_s.set_defaults(func=cmd_search)

    p_f = sub.add_parser("fetch", help="Fetch entity metadata, .glb and thumbnail")
    p_f.add_argument("id")
    p_f.add_argument("--out", default="references/3dw")
    p_f.set_defaults(func=cmd_fetch)

    p_i = sub.add_parser("inspect", help="Inspect .glb mesh bounding boxes or .skp info")
    p_i.add_argument("path")
    p_i.set_defaults(func=cmd_inspect)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
