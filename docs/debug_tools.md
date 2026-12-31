# Debug tools

Setup and packages: see [translating.md](translating.md). Three things are not in this repository:

- `patch.py` and `release.py` use a checkout of [retro-trans-tools](https://github.com/retro-trans/retro-trans-tools): set `RETRO_TRANS_TOOLS` to its folder.
- The emulator tools use a [headless Flycast](https://github.com/headless-emu/flycast/tree/headless): set `FLYCAST_DIR` to its folder. `start_emu.ps1` also
  needs pow's private `flycast-ai` helper scripts.
- `work/playtests/` (reports, pictures, memory cards) and `work/source/` stay on pow's computer.

## Build and check
| Command | Does |
| --- | --- |
| `py -3.11 tools/setup.py` | checks and extracts the disc, exports the Japanese, restores the editable English; with `graphics` it draws the English pictures and the staff roll |
| `py -3.11 tools/build.py` | builds `work/output/v<version>/` from the original tracks and the translation |
| `py -3.11 tools/verify.py work/output/v0.8.0` | reads the disc back and compares every record |
| `py -3.11 tools/fontsim.py check work/output/v0.8.0` | simulates the text from the disc: every glyph against the font file, every line against its window, 10 s. Run it after any change to font, widths or text |
| `py -3.11 tools/fontpairs.py BUILD LIST.json OUT` | compares game screenshots with the simulation, pixel by pixel; LIST holds [screenshot, font, line pitch, text] |
| `py -3.11 tools/check_tr.py` | text checks: codes, letters, widths |
| `py -3.11 tools/check_roundtrip.py` | unpacks and repacks the original archives: must be identical |
| `py -3.11 tools/gfx.py check` | the same for textures |
| `py -3.11 tools/patch.py work/output/v0.8.0` | makes the `.dcp` and proves it on a clean copy (GDI and CUE/BIN). The patch holds only differences, no whole file of the game. Needs about 8 GB for a while; `--tmp DIR` uses another drive |
| `py -3.11 tools/release.py BUILD OUT --app Retro-Trans.exe` | makes the files of a release and tests them with Retro Trans Automatic. Needs 12 GB. Uploads nothing |
| `py -3.11 tools/strip_jp.py` | writes the `*.en.json` copies that may be committed |

## Test discs
Give `build.py` its own folder and one or more switches:

- `--start=NNN` plays script NNN, with its maps, as the first mission. Script numbers start at 0: case 013 is script 12.
- `--win` solves the first mission when its first event ends: the quickest way to the save screen.
- `--say=TEXT` puts one text in every line of the first mission; `--ask` puts a hero name in every option of the `--start` script.
- `--roll` shows the staff roll in place of the opening movie.
- `--unlock` opens the whole Character Index. Never use a save made with it.

In Git Bash, set `MSYS_NO_PATHCONV=1` when TEXT holds codes such as `/NAMER00`.

## Emulator
    powershell -ExecutionPolicy Bypass -File tools\start_emu.ps1 SESSION_DIR BUILD_DIR [CARD.bin]
    py -3.11 tools/play.py SESSION_DIR OUT.png "advance 600; press START 4; advance 240; shot"

Run the first one in the background and wait for `ready` in `SESSION_DIR/out.txt`. No window, no sound. `shot`s of one call end up
on one sheet; single pictures stay in the folder named in `out.txt`. Close it with the command `quit`.

- `CARD.bin` is a memory card, named `T20601M_vmu_save_A1.bin`. Copy it only **after** `quit`: a copy made earlier is incomplete
  and the game then says "The file could not be read."
- New game to the first mission: START through the movie and title, A through the menus, START to confirm the party and the items.

## Playtest tools
- `tools/start_emu.ps1` runs `tools/emu_run.py` with the commands of `tools/emu.lua`. Several commands go on one line, split by `|`:
  `advance N`, `press A+B 4`, `shot`, `save N`, `load N`, `read ADDR SIZE COUNT`, `poke ADDR SIZE VALUE` (SIZE in bytes, ADDR as
  `0x...`), `freeze`, `thaw`, `cheat hero` (full HP), `cheat enemy` (enemy HP 1), `cheat off`, `cheats`. Cheats change the running
  console only.
- `tools/bot.py` sends steps and puts the pictures on a sheet. `tools/game.py SESSION state | map` shows who stands where; its
  `Game` class walks and fights.
- In a run folder: `add.py` files a frame in the gallery, `ex.py` plays a mission by itself, `loss.py` waits for a defeat.
- In `work/playtests/super-hero-retsuden-20261231-b/` there are more: `party.py` goes from the case list to the field, `sweep.py` walks
  every tile until something happens, `ex.py ... bomb` also hits objects, `talk.py` plays on until nothing more happens, `lst.py` makes a
  sheet with one picture for each step, `check.py FROM TO OUT` shows filed pictures with their labels. Run it before writing the report.

## Memory
- `py -3.11 tools/ramdump.py FILE.state OUT.bin`: main memory out of a saved state (`save N`).
- `py -3.11 tools/ramcheck.py SESSION BUILD SCRIPT`: is the loaded script still intact? Differences at the start are the cast list.
- `py -3.11 tools/sh4dis.py 8c02b074:8c02b0ec` disassembles, `--refs ADDR` finds who uses an address, `tools/asm.py` lists callers.

| Address | Holds |
| --- | --- |
| `8CA10000` | loaded script |
| `8CA7B000` | font, hooks and strings of the patch |
| `8C060144` | MTEX member of the current map |
| `8C11DA2C` | pointer to the mission's scene list |
| `8C11DA38` | current scene |
| `8C02B074` | changes the map |
| `8C118F40` | characters, 88 bytes each: +0 id, +4 object, +16h side, +40h max HP, +42h HP |
| `8C11A6AC` | pointer to the map: width, height, then one u32 per tile |
| `8C066C6C` | mission records, 68 bytes each |
| `8C068C30` | name table |
