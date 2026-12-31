# Coverage, v0.8.0

Translation and play testing are counted separately. The game in v0.8.0 is the same as in v0.1.2, byte for byte.

## Translation

| Source | Total | English | Left |
| --- | --- | --- | --- |
| Scenario text records (121 scripts) | 42,256 | 42,250 | 6 with no words (4 lone `/X` codes, 2 blanks) |
| Strings in the program | 905 | 895 | 10 placeholder item names that no item uses (`x055c70` to `x055d00`) |
| Graphics with Japanese text | 574 textures | 574 | 0 |
| Signs in the 3D maps | 5 images | 5 | 0 |
| Movies | 54 | 1 replaced, 53 reviewed | 0, see `movies.md` |

`tools/verify.py` reads all of this back from the finished disc and compares it by ID: no errors.
Script text went through an accuracy review, an editorial review and a final proofreading.

### Names to confirm
Tankuda, Alien Robot, Daikirai, Taihon, Shadow Ruler, BAD (organisation), "Chesto!", Umiyama, Kigan, move 130, Nuclear Limiter.
No reliable English or reading was found for these.

### Oddities of the original, kept
- Script 110: the bomb is said to blow in 5 minutes or in 2, depending on the hero who speaks.
- Script 49: the same place is called a plant and an institute.
- Script 109 (`0bde`, `0116`) and 107 (`4632`): leftover test lines.
- Script 116 (`1810`): the original calls soldier No. 380 "360" once; the English says 380 everywhere.
- "Item Use" and "Special Use": the game sets two pictures side by side, so the word order is fixed.

## Play testing
Headless Flycast. "Patched" is a disc made by applying the finished `.dcp` to a clean original.

| What | Disc | Result |
| --- | --- | --- |
| Boot, opening, title, menus | patched | good |
| Load an ordinary save, headquarters, sighting list, profile, case files, case list | patched | good |
| Mission 13: sortie, title card, dialogue, start of the first battle | patched | good |
| Mission 1 from start to boss, defeat and Game Over | v0.1.0 before the last rebuild | good |
| Save after a solved mission, new cases arriving | test build that solves mission 1 early | good |
| Choice boxes: yes/no and its branch, 9-row quiz, 10-row menu, hero names as options | test builds | good |
| Hero and move names inside text | test build | good |
| Largest script (114) loads and plays | test build | good |
| Signs: Tokyo Game Show stage, STOP, KEEP OUT | test builds | good |
| Staff roll to the end, and skipped | test build | good |
| Playtest: missions 1, 13 and 107 from start to end, saves, new heroes joining, soft reset, defeat, every menu open by then | v0.1.0 | 5 small faults, fixed in v0.1.1 |
| The same five places, first scenes of missions 2, 13 and 107, old saves, saving, defeat, Game Over at 100%, Exit, File Load | v0.1.1 | good |
| Second playtest: missions 2, 3 and 4 from start to end, code lock with wrong and right code, defeat, soft reset, saves, new Sighting List profiles | v0.1.1 | good, no fault found |
| New font: orders, case list, briefing, profile, Item Equip, speech, status, item and special windows, start of mission 5; old save loaded | v0.1.2 | good, 19 texts equal to the simulation to the pixel |
| Mission 5 from start to end, save, orders 6; the same scenes compared with v0.1.1 | v0.1.2 | good, no fault found |
| New font: quiz question with cursor, narration, place name, all characters but `/` and the backquote | v0.1.2 test builds | good, 7 texts equal to the simulation to the pixel |

The reports and pictures in `work/playtests/` are not in the repository.

**Not tested:** missions other than the ones above from start to end; the real ending of the story (the staff roll was shown in
place of the opening movie); the choice in a speech bubble (script 44, `0592`); missions 1, 13 and 107 to their
end on v0.1.1 itself (they were finished on v0.1.0); missions 1 to 4, 13 and 107 again on v0.1.2; real hardware.
