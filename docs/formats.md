# Formats and changes to the program

Source: GD-ROM T20601M V1.005 (2000-07-02), region J. SHA-1 of the tracks:

    Track 1  e6a9667853defde8f71824258790fbc840fd6fbb
    Track 2  1312a9ce85a306e731945dc0e97a047b2a7c6187
    Track 3  569e3d4253830dad13255b5d99ee96b6a5fc5002

## Files
- **FAR archives** (`tools/far.py`): table of (sector, size), 2048-byte sectors. Members may be packed (`tools/lz.py`).
- **SCENARIO.FAR** (`tools/scn.py`): one script per mission. Op 0 ends an event with a result: 0 normal, 1 mission solved, 2 change
  of scene. Op 5 goes to a scene of the mission.
- **MAP.FAR**: member 321 + n lists the scenes of mission n, 16 bytes each from offset 16; the first halfword is the MTEX member.
- **MTEX.FAR** (`tools/gfx_maps.py`), **GRAPH.FAR** (`tools/gfx.py`): textures.
- **SFD** (`tools/sfd.py`): see `movies.md`.
- Text codes: `/N` new line, `/X` end, `/P` new page, `/Wnnnn` typing speed, `/Cnn` colour, `/NAMERnn` `/NAMEnnn` hero names,
  `/WAZARnn,d` `/WAZAnnn,d` move names.

## Font
Fusion Pixel 10 px, proportional Latin, release 2026.11.10 (`tools/fonts/fusion10`), SIL Open Font License 1.1; notices of it and of the
fonts it is made from are in `docs/licenses/fusion-pixel`. An English letter is the two-byte unit `85xx`; in scripts it takes one byte.

- Every pixel of the font is drawn as 2x2 pixels, fully on or off. Only whole multiples are sharp.
- 10 px and not 12 px: at double size the 12 px font is too wide for 18 choice rows and 37 menu texts.
- Two changes to the font's own spacing: a space is 4 wide instead of 5, and the ellipsis is three full stops 3 apart, on the line.
- `\` in a text is drawn as `/`.
- The big font (24-pixel cell) serves speech, orders, lists and profiles; the small one (20-pixel cell) the battle windows and Item Equip.
  Both hold the same letters. A battle window is 20 pixels wide per letter, so its text always fits.
- A speech bubble holds 250 px by 3 lines. Lines are 28 px apart in speech, 32 in orders and profiles, 24 in briefings.

Check it with `py -3.11 tools/fontsim.py check work/output/v<version>`; pictures in `work/ui/fusion`: `sim_glyphs.png`, `sim_tightest.png`
(fullest text of every window) and `sim_vs_game.png` (simulation, game, differences). Words that are part of a picture (menus, buttons,
name plates) are drawn in Noto Sans JP and Noto Serif JP, as is the staff roll in Noto Sans JP (`docs/licenses/OFL-NotoSansJP.txt`).

## What the patch changes on the console
| Change | Why | Risk on real hardware |
| --- | --- | --- |
| `1ST_READ.BIN` grows from 885,828 to 1,053,888 bytes, same place on the disc | English strings, font, hooks | room ends at 1,193,984 bytes; the build stops if it is passed |
| Font and strings live at `8CA7B000`-`8CAB8000` | this part of the font copy (level-2 kanji) is never used | low; needs all text to be free of those characters, which it is |
| Small font samples its full 20-texel cell: `add #19` becomes `add #20` at `8C029A34` and `8C029A3A` | the bottom row of every letter was lost | two constants in the drawing routine; no extra memory or time |
| Script buffer moved from `8CA18000` to `8CA10000`, 128 KB to 160 KB | script 114 is 133 KB | checked in battle and across scenes; literal at `8C02AC6C` |
| `SCENARIO.FAR` moved to LBA 45600 | it outgrew its place | seeks are longer; the area is empty padding in the original |
| `A2.SFD` re-encoded, at most 15 KB later than the original at any picture | English staff roll | buffer use is close to the original's; not proven on a drive |

**None of this has been tried on a real Dreamcast.** Everything stays inside the console's normal 16 MB of memory and the size of
a GD-ROM. The changed sectors carry correct check sums.
