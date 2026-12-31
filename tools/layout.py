"""Line breaking and paging of English text with the real glyph widths."""
import math, re, struct, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vwf
from script_text import CODE, TAIL
W = vwf.widths(); COL = 24
CODES = re.compile("(" + CODE + ")")
NAME_PX = 190        # widest hero name that /NAMERnn can expand to ("Robot Detective K")

def width(s, names=NAME_PX):
    n = 0
    for part in CODES.split(s):
        if part.startswith(("/NAME", "/WAZA")): n += names
        elif not CODES.fullmatch(part): n += sum(W[c] if c in W else 24 for c in part)
    return n

def wrap(text, limit):
    """Greedy, but the last two lines are balanced so that no word is left alone. '/N' forces a break.
    limit: width, or a function line number -> width (the page arrow narrows the last row)."""
    lim = limit if callable(limit) else lambda i: limit
    out = []
    for para in re.split(r"/N(?!AME)", text):
        words, lines = [w for w in para.split(" ") if w], [""]; at = len(out)
        for w in words:
            t = (lines[-1] + " " + w).strip()
            if lines[-1] and width(t) > lim(at + len(lines) - 1): lines.append(w)
            else: lines[-1] = t
        if len(lines) > 1:
            a, b, m = lines[-2].split(" "), lines[-1], lim(at + len(lines) - 1)
            while len(a) > 2 and width(b) < m * 0.35 and width(a[-1] + " " + b) <= min(m, width(" ".join(a[:-1]))): b = a.pop() + " " + b
            lines[-2:] = [" ".join(a), b]
        out += lines
    return out

LINK = {"and", "but", "or", "so", "because", "that", "which", "who", "where", "when", "while", "if", "until", "before", "after", "as", "than", "to", "for", "with",
        "from", "in", "on", "at", "by", "into", "of", "like", "without", "through", "against", "is", "are", "was", "were", "will", "has", "have", "had"}

def split(text, need, per, fit):
    """Share a text that needs more than one page among exactly `need` pages: a page should end with a sentence, else with a
    clause, else before a linking word, and none should hold a word or two only. -> list of pages (lists of lines) or None"""
    toks = re.sub(r"/N(?!AME)", " /N ", text).split(); n = len(toks); best = {(0, 0): (0, None)}; seen = {}
    def page(a, b):
        if (a, b) not in seen:
            t = [w for w in toks[a:b]]
            while t and t[0] == "/N": t.pop(0)
            while t and t[-1] == "/N": t.pop()
            ls = fit(re.sub(r" ?/N ", "/N", " ".join(t))) if t else []
            seen[a, b] = ls if 0 < len(ls) <= per else None
        return seen[a, b]
    def cost(a, b):
        t = [w for w in toks[a:b] if w != "/N"]; c = {1: 60, 2: 30, 3: 8}.get(len(t), 0) if not re.search(r"[.!?…][\"')]*$", t[-1]) or a else 0
        if b == n: return c
        if toks[b] == "/N" or toks[b - 1] == "/N": return c
        e = re.sub(r"[\"')]+$", "", t[-1])
        if re.search(r"(?<!Mr)(?<!Dr)(?<!Mrs)(?<!Ms)(?<!No)[.!?…]$", e): return c
        if re.search(r"[,;:—]$", e): return c + 10
        if e.lower() in LINK or e.lower() in ("a", "an", "the", "my", "your", "his", "her", "our", "their", "this", "mr.", "dr.", "mrs.", "ms.", "no."): return c + 60
        return c + (20 if toks[b].lower().strip(",.!?…") in LINK else 45 if toks[b][0].isupper() and t[-1][0].isupper() else 32)
    for k in range(need):
        for a in range(n):
            if (k, a) not in best: continue
            for b in range(a + 1, n + 1):
                if page(a, b) is None:
                    if b - a > 8: break
                    continue
                v = best[k, a][0] + cost(a, b) + abs(b - a - n / need) / n * 12
                if (k + 1, b) not in best or v < best[k + 1, b][0]: best[k + 1, b] = (v, a)
    if (need, n) not in best: return None
    out, b = [], n
    for k in range(need, 0, -1): a = best[k, b][1]; out.insert(0, page(a, b)); b = a
    return out

