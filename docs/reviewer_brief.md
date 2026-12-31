# Brief for reviewers

Read first: the style and voice rules in `docs/translator_brief.md`, and `work/glossary/GLOSSARY.md` (locked: never "correct" a name to another spelling; if one looks wrong, report it).
Read the side-by-side sheets `work/source/review/sNNN.txt` from top to bottom in scene order. Each line is

    0b8c K ~s001:35c4| Japanese        key, speaker (K R A P M D F = the hero who leads: Kirenger, Robocon, Amazon, Poitrine, male, dark/robotic male, female)
      = English

`x3` = this wording is used in 3 places, so it must fit all of them. `~s001:35c4` = the text lives in another file and is reused here.
"-- X speaks, one line set per hero" = the same moment written once per hero; only one set is ever shown, so do not read K, R, A... as a conversation.
Speaker names in the sheets come from an automatic trace and are sometimes wrong: trust the scene.

## How to hand in corrections
Never edit `work/translation/en/script/`. Write one file per script, only if there is something to correct: `work/translation/en/review/STAGE/sNNN.txt`

    # reason in a few words
    0b8c| the complete new English line, with every control code of the old one

- Correcting a line marked `~` or `x3` with its own key: a `~` line then gets its own wording here and the other places stay as they are. That is the right way when the shared wording does not fit this scene.
- Keep control codes (`/C04...`, `/NAMERnn`, `/WAZARnn,d`, `/Wnnnn`), and `/N` where the line has one. Line breaks are automatic. Speech bubbles hold 3 lines of about 25 letters per page and at most 2 pages.
- One row in, one row out. Do not merge, split or drop lines.
- Test your file with `py -3.11 tools/review.py apply STAGE` (a dry run that prints before and after; other reviewers' files show up too, ignore those). Never use --write.
- Fix what is wrong, leave what is merely different.
- Do the reading yourself; no scripts or sub-agents instead of reading.

## Stage 1: accuracy
Compare every English line with the Japanese. Look for: wrong meaning, wrong subject or object, wrong direction of a request or threat, missing or added facts, a question turned into a statement, numbers, a sentence that continues in the next bubble and no longer joins up, a reused line (`~`) that does not fit this scene, a wrong gender or a gender the source leaves open, softened insults or threats. Style is not your job unless it hides the meaning.

## Stage 2: editorial
The meaning is settled. Read the English as a player would: does each scene flow, does it sound spoken, does each character keep their voice, are jokes and catchphrases alive, are there stiff or literal phrases, repeated words, wrong register? Look at the Japanese before you change anything. Do not flatten colourful lines, do not add explanations.

## Stage 3: proofreading
Spelling, grammar, punctuation, doubled or missing words, stray spaces, capitals, unbalanced quotes, `...` instead of `…`, British/American mix (American spelling). No stylistic rewrites; report those.

## Report (short)
Rows read, rows corrected per file, the substantive changes with reasons, uncertainties by key, and glossary or cross-file problems.

## Decisions (do not reopen)
- A line marked `x3` owns the wording: correcting it with its own key ALSO changes every `~` line that points to it, in all files. Check that the new wording fits them, or keep it.
- `K !A's words` = hero K says the same Japanese as hero A and therefore gets A's English. If that English carries A's special voice (Amazon's broken English, Poitrine's formal speech, Robocon's childish or Kirenger's folksy tone), write K's own wording with K's key. If it is neutral, leave it.
- Order `?!`, never `!?`. One `…`, not two. Move names in "X learned Rider Kick!" carry no quotation marks. The full stop or exclamation mark of "X joined the party" follows the source.
- 必殺技 = finishing move in dialogue (the graphics say "Special"). HQ in dialogue.
- No profanity beyond "damn"/"blast": no "bastard". Kirenger speaks folksy English through word choice; no spelling like comin', guardin', wantin'.
- Poitrine is formal, without contractions, and calls enemies "Mr."/"Miss"; for whole organizations she says "the gentlemen of X" (running joke).
- "Here I come!/Here I go!" are battle cries; for setting off together use "Let's go!" or the hero's version of it.
- A real question ending in "!" was given "?!" by script; orders such as "Don't you run!" keep "!". A stammer keeps the capital at the start of a sentence: "Wh-What", "Th-This". `??` and `!!!` follow the source.

## Stage 3, order of work
1. For every row in `work/translation/en/review/2/sNNN.txt` of your files: compare the new English with the Japanese on the sheet. If the edit changed or lost meaning, correct it (reason "accuracy: ...").
2. Then proofread every row of the sheet.
Write to `work/translation/en/review/3/sNNN.txt`.
