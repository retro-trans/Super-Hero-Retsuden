# Changelog

## 0.8.0 (2026-12-31)
First public release. The game is the same as 0.1.2, byte for byte.

- The patch works with Retro Trans Automatic.
- README, licenses and `docs/translating.md`.
- New: `tools/setup.py` prepares a fresh copy of the repository from your own disc. `tools/release.py` makes and tests the release files.
- `tools/start_emu.ps1` finds Flycast through `FLYCAST_DIR`.

## 0.1.2 (2026-12-31)
New font. Not released. Saves from 0.1.0 and 0.1.1 load.

- All text the game writes itself (dialogue, orders, lists, profiles, battle windows) is now in Fusion Pixel 10 px at double size.
  Words that are part of a picture keep their lettering.
- Line breaks were worked out again for the new widths.
- Three quiz questions reworded to fit (mission 61).
- Three lines that ran out of their speech bubble now break (missions 17 and 36).
- New: `tools/fontsim.py` and `tools/fontpairs.py` simulate the text from the finished disc and compare it with the game.

## 0.1.1 (2026-12-31)
Fixes from the first playtest (report kept locally). Not released. Saves from 0.1.0 load.

- Player Select: the side banner now says AKARENGER, like the name plate (B01).
- Ellipses sit on the line instead of at mid-height (B02).
- "Use" and "Cancel" line up with the words beside them in the battle windows (B03).
- "Is this Party OK?": the last letter of "this" is no longer cut off (B04).
- Small font in the status, item and special windows: the tails of g, p and y are no longer cut off (B05).

## 0.1.0 (2026-12-31)
First English build. Not released.

- All dialogue, choices, missions, items, moves, profiles and system messages in English.
- Variable-width English font.
- Menus, title, mission cards, name plates and the signs in the maps redrawn in English.
- English staff roll.
- Long dialogue goes on to a second bubble at the end of a sentence or clause.
- The script buffer is 32 KB larger, for the longest script.

Known limits: see `docs/coverage.md`. Not tried on real hardware.
