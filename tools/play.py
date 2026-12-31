"""Send several commands to a running headless session and make a contact sheet of the shots.

  py -3.11 tools/play.py SESSION_DIR OUT.png "advance 60; shot; press A 4; advance 30; shot"
`shot` may be repeated; the sheet holds this call's shots only.
"""
import os, re, sys, time
from PIL import Image
def send(s, c, timeout=100):
    """Append a command to the session's input file and wait for its reply (same protocol as claude_session.py)."""
    out = os.path.join(s, "out.txt")
    if os.path.exists(os.path.join(s, "ended.txt")): sys.exit("session ended")
    at = os.path.getsize(out)
    with open(os.path.join(s, "in.txt"), "a", encoding="utf-8", newline="\n") as f: f.write(c + "\n")
    want = r"^image .+\n" if c == "shot" else r"^(ok|error|Failed:|\{).*\n"
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        with open(out, "rb") as f:
            f.seek(at); r = f.read().decode("utf-8", "replace").replace("\r\n", "\n")
        if re.search(want, r, re.M) or re.search(r"^(error|Failed)", r, re.M): return r
        time.sleep(0.004)
    sys.exit(f"no reply to {c!r}: {r}")
def run(s, cmds):
    shots, log = [], []
    for c in filter(None, (x.strip() for x in cmds.split(";"))):
        m = re.fullmatch(r"(.*)\*(\d+)", c)
        for _ in range(int(m[2]) if m else 1):
            r = send(s, m[1].strip() if m else c)
            i = re.search(r"image (.+)", r)
            if i: shots.append(i[1].strip())
            elif re.sub(r">.*|ok|\s", "", r): log.append(r.strip())
    return shots, log
if __name__ == "__main__":
    shots, log = run(sys.argv[1], sys.argv[3])
    print("\n".join(log))
    if shots:
        c = 3 if len(shots) > 4 else 2 if len(shots) > 1 else 1
        ims = [Image.open(p).convert("RGB") for p in shots]
        k = 480 if len(shots) > 4 else 640
        o = Image.new("RGB", (c * k, (len(ims) + c - 1) // c * k * 3 // 4))
        for i, m in enumerate(ims): o.paste(m.resize((k, k * 3 // 4), Image.LANCZOS), (i % c * k, i // c * k * 3 // 4))
        o.save(sys.argv[2]); print(len(shots), "shots", shots[0], "..", os.path.basename(shots[-1]))
