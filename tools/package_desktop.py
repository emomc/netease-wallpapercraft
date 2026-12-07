"""Build the release on the Desktop: review ZIP (packs only) + game .mcaddon.

Why this exists
---------------
The NetEase reviewer parses *every* .py file inside the uploaded package with
CPython 2.7 and rejects the submission on import errors (error code 18).
tests/ and tools/ are Python 3 code (pathlib, unittest.mock, yield from), so
they must never be inside the uploaded archive.  This script packs exactly
two roots -- behavior_pack/ and resource_pack/ -- and then re-opens the result
to prove nothing else slipped in.

Usage:
    python tools/package_desktop.py [--output <dir>]
"""

import argparse
import hashlib
import io
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BP = ROOT / "behavior_pack_4ncYvDN6"
RP = ROOT / "resource_pack_GsKwip3W"
SKIP_DIRS = {"__pycache__"}
SKIP_SUFFIXES = {".pyc", ".pyo"}
RUNTIME_SCRIPTS = {"__init__.py", "common.py", "client.py", "modMain.py", "server.py"}
FORBIDDEN = ("tests/", "tools/", "docs/", "dist/", "__pycache__", ".pyc", ".pyo")
PY3_ONLY = ("pathlib", "unittest.mock", "yield from", "nonlocal ", "async def",
            "f\"", "f'", "@dataclass", "annotations", "walrus")


def read(path):
    import json
    return json.loads(path.read_text(encoding="utf-8-sig"))


def desktop():
    home = Path.home()
    for candidate in (home / "Desktop", home / "OneDrive" / "Desktop", Path("C:/Users/Public/Desktop")):
        if candidate.is_dir():
            return candidate
    raise SystemExit("Desktop not found; pass --output explicitly")


def files(pack):
    for path in sorted(pack.rglob("*")):
        if not path.is_file():
            continue
        if SKIP_DIRS.intersection(path.parts) or path.suffix.lower() in SKIP_SUFFIXES:
            continue
        yield path, path.relative_to(pack).as_posix()


def mcpack(pack):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as archive:
        for path, relative in files(pack):
            archive.write(path, relative)
        if pack == BP:
            archive.writestr("entities/", "")
    return stream.getvalue()


def clean_pycache():
    removed = []
    for pack in (BP, RP):
        for cache in pack.rglob("__pycache__"):
            for path in sorted(cache.rglob("*"), reverse=True):
                if path.is_file():
                    path.unlink()
                elif path.is_dir():
                    path.rmdir()
            cache.rmdir()
            removed.append(str(cache.relative_to(ROOT)))
    return removed


def audit_existing(output):
    """Report any stale archive in dist/ that still contains Python-3 folders."""
    findings = []
    for path in sorted((ROOT / "dist").glob("*")):
        if path.suffix.lower() not in (".zip", ".mcaddon"):
            continue
        names = []
        try:
            with zipfile.ZipFile(path) as archive:
                names = archive.namelist()
        except zipfile.BadZipFile:
            findings.append((path.name, "unreadable archive"))
            continue
        bad = sorted({token for token in ("tests/", "tools/") if any(token in name for name in names)})
        if bad:
            findings.append((path.name, "contains " + ", ".join(bad)))
    return findings


def verify_review(archive_path):
    with zipfile.ZipFile(archive_path) as archive:
        assert archive.testzip() is None, "corrupt review zip"
        names = archive.namelist()
        roots = {name.split("/", 1)[0] for name in names}
        assert roots == {"behavior_pack", "resource_pack"}, "unexpected roots: " + str(roots)
        hits = [name for name in names if any(token in name for token in FORBIDDEN)]
        assert not hits, "forbidden content: " + str(hits[:5])
        scripts = {name.rsplit("/", 1)[-1] for name in names
                   if name.startswith("behavior_pack/") and name.endswith(".py")}
        assert scripts == RUNTIME_SCRIPTS, "unexpected runtime scripts: " + str(scripts)
        assert not [name for name in names if name.startswith("resource_pack/") and name.endswith(".py")], \
            "resource pack must not ship python"
        assert "behavior_pack/entities/" in names, "missing empty entities/ directory"
        for name in names:
            if not name.endswith("/"):
                archive.read(name)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--keep-cache", action="store_true")
    args = parser.parse_args()
    output = (args.output or desktop()).resolve()
    output.mkdir(parents=True, exist_ok=True)

    if not args.keep_cache:
        for relative in clean_pycache():
            print("removed " + relative)

    version = ".".join(str(part) for part in read(BP / "manifest.json")["header"]["version"])
    assert version == ".".join(str(part) for part in read(RP / "manifest.json")["header"]["version"]), \
        "BP/RP version mismatch"
    stem = "WallpaperCraft_NetEase_" + version
    review = output / (stem + "_CodeReview.zip")
    game = output / (stem + ".mcaddon")

    with zipfile.ZipFile(review, "w", zipfile.ZIP_DEFLATED) as archive:
        for pack, prefix in ((BP, "behavior_pack"), (RP, "resource_pack")):
            for path, relative in files(pack):
                archive.write(path, prefix + "/" + relative)
        archive.writestr("behavior_pack/entities/", "")

    with zipfile.ZipFile(game, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("WallpaperCraft_Behavior.mcpack", mcpack(BP))
        archive.writestr("WallpaperCraft_Resources.mcpack", mcpack(RP))

    verify_review(review)
    with zipfile.ZipFile(game) as archive:
        assert archive.testzip() is None and len(archive.namelist()) == 2, "invalid .mcaddon"
        for entry in archive.namelist():
            with zipfile.ZipFile(io.BytesIO(archive.read(entry))) as inner:
                assert "manifest.json" in inner.namelist() and inner.testzip() is None, "invalid mcpack"
                assert not [name for name in inner.namelist()
                            if any(token in name for token in FORBIDDEN)], "forbidden content in mcpack"

    scripts = sorted((BP / "wallpaperCraftScripts").glob("*.py"))
    warnings = []
    for script in scripts:
        text = script.read_text(encoding="utf-8")
        for token in PY3_ONLY:
            if token in text:
                warnings.append(script.name + " contains " + repr(token))

    print("")
    print("version        : " + version)
    print("desktop        : " + str(output))
    print("review zip     : " + review.name + "  (" + str(review.stat().st_size // 1024) + " KB)")
    print("game addon     : " + game.name + "  (" + str(game.stat().st_size // 1024) + " KB)")
    print("review sha256  : " + hashlib.sha256(review.read_bytes()).hexdigest())
    print("addon  sha256  : " + hashlib.sha256(game.read_bytes()).hexdigest())
    with zipfile.ZipFile(review) as archive:
        names = [name for name in archive.namelist() if not name.endswith("/")]
        print("review entries : " + str(len(names)) + " files, roots=" +
              str(sorted({name.split("/", 1)[0] for name in names})))
        print("py in review   : " + ", ".join(sorted(name.rsplit("/", 1)[-1] for name in names
                                                    if name.endswith(".py"))) )
        print("py2 scan       : " + ("clean" if not warnings else "; ".join(warnings)))

    stale = audit_existing(output)
    if stale:
        print("")
        print("stale archives in dist/ (do NOT upload these):")
        for name, reason in stale:
            print("  - " + name + ": " + reason)
    print("")
    print("UPLOAD THIS FILE: " + str(review))


if __name__ == "__main__":
    main()
