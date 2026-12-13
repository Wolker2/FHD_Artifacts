# FHD_Artifacts v0.9 (Space Rangers HD: A War Apart)

Readable BlockPar sources (`cfg/`), documentation (`docs/`), and build/verification scripts (`scripts/`).

## Changes in v0.8.25.4
- Removed `NoWear=1` on all 20 artifacts (native `ItemType=8` durability bar, battle wear, SB/PB repair).
- Added race-dependent usage wear (`ItemOwner`: Maloc > Peleng > People/Kling > Fei > Gaal/None).
- Added `ItemIsBroken` guards across all 20 artifacts, `FHDAF_Manager0813`, and `Main.dat` hooks.
- Added localized `Broken`, `BrokenInBattle`, and `BrokenInUse` strings (Rus + Eng).
