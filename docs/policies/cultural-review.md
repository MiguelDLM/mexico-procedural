# Cultural review

The point of this library is to make Mexico look **like Mexico**, in its diversity, not like a postcard or a
caricature. A taco stand in Monterrey, a *tianguis* in Oaxaca and a *puesto* in Mérida differ; Infonavit houses in
Sonora and in Puebla differ.

## When it is required

- Every **new asset** before it reaches `status = "stable"`.
- Every new **regional preset or variant**.
- Any change to names, descriptions or tags that carry cultural meaning.

## Who reviews

Regional reviewers listed in [MAINTAINERS.md](../../MAINTAINERS.md#cultural-reviewers-by-region), ideally people
who live or have lived in the region. During Stage 1 the founding maintainer reviews and marks the asset
`needs: cultural-review` for a second look once reviewers exist.

## Checklist

- [ ] **Recognisable**: someone from the region would recognise the object/building as real and current (or as a
      correctly dated period piece).
- [ ] **Not a stereotype**: no sombrero-and-cactus shorthand, no "sepia filter" dirt as default, no mockery of
      poverty. Wear, rust and improvisation are parameters, not the default identity of everything.
- [ ] **Regional accuracy**: regions in `asset.toml` are justified; variants that only exist in one area are presets
      tagged with that region.
- [ ] **Names**: `name.es` uses the most common term; regional synonyms are in `tags` (e.g. *banqueta/acera*,
      *camión/micro/pesero/combi*, *tienda/tiendita/miscelánea/abarrotes*).
- [ ] **Sacred and community symbols** (altars, ofrendas, religious images, indigenous designs) are treated with
      respect, designed generically, and reviewed by someone from the community concerned when they come from a
      specific people's tradition.
- [ ] **Language**: Spanish text on signs is correct (accents, ñ); texts in indigenous languages are only added with a
      speaker's review.

## Disagreements

Regional experiences differ; the usual answer is **another preset**, not a winner. If a disagreement is about
whether something is offensive, the more cautious option wins until the maintainers decide.
