# Fixing a line, or making another language

You need Windows, your own disc dump, and about 4 GB of free space. The commands were tested in PowerShell with Python 3.11.

## Set up

1. Install the packages, and [ffmpeg](https://ffmpeg.org/) so that it runs from the command line:

       py -3.11 -m pip install numpy opencv-python pillow capstone fonttools

2. The lettering in pictures uses `NotoSansJP-VF.ttf` and `NotoSerifJP-VF.ttf` from `C:\Windows\Fonts`. Windows 11 has them. If yours does not,
   install Noto Sans JP and Noto Serif JP as variable fonts.
3. Put the disc in the main folder under these exact names. `setup.py` checks the three tracks and stops if they are another version.

       Tokusatsu Bouken Katsugeki Super Hero Retsuden (Japan).cue
       Tokusatsu Bouken Katsugeki Super Hero Retsuden (Japan) (Track 1).bin
       Tokusatsu Bouken Katsugeki Super Hero Retsuden (Japan) (Track 2).bin
       Tokusatsu Bouken Katsugeki Super Hero Retsuden (Japan) (Track 3).bin

4. Prepare the working files:

       py -3.11 tools/setup.py             # extract the disc, export the Japanese, restore the English
       py -3.11 tools/setup.py graphics    # draw the English pictures and the staff roll, once

## Edit

| What | Where |
| --- | --- |
| Dialogue | `work/translation/en/script/sNNN.txt`. NNN starts at 0, so mission 1 is `s000.txt` |
| Orders, profiles, items, messages | `work/translation/en/exe.txt` |
| Names of characters and moves | `work/glossary/characters.json` and `moves.json` |
| Staff roll | `work/translation/en/movies.en.json`, then `setup.py graphics` |
| Words in pictures | `tools/gfx_ui.py`, then `setup.py graphics` |

Each line is `KEY| English`. Change only the English. Keep the codes, such as `/C04` or `/NAMER00`: [formats.md](formats.md) explains them.
Do not break lines yourself, because the build does it by pixel width.

To see the Japanese beside the English:

    py -3.11 tools/review.py sheet 4       # writes work/source/review/s004.txt

Voices, spelling and recurring lines are in the [translator brief](translator_brief.md), names in the [glossary](../work/glossary/GLOSSARY.md),
and the review steps in the [reviewer brief](reviewer_brief.md).

## Check and build

    $env:PYTHONUTF8 = 1
    py -3.11 tools/check_tr.py 4                     # codes, letters and widths of one script; no number = all
    py -3.11 tools/build.py                          # the English disc, in work/output/v0.1.2
    py -3.11 tools/verify.py work/output/v0.1.2      # reads the disc back and compares every record
    py -3.11 tools/fontsim.py check work/output/v0.1.2    # every text against its window

The build is a playable `.cue` with its tracks. Built from unchanged text, Track 3 of 0.1.2 has the SHA-256
`332543a62a7fde07a4dfe09b1b28201a84e77898e7adabc82b0b00a3a7b75e4e`. For a new version, change `VERSION` in `tools/build.py` first.
`tools/patch.py` makes the `.dcp` patch and needs one more download: see [debug_tools.md](debug_tools.md).

## Before you commit

    py -3.11 tools/strip_jp.py

This saves your edits in the `*.en.json` files, which are the ones git keeps. The `.txt` files stay on your computer.
**Never commit Japanese script text.** Names and menu terms are fine.

## Another language

Replace the English in the same files. The font holds the letters listed at the top of `tools/vwf.py`; other letters have to be added there.
Text in pictures is English in `tools/gfx_ui.py`.
