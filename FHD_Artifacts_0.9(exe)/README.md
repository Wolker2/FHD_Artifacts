# FHD_Artifacts v0.9 (Space Rangers HD: A War Apart)

Readable BlockPar sources (`cfg/`), documentation (`docs/`), and build/verification scripts (`scripts/`).

## Highlights (v0.9)
- 20 unique artifacts (Rus + Eng), including Artefactorium (20).
- Native `ItemType=8` durability + race & Tech-scaled work-trigger wear (`-1`) across all 16 wearable artifacts (4 exempt with `NoWear=1`: Dark Contract, Diplomatic Mask, Pirate Contractor, Shard of Eternity).
- `ItemIsBroken` guards across all wearable artifacts, `FHDAF_Manager0813`, and `Main.dat` hooks.
- Cross-mod `<TextData3>` synergy slot appended to all 20 artifact descriptions (`CustomArtTextData(..., 3)` untouched).

## Build
```bash
python3 scripts/build_v08251.py
```
