"""Script-wide style rules after the editorial pass.   py -3.11 tools/style.py [--write]   (dry run lists every change)
 1 a real question that ends in "!" gets "?!"    2 a stammer keeps the capital: Wh-What, B-Blast
 3 no space after an opening ellipsis; "Oh, no!"    4 "X joined the party" ends like its source (. or !)"""
import glob, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/work/translation/en/"
CODE1 = r"/C\d\d[^/]*/C00/N|/W\d{4}|/C\d\d|/[NXPE]|\s+"          # a coloured speaker heading is not part of the sentence
AUX = r"(?:is|are|was|were|am|do|does|did|have|has|had|can|could|will|would|should|shall|must|might|isn't|aren't|don't|didn't|doesn't|can't|won't|haven't)"
PRO = r"(?:you|he|she|it|they|we|I|this|that|these|those|there|the|your|his|her|my|our|anyone|anybody|somebody|someone|everyone|everybody)"
Q = re.compile(rf"^(?:(?:and|but|so|then|now|hey|well|just|wait),? )*(?:(?:[Ww]h)-)?(?:(?:who|what|where|when|why|how|which)(?:'s|'re|'d| {AUX})\b|(?:who|what)(?: the| on earth| in the| in blazes| in tarnation)|(?:how|why) come\b|{AUX} {PRO}\b)(?! a )", re.I)
NOT = re.compile(r"^(?:(?:now )?don't you\b|would you believe|now (?:is|don't)|and what's more|(?:and )?what do you know|(?:but hey, )?do your|did it$|how do you like|isn't that the truth|who will protect|what a|how dare|what's more|what is more|do it|do that|do this|have (?:it|that|this|your|the|you)\b(?!.*(?:come|seen|found|got|been|forgotten|lost|heard|gone|done|no))|will the|what (?:the|is) .*, (?:is|I)|must the|may )", re.I)
def fix(t):
    # one linear pass: split at runs of .!? (an abbreviation's full stop is hidden first)
    t = re.sub(r"\b(Mr|Dr|No|Mrs|Ms|St)\.", "\\1\x01", t); P = re.split(r"([.!?]+)", t)
    for i in range(1, len(P), 2):
        if P[i] != "!": continue
        b = re.sub(CODE1, " ", P[i - 1]).strip(" …\"'"); b = re.split(r"[…,] (?=(?:what|where|why|how)\b|who (?:are|is)\b)", b)[-1]
        if Q.match(b) and not NOT.match(b) and not re.match(r"(?:is|are|was|were|does|did|do)\b", b): P[i] = "?!"
    t = "".join(P).replace("\x01", ".")
    t = re.sub(r"(?:(?<=/N)|(?<=/W\d{4})|\b)((?:[A-Z][a-z]?-)+)([a-z])(?=[a-z']*)", lambda m: m[1] + m[2].upper() if m[1][0].lower() == m[2] and m[1] not in ("Uh-", "Mm-") else m[0], t)
    t = re.sub(r"((?:^ ?|/N|/C00)…) (?=\w)", r"\1", t)                       # no space after an opening ellipsis
    return re.sub(r"\bOh no(?= ?[!….?])", "Oh, no", t)
def joins():
    """{key: corrected line} for party boxes"""
    import script_text as st
    ix, en, out = st.index(), st.translations(), {}
    for i in range(121):
        for r in st.load(i):
            t = en.get(r["id"]); m = t and re.search(r"joined the party([.!])", t)
            if m and re.search(r"仲間に.{0,12}[。！]", r["jp"]):
                w = "." if re.search(r"仲間に.{0,12}?([。！])", r["jp"])[1] == "。" else "!"
                if w != m[1]: out[r["id"]] = t.replace(m[0], "joined the party" + w)
    return out
if __name__ == "__main__":
    n = 0; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); J = joins()
    for p in sorted(glob.glob(R + "script/*.txt")) + [R + "exe.txt"]:
        L = open(p, encoding="utf-8").read().split("\n"); M = [l if "|" not in l or l[:1] == "#" else l.split("|", 1)[0] + "|" + fix(l.split("|", 1)[1]) for l in L]
        M = [f"{k}| {J[q]}" if (k := l.split("|", 1)[0]) and (q := os.path.basename(p)[:4] + ":" + k) in J else l for l in M]
        for a, b in zip(L, M):
            if a != b: n += 1; print(os.path.basename(p)[:4], b)
        if L != M and "--write" in sys.argv: open(p, "w", encoding="utf-8", newline="\n").write("\n".join(M))
    print(n, "lines")
