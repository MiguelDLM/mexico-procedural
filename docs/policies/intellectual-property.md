# Intellectual property, trademarks and sensitive symbols

> This policy is a practical guide, **not legal advice**. Before the public opening the project should obtain a
> review by a lawyer familiar with Mexican IP law (Ley Federal del Derecho de Autor, Ley Federal de Protección a
> la Propiedad Industrial) — see the [opening checklist](../ROADMAP.md#phase-5--public-opening).

Golden rule: **when in doubt, leave it out.** An IP doubt blocks a merge regardless of votes.

## 1. Trademarks and trade dress — not allowed

Real brands appear everywhere in Mexican streets, but this repository must not contain them:

- **No brand names, logos or slogans**: Pemex, Oxxo, Coca-Cola, Corona, Bimbo, Sabritas, Telcel, Elektra, etc.
- **No trade dress**: the distinctive combination of colours, stripes and layout that identifies a brand
  (e.g. a convenience store's red/yellow façade bands, a gas station's specific canopy livery) is also protected.
  A gas station or a convenience store is modelled as a **typology**: canopy, pumps, islands, shop module, with
  **neutral default colours** and configurable palettes.
- **No product packaging replicas** (bottle shapes that are registered 3-D marks, crate liveries).
- **Branded furniture**: monobloc chairs and folding tables are generic, but the brewery/soft-drink logos printed on
  them are not; leave the surfaces blank or use invented, clearly fictional brands.
- **Vehicles**: no recognisable make/model replicas (VW Sedan "vocho", Nissan Tsuru taxis, specific microbus
  models). Generic vehicles with *typological* proportions only. The yellow vendor tricycle is a generic product.

### Brand slots

Buildings and vehicles declare `[[brand_slots]]` in `asset.toml`: named, sized areas (fascia, totem, canopy band,
pump face) where the **user** may apply their own decal locally. The add-on offers a "load decal from file" option
that never writes the decal back into the repository. This is how users can recreate a real brand in their own
private project, under their own responsibility.

### Invented brands

Fictional brands are allowed for flavour ("Abarrotes La Esperanza", "Tortillería El Comal") if they are:
generic Spanish names, not confusingly similar to a real brand, and checked against the IMPI trademark gazette
(MARCia search) by the reviewer. Store them in the shared `core/fictional_brands.toml` catalogue so they are
reviewed once.

## 2. Copyright

- **Architecture**: Mexican law protects architectural works. Mass-produced housing typologies (Infonavit-style
  row houses, vecindades) and functional buildings are modelled **from their typology** (module sizes, materials,
  common layouts), not as replicas of a specific architect's project. Do not reproduce a specific, recognisable
  building with an identifiable author (e.g. a landmark) without legal review.
- **Freedom of panorama** (LFDA art. 148, fr. VII) allows drawings, paintings, photographs and audiovisual
  reproductions of works visible from public places. It does not clearly cover 3-D models, so we do not rely on it
  for replicas; it does help for contributors' **own photos** used as references.
- **Plans and blueprints** published by agencies or developers are generally copyrighted works. We may cite
  them and take *measurements* (facts are not protected), but we never commit the file or trace it.
- **Official standards and regulations** (NOM, SCT manuals, Diario Oficial texts) are excluded from copyright
  by LFDA art. 14 fr. VIII. They may be cited and their alphabets, dimensions and pictograms reproduced. Record the
  exact standard and edition.
- **Artworks and illustrations**: the classic *Lotería* card illustrations, specific *alebrije* designs by named
  artisans, comic characters, mascots and murals are copyrighted. Generic crafts (papel picado patterns we design,
  plain piñata shapes) are fine.
- **Fonts**: see [typography](../specs/typography.md).

## 3. Industrial designs and patents

Some products are registered industrial designs (IMPI). Mass-market generic objects (monobloc chair, folding chair,
steamer pot, comal) are long-standing generic forms; still, model the **generic** shape and avoid copying a
specific manufacturer's distinctive details (embossed logos, signature backrest patterns).

## 4. National symbols and government emblems

- The **Escudo Nacional**, flag and anthem are governed by the *Ley sobre el Escudo, la Bandera y el Himno
  Nacionales*, which restricts certain uses and alterations. Flags may appear as normal objects (a flag on a pole)
  with correct proportions and colours; **do not alter, deform for comedy, or combine them with brands**. The coat
  of arms is included only where its use is ordinary (on a flag), never as a standalone decoration in other assets.
- **Government agency logos** (SCT, CFE, IMSS, police) and **uniforms/liveries** of police or emergency vehicles
  are not included. Patrol cars and ambulances are out of scope until an RFC defines a safe generic approach.
- **Licence plates**: generic plate *formats* are allowed; never real plate numbers. Use clearly fictional patterns.

## 5. Personal data and privacy

- Reference photos must not show identifiable people's faces, readable licence plates, or house numbers combined
  with street names. Blur them before committing.
- **Strip EXIF metadata** (GPS!) from all images. CI checks it ([pipeline](../ci/pipeline.md)).

## 6. Review flow

Every new asset proposal gets an **IP check** in the issue before work starts (label `needs: ip-review`).
Reviewers use this checklist:

- [ ] No brand names, logos, slogans, trade dress or packaging replicas.
- [ ] Not a replica of a specific authored building, artwork or character.
- [ ] Fictional brands (if any) come from the shared catalogue.
- [ ] National symbols used only as ordinary objects, unaltered.
- [ ] References are cited, and committed files are own work or CC0/CC-BY, with EXIF stripped and people/plates blurred.

## 7. Takedown

If a rights holder believes something in the repository infringes their rights, they can open an issue or contact
the maintainers privately (see [MAINTAINERS.md](../../MAINTAINERS.md)). The maintainers will remove the material
from `main` within 7 days while the claim is assessed, and from future releases if confirmed.
