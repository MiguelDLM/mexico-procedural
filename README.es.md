<!-- SPDX-FileCopyrightText: 2026 México Procedural contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# México Procedural

*[Read in English](README.md)*

> **Estado: Fase 0, cimientos.** Se están definiendo las reglas, esquemas y flujos de trabajo. Todavía no
> hay código y **aún no se aceptan contribuciones** (ver [docs/ROADMAP.md](docs/ROADMAP.md)).

**México Procedural** es una biblioteca abierta y comunitaria de **assets 3D procedurales de México** para
Blender: triciclos de vendedor ambulante, ollas de tamales, puestos de tacos, sillas y mesas de plástico,
sillas plegables de metal, señalización vial, casas tipo Infonavit, gasolineras, tiendas de conveniencia y
mucho más.

El objetivo es facilitar "mexicanizar" videojuegos, mods, renders y animaciones con assets que son:

- **Libres.** Los assets generados se licencian bajo **CC-BY-4.0**: úsalos donde quieras, incluso con fines
  comerciales, siempre que des crédito a sus autores.
- **Procedurales.** Cada asset es una *receta* en Python con parámetros documentados; una receta produce
  muchas variantes: un puesto de tacos de cualquier largo con los bancos que necesites, o una casa Infonavit
  con o sin segundo piso, con cochera o con ampliaciones de los dueños.
- **Modulares y listos para videojuegos.** Cada pieza física es un objeto independiente con pivote, forma de
  colisión, material físico y masa aproximada. Así, la tapa de la olla puede salir volando en un choque y
  los bancos de un puesto se pueden tirar. Incluyen escala real, LODs, sockets y exportación a glTF 2.0.
- **Documentados.** Cada medida remite a una fuente: una norma oficial, una muestra medida o un plano
  publicado.
- **Sin marcas.** El repositorio no contiene marcas ni logotipos reales. Los edificios traen espacios para
  letreros vacíos.

La documentación técnica está en inglés para facilitar la colaboración internacional. Su traducción al
español está en el plan de trabajo. El [glosario](docs/glossary.md) es bilingüe.

## Licencias

| Qué | Licencia |
| :--- | :--- |
| Código: add-on, biblioteca, recetas, herramientas | GPL-3.0-or-later |
| Assets generados, exportaciones, texturas, fotos de referencia, documentación | CC-BY-4.0 (solo pide dar crédito) |
| Tipografías | OFL-1.1 |

Lo que generas con una receta queda bajo CC-BY-4.0, **no** bajo la GPL. Ver [NOTICE](NOTICE) para saber
cómo dar crédito.
