# Movies

All 54 Sofdec clips (`*.SFD`) on the disc were inventoried. Only the staff roll carries Japanese text.

## How they were reviewed
- **Picture:** a sheet of frames from every clip, and denser sheets for `A`, `CHOUJIN` and `A2`.
- **Sound:** two local speech recognition models (Whisper large-v2 and large-v3) over the sound track of every clip that has
  one (53). Apart from a few unlikely one-off guesses they returned only the stock phrases these models give for music
  and effects. This is strong evidence that there is no speech, but nobody has listened to all of them. Battle cries are not subtitled.

| Clip | Pictures | Seconds | Content | Result |
| --- | --- | --- | --- | --- |
| A | 1920 | 64.0 | prologue scene, no text | reviewed, nothing to translate |
| A2 | 4200 | 140.0 | staff roll | **replaced, English** |
| CHOUJIN | 3600 | 120.0 | opening movie, no Japanese text | reviewed, nothing to translate |
| FBM_00 | 128 | 4.3 | special-move clip | reviewed, nothing to translate |
| FBM_01 | 44 | 1.5 | special-move clip | reviewed, nothing to translate |
| FBM_02 | 128 | 4.3 | special-move clip | reviewed, nothing to translate |
| FBM_03 | 72 | 2.4 | special-move clip | reviewed, nothing to translate |
| FBM_04 | 484 | 16.1 | special-move clip | reviewed, nothing to translate |
| FBM_05 | 270 | 9.0 | special-move clip | reviewed, nothing to translate |
| FBM_06 | 728 | 24.3 | special-move clip | reviewed, nothing to translate |
| FBM_07 | 234 | 7.8 | special-move clip | reviewed, nothing to translate |
| FBM_08 | 320 | 10.7 | special-move clip | reviewed, nothing to translate |
| FBM_09 | 326 | 10.9 | special-move clip | reviewed, nothing to translate |
| FBM_10 | 608 | 20.3 | special-move clip | reviewed, nothing to translate |
| FBM_11 | 304 | 10.1 | special-move clip | reviewed, nothing to translate |
| FBM_12 | 308 | 10.3 | special-move clip | reviewed, nothing to translate |
| FBM_13 | 78 | 2.6 | special-move clip | reviewed, nothing to translate |
| FBM_14 | 402 | 13.4 | special-move clip | reviewed, nothing to translate |
| FBM_15 | 204 | 6.8 | special-move clip | reviewed, nothing to translate |
| FBM_16 | 120 | 4.0 | special-move clip | reviewed, nothing to translate |
| FBM_17 | 154 | 5.1 | special-move clip | reviewed, nothing to translate |
| FBM_18 | 264 | 8.8 | special-move clip | reviewed, nothing to translate |
| FBM_19 | 364 | 12.1 | special-move clip | reviewed, nothing to translate |
| FBM_20 | 230 | 7.7 | special-move clip | reviewed, nothing to translate |
| FBM_21 | 48 | 1.6 | special-move clip | reviewed, nothing to translate |
| FBM_22 | 234 | 7.8 | special-move clip | reviewed, nothing to translate |
| FBM_23 | 188 | 6.3 | special-move clip | reviewed, nothing to translate |
| FBM_24 | 216 | 7.2 | special-move clip | reviewed, nothing to translate |
| FBM_25 | 182 | 6.1 | special-move clip | reviewed, nothing to translate |
| FBM_26 | 128 | 4.3 | special-move clip | reviewed, nothing to translate |
| FBM_27 | 188 | 6.3 | special-move clip | reviewed, nothing to translate |
| FBM_28 | 226 | 7.5 | special-move clip | reviewed, nothing to translate |
| FBM_29 | 266 | 8.9 | special-move clip | reviewed, nothing to translate |
| FBM_30 | 278 | 9.3 | special-move clip | reviewed, nothing to translate |
| FBM_31 | 136 | 4.5 | special-move clip | reviewed, nothing to translate |
| FBM_32 | 274 | 9.1 | special-move clip | reviewed, nothing to translate |
| FBM_33 | 442 | 14.7 | special-move clip | reviewed, nothing to translate |
| FBM_34 | 114 | 3.8 | special-move clip | reviewed, nothing to translate |
| FBM_35 | 164 | 5.5 | special-move clip | reviewed, nothing to translate |
| FBM_36 | 84 | 2.8 | special-move clip | reviewed, nothing to translate |
| FBM_37 | 116 | 3.9 | special-move clip | reviewed, nothing to translate |
| FBM_38 | 118 | 3.9 | special-move clip | reviewed, nothing to translate |
| FBM_39 | 164 | 5.5 | special-move clip | reviewed, nothing to translate |
| FBM_40 | 278 | 9.3 | special-move clip | reviewed, nothing to translate |
| FBM_41 | 88 | 2.9 | special-move clip | reviewed, nothing to translate |
| FBM_42 | 158 | 5.3 | special-move clip | reviewed, nothing to translate |
| FBM_43 | 128 | 4.3 | special-move clip | reviewed, nothing to translate |
| FBM_44 | 224 | 7.5 | special-move clip | reviewed, nothing to translate |
| FBM_45 | 80 | 2.7 | special-move clip | reviewed, nothing to translate |
| FBM_46 | 96 | 3.2 | special-move clip | reviewed, nothing to translate |
| FBM_47 | 114 | 3.8 | special-move clip | reviewed, nothing to translate |
| FBM_48 | 218 | 7.3 | special-move clip | reviewed, nothing to translate |
| FBM_49 | 150 | 5.0 | special-move clip | reviewed, nothing to translate |
| TGSEND | 315 | 10.5 | English card (Battle! / Coming Soon!) | reviewed, nothing to translate |

## Staff roll (`A2.SFD`)
Text: `work/translation/en/movies.en.json`. Build: `py -3.11 tools/movies.py`, then `tools/build.py`.

- The black area is redrawn, the letters over the film strip are painted out, and the small title logo on the strip is English.
  Fades, page times, picture count (4200) and file size (82,167,808 bytes) are the original's.
- Over bright moving pictures a faint smudge can stay where a Japanese letter crossed the edge of a picture.
- Names of people are in the usual reading of their characters. The disc gives no reading, so some may be wrong.
- **The last video pack must hold the sequence end code `00 00 01 B7`, directly behind the last picture.** Without it, or with a
  long empty stretch before it, the player waits forever on a black screen. `tools/sfd.py` keeps the original's last pack and
  pack layout for this reason. An early build had this fault.
- Watched in game from start to end: goes on to the title. START in the middle skips it.
- This clip makes up 18.2 MB of the 32.5 MB patch.

## Voices outside the clips (`ADX.AFS`)
0-75 music, 76-238 the 163 spoken encyclopedia entries, 239 and up shouts and effects. The spoken entries say what the profile
page shows in English, so they need no subtitles. Shouts are not subtitled.
