"""Is the loaded script still intact in memory?   py -3.11 tools/ramcheck.py SESSION_DIR TEST_BUILD_DIR SCRIPT [samples]
Compares evenly spread words of the running game (tools/play.py session) with the script stored in the build.
Bytes the game itself changes while a script runs would show up as single differences, an overwrite as a run of them."""
import glob, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build, far, gdrom, play
s, d, k = sys.argv[1], sys.argv[2], int(sys.argv[3]); n = int(sys.argv[4]) if len(sys.argv) > 4 else 200
disc = gdrom.Disc(f"{d}/{gdrom.NAME} (Track 3).bin"); f = {a: (b, c) for a, b, c in disc.files()}
x = far.read(disc.read(*f["SCENARIO.FAR"]))[k]; bad = []; at = [i * (len(x) // 4 - 1) // (n - 1) * 4 for i in range(n)]
for o in at:
    v = int(play.send(s, f"read32 {build.SCRIPT_AT + o:#x}").split("ok")[-1].split()[-1], 16)
    if v != struct.unpack_from("<I", x, o)[0]: bad.append((hex(o), hex(v), hex(struct.unpack_from("<I", x, o)[0])))
print(f"script {k}: {len(x)} bytes at {build.SCRIPT_AT:#x}-{build.SCRIPT_AT + len(x):#x}, {n} words read, {len(bad)} differ", *bad[:12], sep="\n  ")