def pages(text, cols, rows, tail, arrow=True):
    """-> list of page strings (with codes). The page arrow sits at the end of the box's last row."""
    full = {10: 250, 22: 524}.get(cols, cols * COL)
    head = re.match(r"(?:/W\d{4})*", text)[0]; text = text[len(head):]
    m = re.match(r"/C\d\d.*?/C00/N", text); title = m[0] if m else ""; text = text[len(title):]
    per = max(1, rows - bool(title)); out = []
    lines = wrap(text, lambda i: full - 26 if arrow and rows > 1 and i % per == per - 1 else full)
    need = -(-len(lines) // per)
    parts = split(text, need, per, lambda t: wrap(t, lambda i: full - 26 if arrow and rows > 1 and i % per == per - 1 else full)) if need > 1 else None
    for p in parts or [lines[i:i + per] for i in range(0, len(lines), per)]: out.append(title + "/N".join(p))
    out[0] = head + out[0]
    return [p + "/P" for p in out[:-1]] + [out[-1] + tail]

ROW = re.compile(r"/N(?!AME)"); HEAD = re.compile(r"(?:/W\d{4})*"); CURSOR = " " * round(COL / W[" "])

def options(jp):
    """Number of rows that are choices: they start with a full-width space, where the game draws its cursor."""
    return 0 if TAIL.search(jp) and TAIL.search(jp)[0] else sum(r[HEAD.match(r).end():].startswith("\u3000") for r in ROW.split(jp))

SLOTS = {"s103:65be": "Up", "s103:65d8": "or", "s103:65f2": "down?", "s103:660c": "Always", "s103:6626": "go", "s103:6640": "up", "s103:665a": "!"}

def scenario(rec, en):
    """-> (list of page strings, replacement (x, y, cols, rows) or None)"""
    n = options(rec["jp"])
    if n:                                                  # a choice box: every row stays where the cursor expects it
        rows, was = ROW.split(en), ROW.split(rec["jp"]); full = 250 if len(rec["win"]) == 3 else rec["win"][2] * COL
        if len(rows) != len(was): raise ValueError(f"{rec['id']}: choice box needs {len(was)} rows, has {len(rows)}")
        for i, r in enumerate(was):
            h = HEAD.match(rows[i]).end()
            if r[HEAD.match(r).end():].startswith("\u3000"): rows[i] = rows[i][:h] + CURSOR + rows[i][h:]
            if width(rows[i]) > full: raise ValueError(f"{rec['id']}: row {i} is {width(rows[i])}/{full} px: {rows[i].strip()}")
        return ["/N".join(rows)], None
    tail = (TAIL.search(rec["jp"]) or [""])[0]; tail = re.sub(r"^(?:/N(?!AME))+", "", tail); win = rec["win"]
    if len(win) == 3: return pages(en, 10, 3, tail), None
    x, y, cols, rows = win
    if rec["id"] in SLOTS:                                 # s103: a phrase shown word by word, moving to the right
        i = list(SLOTS).index(rec["id"]); ws = [width(t) + 12 for t in SLOTS.values()]
        return [en + tail], (320 - sum(ws) // 2 + sum(ws[:i]), y, math.ceil(ws[i] / COL), 1)
    if rows == 1 and cols < 22:
        w = width(re.sub(r"/W\d{4}", "", en)); c = math.ceil(w / COL)
        return [en + tail], (320 - c * 12 - 4, y, c, 1)
    return pages(en, cols, rows, tail, arrow="/E" not in tail), None

EXE = {"title": (436, 1), "brief": (526, 5), "goal": (526, 1), "body": (382, 9), "card": (526, 8), "label": (250, 1)}

def program(kind, en):
    """Program text broken into lines; raises if it does not fit its window."""
    w, rows = EXE[kind]; lines = wrap(en, w) if rows > 1 else [en]
    if len(lines) > rows or max(map(width, lines)) > w: raise ValueError(f"{kind}: {len(lines)}/{rows} lines, {max(map(width, lines))}/{w} px")
    return "/N".join(lines)
