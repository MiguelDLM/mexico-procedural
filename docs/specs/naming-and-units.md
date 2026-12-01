# Naming, units and axes

## Units and scale

- **Metres**, real-world scale. 1 Blender unit = 1 m. Never scale objects to fix size; object scale is `(1,1,1)`
  on export.
- Angles in recipes are **degrees** in parameters (human-friendly) and radians internally.
- Mass in kg, impulse in N·s, density in kg/m³.

## Axes and orientation

- Blender convention: **+Z up**, the asset's **front faces −Y**, right side +X.
  (Front = the side a person normally faces: the serving side of a stand, the façade of a house, the
  seat side of a chair.) Exporters convert to each engine's convention ([game-readiness](game-readiness.md)).
- **Root origin**: centre of the footprint at ground level (Z = 0), so assets drop onto terrain.
- **Part origins** at their **physical pivot**: hinge axis for doors and folding chair legs, wheel centre for
  wheels, the bottom-centre of the lid rim for the lid, the contact centre for free items.

## Identifiers

| Thing | Rule | Example |
| :--- | :--- | :--- |
| Asset ID | ASCII snake_case, Spanish, unique repo-wide | `silla_plegable_metal` |
| Category ID | from the fixed list | `comercio_ambulante` |
| Part name | ASCII snake_case, Spanish | `tapa`, `respaldo`, `pata_trasera` |
| Part instance | `<part>_<NN>` (two digits, from 01) | `banco_03` |
| Socket | `SOCKET_<name>` (Unreal-compatible prefix) | `SOCKET_tapa` |
| Parameter | ASCII snake_case, Spanish | `n_bancos`, `largo`, `altura_respaldo` |
| Material | `<base>_<variant>` from the catalogue | `plastico_rojo`, `aluminio_martillado` |
| Preset | ASCII snake_case | `fiesta`, `norteno` |
| Font family | Title case, Spanish allowed | `Rótulo Mercado` (file names ASCII: `RotuloMercado-Regular.ttf`) |

Accents and ñ are written without diacritics in identifiers (`senalizacion`, `nino`) but correctly in
display names (`name.es = "Señalización"`).

## Generated object names (Blender / export)

The core produces neutral names; export profiles rename for each engine:

| Object | Neutral (Blender, glTF) | Unreal profile | Godot profile |
| :--- | :--- | :--- | :--- |
| Render mesh | `<asset>.<part>[_NN]` | `SM_<asset>_<part>` | `<part>` |
| LOD *n* | `<asset>.<part>_LOD<n>` | LOD group in FBX | `<part>` with `MSFT_lod` |
| Collider *k* | `<asset>.<part>.COL_<shape>_<k>` | `UCX_SM_<asset>_<part>_<kk>` (convex) / `UBX_`, `USP_`, `UCP_` | `<part>-colonly` |
| Socket | `SOCKET_<name>` (empty) | `SOCKET_<name>` | `SOCKET_<name>` (Node3D) |
