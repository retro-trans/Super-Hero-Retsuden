# Tokusatsu Bouken Katsugeki Super Hero Retsuden — translation project

An English translation of **Tokusatsu Bouken Katsugeki Super Hero Retsuden** (Dreamcast, Banpresto, 2000), and the tools it is built with.
It supports the Japanese release, **T20601M V1.005**.

## Contribute

The whole game is translated, but no human has proofread it yet, and only 7 missions have been played to the end in English.
To help with proofreading, playtesting or bug reports, on this project or the next one, please join the Discord:

**[discord.gg/nZBZfTDfCP](https://discord.gg/nZBZfTDfCP)**

The parts that most need a player are listed under [Status](#status).

## Play it

The latest release is **[v0.8.0](https://github.com/retro-trans/Super-Hero-Retsuden/releases/tag/v0.8.0)**, the first public version. It covers:

- All dialogue, choices and narration: 42,256 text records in 121 scripts.
- Missions, items, moves, profiles and system messages: 895 strings in the program.
- Text in pictures: title, menus, mission cards, name plates and the signs in the maps.
- The staff roll. Recorded voices stay in Japanese and have no subtitles.
- A proportional English font.

### Apply

The easiest way is [Retro Trans](https://github.com/retro-trans/retro-trans-tools/releases/latest):

1. Keep your Japanese `.cue` and its three `.bin` tracks together in one folder. You need about 12 GB of free space while it works.
2. Open **Automatic**, click **Refresh catalog** and select the `.cue`.
3. Choose **Latest**, the format **GDI**, and a new output folder. Click **Patch**.
4. Open the new `.gdi` in your emulator.

To patch without the catalog, download the `.dcp` from the release and use the **DCP** tab with the same `.cue`.

| Platform | Edition | Required input | Patch |
| --- | --- | --- | --- |
| Dreamcast | Japan (T20601M V1.005) | Original `.cue` + three matching `.bin` tracks | `Super-Hero-Retsuden-English-v0.8.0.dcp` |

Your tracks must match these values:

| Track | Size | SHA-1 |
| --- | --- | --- |
| Track 1 | 705,600 bytes | `e6a9667853defde8f71824258790fbc840fd6fbb` |
| Track 2 | 2,302,608 bytes | `1312a9ce85a306e731945dc0e97a047b2a7c6187` |
| Track 3 | 1,185,760,800 bytes | `569e3d4253830dad13255b5d99ee96b6a5fc5002` |

**Start the English game from a cold boot.** Emulator save states from another version keep the old program in memory. Saves from the
Japanese version have not been tested, so back up your memory card first.

## Check the translation

After the first setup command [below](#translate-it), this writes the Japanese beside our English, with the speaker, for one script:

```powershell
py -3.11 tools/review.py sheet 4     # mission 5, in work/source/review/s004.txt
```

Without a number it writes all 121 scripts. The Japanese script comes from your own disc and is not in this repository.

## Translate it

To fix a line, or to take the game into another language, start with **[docs/translating.md](docs/translating.md)**.

Put your disc dump in this folder, then:

```powershell
py -3.11 tools/setup.py                        # check and extract the disc, restore the editable text
py -3.11 tools/setup.py graphics               # draw the English pictures and the staff roll, once
#   edit work/translation/en/script/sNNN.txt
py -3.11 tools/check_tr.py                     # check codes, letters and widths
py -3.11 tools/build.py                        # build the disc in work/output/v0.8.0
py -3.11 tools/verify.py work/output/v0.8.0    # read the disc back and check it
py -3.11 tools/strip_jp.py                     # save the edits in the files that git keeps
```

## What is here

| Path | Contents |
| --- | --- |
| [docs/translating.md](docs/translating.md) | **start here**: setup, how to edit lines, how to build |
| [docs/translator_brief.md](docs/translator_brief.md) | style rules and how each hero talks |
| [docs/reviewer_brief.md](docs/reviewer_brief.md) | how the script was reviewed |
| [docs/debug_tools.md](docs/debug_tools.md) | every tool, test discs and memory addresses |
| [docs/formats.md](docs/formats.md) | file formats, the font, and what the patch changes in the game |
| [docs/coverage.md](docs/coverage.md) | what is translated and what has been tested |
| [docs/movies.md](docs/movies.md) | review of all 54 movies |
| [tools/](tools) | extraction, build, checking, patch and playtest tools |
| [work/translation/en/](work/translation/en) | the English translation |
| [work/glossary/](work/glossary) | names, moves and terms |
| [work/ui/](work/ui) | labelled screenshots, coordinates and font checks |
| [BASE_RULES.md](BASE_RULES.md) | general rules for a project like this |
| [CHANGELOG.md](CHANGELOG.md) | every version and what changed |
| [LICENSE.md](LICENSE.md) | what you may do with the tools and the translation |

## Using these tools

You need Windows, Python 3.11 and [ffmpeg](https://ffmpeg.org/):

```powershell
py -3.11 -m pip install numpy opencv-python pillow capstone fonttools
```

The tools read your disc dump and never change it. The English copy goes to `work/output`. Making the `.dcp` patch and running the playtest
tools takes extra programs, listed in [docs/debug_tools.md](docs/debug_tools.md). You do not need them to build and play.

## Do not sell this

This patch is free. Do not sell it, and do not sell anything made with it: no pre-patched discs or images, no loaded memory cards or
consoles, no paywalled downloads.

You are welcome to fork it, fix it, or translate it into another language, for noncommercial use and with credit. The tools are under
[PolyForm Noncommercial 1.0.0](LICENSE-TOOLS.md). The English text, docs and patches are under [CC BY-NC 4.0](LICENSE-TEXT.txt).
[LICENSE.md](LICENSE.md) says what each one covers.

It is an unofficial fan translation. The game belongs to its owners, including Ishimori Production, Toei and Banpresto. This repository has
no disc image and no Japanese script. You need your own copy of the game.

## Credits

| Role | |
| --- | --- |
| Project lead | pow |

Translation, tools, reverse engineering and the playtests so far were done with Claude (Anthropic), directed by pow. The translation is
machine-produced and then edited by machine passes.

Fonts, all under the SIL Open Font License 1.1: [Fusion Pixel Font](docs/licenses/fusion-pixel/OFL.txt) by TakWolf for the game's text, and
[Noto Sans JP](docs/licenses/OFL-NotoSansJP.txt) and Noto Serif JP for lettering in pictures.

Testing used [Flycast](https://github.com/flyinghead/flycast).

## Status

| | |
| --- | --- |
| Translation | all 42,256 script records, 895 program strings, 574 textures, 5 map signs and the staff roll |
| Human proofreading | not started. The script has had three machine passes: accuracy, editing, proofreading |
| Playtesting | partial, in Flycast only |

**Played to the end in English:** missions 1 to 5, 13 and 107, with saving, loading, losing a battle and Game Over. Mission 5 was finished
with the font of this release, the others on earlier test builds.

**Not played yet:** all other missions, the real ending, one choice that appears inside a speech bubble, and anything on a real Dreamcast.
The patch makes the main program larger, so tests on a console are especially welcome: [docs/formats.md](docs/formats.md) lists the risks.

**Names to confirm:** we found no reliable English for about a dozen names. They are listed in [docs/coverage.md](docs/coverage.md#names-to-confirm).
Staff names use the usual reading of their characters, so some may be wrong.

[CHANGELOG.md](CHANGELOG.md) lists every version.
