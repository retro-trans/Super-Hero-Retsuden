# Script translation brief

Game: Tokusatsu Bouken Katsugeki Super Hero Retsuden (Dreamcast, 2000). Chibi crossover of Toei/Ishinomori heroes:
Kamen Riders, Gorenger, JAKQ, Kikaider, Inazuman, Kyodain, Arashi, Robot Keiji K, Poitrine, Robocon and more. The
player leads a party of any five heroes through retold episodes. Tone: Saturday-morning tokusatsu, sincere heroics,
hammy villains, a lot of gags.

## Read first
1. `work/glossary/GLOSSARY.md` (names, terms, how each character talks). It is binding. If a name is not there, look in
   `characters.json`, `moves.json`, `terms.json`; if it is nowhere, pick a rendering and list it in your report.
2. Your sheets `work/source/sheets/sNNN.txt`, each one completely, before translating it.

## Sheet format
    == scene 1
    -- HERO speaks, one line set per hero
    8136 K| (Japanese line)
    ~    D| ...
    82d8 (name)| ...
`8136` is the line's key. `~` means the line is already translated elsewhere: context only, do not output it.
The word before `|` is who speaks:
- `K R A P M D F` = the same moment spoken by whichever hero leads the party. K Kirenger (Kyushu dialect, hearty, curry
  lover), R Robocon (childlike robot kid), A Amazon (broken speech, few articles, short words), P Poitrine (prim, ladylike,
  calls everybody Mr. or Miss), M cool swagger (Aorenger, V3, Big One), D ordinary upright male hero, F ordinary heroine.
  Give each a voice that can be recognised without the tag. Several lines with one tag in a row are successive bubbles.
- a name = that character; `actorN` = a party member or an extra whose name the tool could not tell: go by context.
- `box` = narration or system box; `place` = location caption (short, headline style, no full stop).
Scene order in a file is storage order, not always story order.

## Output
`work/translation/en/script/sNNN.txt`, UTF-8, one line per key, in sheet order:

    8136| Shocker combatmen, by golly!
Nothing else on the line, no Japanese anywhere, no notes (put those in your report). Every key that is not `~` must be there.

## Rules
- **Codes** such as `/W0016 /C04 /C00 /NAMER31 /NAME012 /WAZAR31,2 /WAZA005,1` stay, each exactly once, where they belong in the
  English sentence. `/NAMER..` becomes a hero's name and `/WAZAR..` a move's name when shown. `/C04Name/C00/N` at the start of a
  box is a speaker heading: translate the name, keep the codes including that `/N`.
- **Do not break lines.** The build wraps by pixel width. Ignore other `/N`.
- **Length.** A bubble holds 3 lines of about 25 letters; longer text goes to a second bubble. Aim for 70 characters, accept up
  to 130 when the line needs it. Never drop the end of a sentence or a fact to save space. `box` lines: up to about 200.
- One key in, one key out. Never merge or move content between lines: lines that are separate bubbles stay separate, and a
  sentence that runs over several bubbles has to read naturally when split at the same places.
- Letters: ASCII plus é – — … · ♪ × → ★ ☆ ♥ ō ū. Use straight quotes ' and ", three-dot `…`. No backslash. `/` only in codes.
- Japanese often leaves out subject and object: restore them, and check who does what to whom, above all in requests
  ("let me", "do it for me") and passives. Do not guess: read on in the scene.
- Never infer someone's gender from the name. If the glossary and scene do not tell, write around it.
- Spoken, lively English that a voice actor could say, not a gloss of the Japanese. Contractions are fine. No memes, no
  modern slang; it is set in the 1970s to 80s. Do not soften threats or villains; do not add profanity.
- Shouted move names, henshin calls and catchphrases: as in the glossary. Laughs and grunts of combatmen: as in the glossary.
- Kirenger's dialect: hearty rural warmth ("Well, I'll be!", "Reckon so."), light touch, always readable; no eye-dialect spelling.
- Vary nothing that is deliberately repeated; the same Japanese phrase from the same character gets the same English.

## How to work
Translate directly, by yourself, in passes over your files: do not call machine translation, do not write a script that
translates, do not spawn agents. Write each file in full with the Write tool (large files may be written in two or three
parts; append with a here-document). For every slice of about 80 lines check afterwards that the number of keys in and out is equal.
After each file run, from the project root:

    PYTHONUTF8=1 py -3.11 tools/check_tr.py NNN

and fix every error and sensible notes. Then reread the file against its sheet once: meaning, who does what to whom, voices,
typing errors. Fix what you find. Touch no files except your own `sNNN.txt`.

## Report (at the end, under 300 words)
Files done with lines done / lines expected; names or terms you had to invent (Japanese term -> English); keys you are unsure of
and why (at most 15, the most important first); anything that looks like a tool error.

## Program text (`work/source/sheets/exe.txt` -> `work/translation/en/exe.txt`)
Same rules, other format: `x04c4f8| English`, one line per `x......` key. Check with `PYTHONUTF8=1 py -3.11 tools/check_tr.py exe`; it measures
the windows: `title` one line of 436 px (about 42 letters), `brief` 5 lines of 526 px (about 250 letters in all), `goal` one line of 526 px
(about 50 letters), `body` 9 lines of 382 px, `card` 8 lines of 526 px. `title` texts are also drawn on the mission title cards:
make them sound like episode titles. In `body` texts put the headings on their own lines with `/N`: `From: Kamen Rider/NGroup: Shocker/NText…`
(登場作品 From, 所属 / 所属組織 Group, 支配組織 / 支配 Rules); `/N` is allowed only there.

## Recurring lines (use exactly these)
- As long as there is love, let us fight on! / Until our lives burn out!
- Go, heroes! Don't give up, heroes!
- X joined the party! / Got X! / X learned Y! / The box was empty. / This door won't open.
- You'll pay for this! / Blast! Cries of combatmen and names of things: see the glossary.
- The Japanese word order may force a fact into the neighbouring bubble: that is fine as long as both bubbles read well.
- Boxes with choices (a question and the options on their own rows): keep the `/N` in front of every option.
- Lines reused by several heroes (the sheet shows `~` for the others): word them so that they fit all of these voices.
