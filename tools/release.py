"""Make the files of a release from a patched build, and test them with the real Retro Trans Automatic.

  py -3.11 tools/release.py BUILD_DIR OUT_DIR --app Retro-Trans.exe [--formats GDI,CUE/BIN]

Run tools/build.py and tools/patch.py first, from a clean commit: that commit is written into the release. OUT_DIR must be new and have 12 GB
free. OUT_DIR/assets gets the .dcp, DCP-AUTOMATIC.json, VALIDATION.json and SHA256SUMS.txt; the rebuilt discs beside it stay here.
Automatic runs in a profile of its own, with a catalog that already holds this release. Nothing is uploaded."""
import argparse, hashlib, json, os, shutil, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; REPO = "retro-trans/Super-Hero-Retsuden"
sys.path.insert(0, os.environ.get("RETRO_TRANS_TOOLS", "E:/Projects/retro-trans-tools")); sys.dont_write_bytecode = True
from retro_trans import dcp                                                              # noqa: E402
from retro_trans.catalog import Catalog, assert_immutable, load_catalog, recognize       # noqa: E402
from retro_trans.dcp_automatic import descriptor_tracks, validate_manifest               # noqa: E402

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 22): h.update(b)
    return h.hexdigest()
def ident(p): return dict(bytes=os.path.getsize(p), sha256=sha(p))
def git(*a): return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
def save(p, d): p.write_text(json.dumps(d, indent=2) + "\n", encoding="utf-8", newline="\n")

def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("build"); a.add_argument("out"); a.add_argument("--app", required=True); a.add_argument("--formats", default="GDI,CUE/BIN"); a = a.parse_args()
    assert not git("status", "--porcelain"), "commit first: the release names its source commit"
    build, out, cue = Path(a.build).resolve(), Path(a.out).resolve(), next(ROOT.glob("*.cue")); assets = out / "assets"; assets.mkdir(parents=True)
    proof = json.loads((build / "patch-proof.json").read_text(encoding="utf-8")); meta = proof["metadata"]; version = meta["version"]; tag = "v" + version
    patch = assets / proof["patch"]; shutil.copyfile(build / proof["patch"], patch); assert sha(patch) == proof["sha256"] and dcp.inspect_patch(patch)["metadata"] == meta
    tracks = descriptor_tracks(cue); before = [ident(p) for p in tracks]
    m = dict(schema_version=1, format="DCP", platform="Dreamcast", game_id=meta["game_id"], game_name=meta["game_name"], language="en", version=version,
             package_ids=meta["package_ids"], minimum_app_version="0.5.20", source_commit=git("rev-parse", "HEAD"),
             patches=[dict(patch=patch.name, edition="jp", **ident(patch), metadata=meta, source_tracks=before)])
    validate_manifest(m); auto = assets / "DCP-AUTOMATIC.json"; save(auto, m)

    old = load_catalog(out / "none"); data = json.loads(json.dumps(old.data)); url = f"https://github.com/{REPO}/releases/download/{tag}/{patch.name}"
    data.setdefault("dcp_releases", []).append(dict(repo=REPO, tag=tag, manifest=m, prerelease=False, manifest_sha256=sha(auto), assets={patch.name: url}))
    new = Catalog(data); assert_immutable(old, new); nodes = recognize(cue, new); assert len(nodes) == 1 and new.plan(nodes[0]).version == version
    print("recognised as", nodes[0].label, flush=True)
    results, jobs = {}, []
    for f in a.formats.split(","):
        k = f.replace("/", "-").lower(); profile = out / ("profile-" + k); (profile / "cache/dcp").mkdir(parents=True); (profile / "temp").mkdir()
        save(profile / "cache/catalog.json", data); shutil.copyfile(patch, profile / "cache/dcp" / (proof["sha256"] + ".download"))
        env = dict(os.environ, RETRO_TRANS_DATA_DIR=str(profile), **{t: str(profile / "temp") for t in ("TEMP", "TMP", "TMPDIR")})
        jobs.append((f, out / ("automatic-" + k), subprocess.Popen([a.app, "--automatic", str(cue), "--output", str(out / ("automatic-" + k)), "--format", f], env=env)))
    for f, d, p in jobs:
        assert p.wait(1800) == 0, ("Automatic failed", f, p.returncode); r = json.loads((d / "DCP-VALIDATION.json").read_text(encoding="utf-8"))
        assert r["release_metadata_verified"] and r["audio_tracks_preserved"] and r["verified_game_tree_sha256"] == meta["target_tree_sha256"]
        assert r["bootsector_invariant_sha256"] == meta["bootsector_invariant_sha256"]
        results[f] = {k: r[k] for k in ("verified_game_tree_sha256", "bootsector_invariant_sha256", "audio_tracks_preserved", "release_metadata_verified", "output_files")}
        print("Automatic", f, "matches the build", flush=True)
    assert before == [ident(p) for p in tracks], "the original changed"
    save(assets / "VALIDATION.json", dict(repo=REPO, tag=tag, source_commit=m["source_commit"], product="T20601M V1.005 Japan", input="Original three-track CUE/BIN", source_tracks=before,
         original_tracks_unchanged=True, patch=ident(patch), changed_files={n: v[1] for n, v in proof["changed_files"].items()}, game_tree_sha256=meta["target_tree_sha256"],
         manual={"tool": "Retro Trans DCP engine, Universal Dreamcast Patcher 2.1.8", "formats": proof["applied"]},
         automatic={"tool": Path(a.app).name, "sha256": sha(a.app), "catalog": "local catalog holding this release, patch from the local cache", "formats": results}))
    (assets / "SHA256SUMS.txt").write_text("".join(f"{sha(p)}  {p.name}\n" for p in sorted(assets.iterdir()) if p.name != "SHA256SUMS.txt"), encoding="utf-8", newline="\n")
    print((assets / "SHA256SUMS.txt").read_text())
if __name__ == "__main__": main()
