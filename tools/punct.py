"""One punctuation style for the whole English text: ?! (not !?), one ellipsis character, no doubled spaces.
  py -3.11 tools/punct.py [--write]"""
import glob, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/work/translation/en/"
def fix(t):
    def bang(m):
        s = m[0]; q, b = s.count("?"), s.count("!")
        return s if not (q and b) else "?!" if q == b == 1 else "?" * q + "!" * b
    t = re.sub(r"[!?]{2,}", bang, t); t = t.replace("...", "…"); body = re.sub(r"/W\d{4}|/C\d\d|/NAMER?\d+|/[NXPE]", "", t)
    if re.sub(r"[…\s.!?]", "", body): t = re.sub(r"…{2,}", "…", t)                 # a silent line may keep its long row of dots
    return re.sub(r"(?<=\S)  +", " ", t)
if __name__ == "__main__":
    n = 0
    for p in sorted(glob.glob(R + "script/*.txt")) + [R + "exe.txt"]:
        L = open(p, encoding="utf-8").read().split("\n"); M = [l if "|" not in l else l.split("|", 1)[0] + "|" + fix(l.split("|", 1)[1]) for l in L]
        for a, b in zip(L, M):
            if a != b:
                n += 1
                if n % 90 == 0: print("  -", a, "\n  +", b)
        if L != M and "--write" in sys.argv: open(p, "w", encoding="utf-8", newline="\n").write("\n".join(M))
    print(n, "lines")
