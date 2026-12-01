# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Bundled asset library: loads every recipe once (policy-checked) and keeps load errors for the UI."""

from __future__ import annotations

from ..core import loader

ASSETS: dict = {}
ERRORS: dict = {}

CATEGORY_LABELS = {
    "comercio_ambulante": ("Comercio ambulante", "Street vending"),
    "mobiliario": ("Mobiliario", "Furniture"),
    "mobiliario_urbano": ("Mobiliario urbano", "Street furniture"),
    "senalizacion": ("Señalización", "Signage"),
    "infraestructura": ("Infraestructura", "Infrastructure"),
    "vivienda": ("Vivienda", "Housing"),
    "arquitectura_comercial": ("Arquitectura comercial", "Commercial buildings"),
    "vehiculos": ("Vehículos", "Vehicles"),
    "decoracion": ("Decoración", "Decoration"),
}


def lang() -> str:
    try:
        import bpy
        loc = bpy.app.translations.locale or ""
        if bpy.context.preferences.view.use_translate_interface and loc.startswith("es"):
            return "es"
    except Exception:  # noqa: BLE001 — headless or early registration
        pass
    return "en"


def label(pair_or_dict) -> str:
    if isinstance(pair_or_dict, dict):
        return pair_or_dict.get(lang()) or pair_or_dict.get("es", "")
    es, en = pair_or_dict
    return es if lang() == "es" else en


def reload():
    """Load all bundled assets. External recipe folders are deliberately not supported yet (threat model T1)."""
    ASSETS.clear()
    ERRORS.clear()
    for asset_id, path in loader.discover().items():
        try:
            ASSETS[asset_id] = loader.load(path)
        except Exception as e:  # noqa: BLE001 — one broken recipe must not break the add-on
            ERRORS[asset_id] = str(e)
            print(f"[México Procedural] {asset_id}: {e}")


def by_category() -> dict:
    out: dict = {}
    for a in ASSETS.values():
        out.setdefault(a.category, []).append(a)
    for v in out.values():
        v.sort(key=lambda a: a.name(lang()))
    return dict(sorted(out.items()))


def get(asset_id: str):
    return ASSETS[asset_id]
