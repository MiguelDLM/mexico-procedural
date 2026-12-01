<!-- One PR per issue/asset. CI/workflow changes go in a separate PR. -->

## What and why

Closes #

## Type
- [ ] New asset
- [ ] Asset change (version bumped in `asset.toml` per SemVer rules)
- [ ] Core / Blender add-on / tools
- [ ] Fonts
- [ ] Docs / translation

## Checklist
- [ ] Every commit is signed off (`git commit -s`) — DCO.
- [ ] `python -m tools.check` passes locally (paste the summary below).
- [ ] No `.blend` files, no third-party copyrighted material, no real brands/logos/liveries.
- [ ] References listed in `[[references]]`; estimates marked as `estimate`.
- [ ] Committed images: own work or CC0/CC-BY, EXIF stripped, people and plates blurred.
- [ ] Parts that move/detach/collide independently are separate parts (game-readiness spec).
- [ ] Bug fix includes a test that fails without the fix.

## Checks run
```
(paste output of python -m tools.check)
```

## AI assistance
- [ ] None
- [ ] Yes — tool(s): ______ . I reviewed and understand all of it, and added an `Assisted-by:` trailer.

## Screenshots / renders (optional)
