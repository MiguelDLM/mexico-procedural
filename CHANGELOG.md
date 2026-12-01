# Changelog

All notable changes to this project are documented here. Format based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow [SemVer](https://semver.org/).
Per-asset changes are recorded in each asset's `asset.toml` (`[[changelog]]`).

## [Unreleased]

### Added
- Core library `mxp` (pure Python + NumPy): meshes, primitives, sweeps with rotation-minimising frames, lathe,
  ops, assemblies with parts/sockets/joints/colliders, parameters, deterministic RNG, recipe loader with
  AST policy linter and restricted execution, validation against `asset.toml`.
- Blender extension: Add menu, sidebar panel generated from recipe parameters, presets, live regeneration,
  procedural materials, colliders (box, cylinder, convex, convex decomposition), physics metadata as custom
  properties (exported as glTF extras), sockets, hinge constraints.
- First assets (draft): `olla_tamales`, `mesa_plastica`, `silla_plastica`, `silla_plegable_metal`,
  `banco_metalico`.
- Shopfront assets (draft): `cortina_metalica` (pecho de paloma and other rolling shutters, scissor grille; closed,
  half drawn or open), `toldo_local` (retractable awning, fixed hoods, sheet roof, concrete slab), `local_comercial`,
  `negocio_barrio` (rotisserie, butcher, grocery), `rosticero`, `asador_carbon`, `cazo_carnitas`,
  `vitrina_carnicera`, `tronco_carnicero`.
- Informal-shop assets (draft): `local_informal` (house room serving through a barred window, sheet door, no front shade
  by default), `ventana_atencion` (grille, serving hatch with flap, sliding glass, ledge), `nevera_vertical` (water jugs or drinks, glass doors),
  `maquina_hielo` (wide bagged-ice freezer on casters), `rack_garrafones` (steel-tube and plastic racks), `garrafon` (20 L jug, profile and rack measured on published models), `letrero_caballete` (A-frame sign), `anuncio_lona` (steel-tube
  canvas sign: wall, flag, pole, rooftop; optional lit lamps), `rotulos_muro` (painted fields, plates, banners,
  notices). `negocio_barrio` 0.2.0 adds outside freezer, A-frame sign, canvas sign, side-wall advertising and
  no-shade presets. Materials may declare `emission` (back-lit canvas, light boxes).
- Street and town assets (draft), measured or modelled from published Sketchfab references through the official API
  (research only, nothing copied): `carrito_helados`, `organillo`, `balcon_herreria`, `fachada_colonial`,
  `semaforo`, `gabinete_calle`, `rotonda_columnas`, and brand-free chain buildings `pizzeria_cadena` and
  `tienda_departamental` (blank sign slots). New light materials `luz_roja/ambar/verde`, `laton_pulido`.
- Architectural elements (draft): `columna` (tuscan, doric, ionic, Solomonic and baroque estípite orders with
  entasis, flutes and moulded bases), `entablamento` (straight or circular architrave, frieze and dentil cornice),
  `portal_arcos`, `casa_yucateca` (bench, albarradas, cornice), `banca_cemento`, `silla_confidente`.
  `rotonda_columnas` 0.2.0 is composed from the column and entablature assets. Transitions fixed: arcades spring
  from an impost block carried by a column of matching diameter, window and door surrounds are one mitred swept
  moulding, facade cornices come from `entablamento`.
- Composition: `[[uses]]` + `Assembly.use()` (SemVer ranges, cycle and graph checks). `casa_infonavit` 0.3.0 is
  composed from the gate, grille, tank, castillo and wall-protection assets; `muro_piedra` can add its own crest.
- Procedural tiling textures (`core/textures.py`: brick, block, stucco, concrete, clay, stone, wood), albedo and
  normal maps in Blender and glTF.
- `proteccion_barda` (draft): broken glass, spikes, spears, concertina and barbed wire for the crest of any wall.
- Construction assets (draft): `castillo_armado` (castillos/cadenas with corrugated bars, hooked or welded ties,
  formwork and starter bars), `techo_boveda` (western-Mexico bóveda de cuña between I-beams, vigueta y
  bovedilla, terrado), `muro_piedra` (albarrada, tecorral, mortared piedra braza with copings),
  `zaguan` (swing/sliding steel gates, five infills, pedestrian door, arched top), `herreria_ventana` (six
  grille patterns, box-out, sliding aluminium window). `tinaco` 0.2.0 defaults to the classic smooth tank;
  `casa_infonavit` 0.2.0 uses it and gets corrugated starter bars.
- Materials: painted steel white/green, `acero_corrugado`, `alambre_recocido`, `madera_viga`, `madera_cimbra`,
  `piedra_caliza`, `piedra_braza`, `cantera_rosa`, `mortero_cemento`, `poliestireno`.
- `tools/blender_preview.py --set` coerces values by parameter type (Int/Float/Bool/Choice).
- `python -m tools.check` (local CI), `tools/blender_preview.py` (headless renders and glTF export), tests.
- Evaluated reference sources in the provenance policy; `espuma` physics material.
- Phase 0 foundations: governance, contribution process (DCO), licensing (GPL-3.0-or-later code,
  CC-BY-4.0 outputs and docs, OFL-1.1 fonts), IP/provenance/cultural-review policies, asset specification and
  JSON Schema, recipe API specification, game-readiness and typography specs, threat model, phased CI plan,
  RFC process and roadmap.
