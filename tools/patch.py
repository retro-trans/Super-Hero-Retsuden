"""Make the .dcp patch for a built disc and prove it on a clean copy of the original.

  py -3.11 tools/patch.py BUILD_DIR [--formats GDI,CUE/BIN] [--tmp DIR]      needs about 8 GB of free space for a while

Uses the Universal Dreamcast Patcher engine of the local retro-trans-tools checkout (read only; override with
RETRO_TRANS_TOOLS). Steps: list both discs' files, build one delta per changed file, add the check sums as the
archive comment, then apply the patch to the original disc and compare every file, the boot sector and the audio.
Writes BUILD_DIR/<name>.dcp and BUILD_DIR/patch-proof.json. Never publishes anything.
"""
import argparse, hashlib, json, os, re, shutil, sys, tempfile, time, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.environ.get("RETRO_TRANS_TOOLS", "E:/Projects/retro-trans-tools"))
sys.dont_write_bytecode = True
from retro_trans import dcp                                                              # noqa: E402

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""): h.update(b)
    return h.hexdigest()

def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("build"); a.add_argument("--formats", default="GDI,CUE/BIN"); a.add_argument("--tmp", default=str(ROOT / "work")); a = a.parse_args()
    out = Path(a.build).resolve(); new = next(out.glob("*.cue")); old = next(ROOT.glob("*.cue"))
    version = re.search(r'\bVERSION\s*=\s*"([^"]+)"', (ROOT / "tools/build.py").read_text(encoding="utf-8"))[1]
    t0 = time.time(); say = lambda s: print(f"[{time.time() - t0:5.0f}s] {s}", flush=True)
    with tempfile.TemporaryDirectory(prefix=".dcp-", dir=a.tmp) as tmp:
        tmp = Path(tmp); src, dst = dcp.inspect_disc(old, tmp / "a"), dcp.inspect_disc(new, tmp / "b"); say("both discs listed")
        game = lambda d: {n: v for n, v in d["files"].items() if not n.lower().startswith("bootsector/")}
        A, B = game(src), game(dst); assert set(A) == set(B), sorted(set(A) ^ set(B))
        assert src["audio_content"] == dst["audio_content"], "CD audio changed"
        ip = [(tmp / x / "files/bootsector/IP.BIN").read_bytes() for x in "ab"]
        changed = sorted(n for n in A if A[n] != B[n]); say(f"{len(changed)} of {len(A)} files changed: " + " ".join(changed))
        raw = tmp / "raw.dcp"; dcp.run("build", dict(source=str(old), target=str(new), output=str(raw)), tmp / "c"); say("deltas built")
        meta = dict(retro_trans_dcp=1, game_id="super-hero-retsuden", game_name="Tokusatsu Bouken Katsugeki Super Hero Retsuden",
                    version=version, package_ids=[dict(platform="Dreamcast", kind="product-id", id="T20601M")], disc=1, source_version="original", target_version=version, source_tree_sha256=dcp.tree_hash(src["files"]),
                    target_tree_sha256=dcp.tree_hash(dst["files"]), bootsector_invariant_sha256=dst["bootsector_invariant_sha256"])
        pack = out / f"Super-Hero-Retsuden-English-v{version}.dcp"; part = tmp / pack.name
        with zipfile.ZipFile(raw) as z, zipfile.ZipFile(part, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as w:
            names = {i.filename.replace("\\", "/"): i.filename for i in z.infolist() if not i.is_dir()}
            extra = set(names) - {n + ".xdelta" for n in changed}
            assert {n + ".xdelta" for n in changed} <= set(names) and extra <= {"bootsector/IP.BIN"}, f"unexpected members {sorted(extra)}"
            assert ip[0] == ip[1], "the boot sector changed: the patch would have to carry it"
            for n in sorted(set(names) - extra):                                             # the engine adds the original boot sector: game data, not needed
                d = z.read(names[n]); assert d[:3] == b"\xd6\xc3\xc4", n + " is not a delta"
                i = zipfile.ZipInfo(n, (1980, 1, 1, 0, 0, 0)); i.compress_type = zipfile.ZIP_DEFLATED; i.external_attr = 0o100644 << 16; w.writestr(i, d)
            w.comment = json.dumps(meta, sort_keys=True, separators=(",", ":")).encode()
        assert dcp.inspect_patch(part)["metadata"] == meta and dcp.inspect_patch(part)["members"] == len(changed); say(f"{pack.name}: {part.stat().st_size:,} bytes")
        proof = dict(patch=pack.name, bytes=part.stat().st_size, sha256=sha(part), changed_files={n: [A[n], B[n]] for n in changed},
                     boot_sector_changed=[i for i in range(len(ip[0])) if ip[0][i] != ip[1][i]][:20], metadata=meta, applied={})
        for f in a.formats.split(","):
            d = tmp / ("out-" + f.replace("/", "-")); r = dcp.apply(old, part, d, format=f)
            assert r["verified_game_tree_sha256"] == meta["target_tree_sha256"] and r["audio_tracks_preserved"]
            proof["applied"][f] = "all files, boot sector and audio match the build"; say(f + ": applied to a clean copy, matches the build")
        shutil.move(part, pack); (out / "patch-proof.json").write_text(json.dumps(proof, indent=1) + "\n", encoding="utf-8")
    say("done")
if __name__ == "__main__": main()
