"""Build separate game-import and NetEase code-review ZIPs without nested staging."""

import io
import zipfile
from pathlib import Path

from validate_pack import BP, RP, ROOT, read, validate


def files(pack):
    for path in sorted(pack.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts and path.suffix not in (".pyc", ".pyo"):
            yield path, path.relative_to(pack).as_posix()


def mcpack(pack):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as archive:
        for path, relative in files(pack):
            archive.write(path, relative)
        if pack == BP:
            archive.writestr("entities/", "")
    return stream.getvalue()


def package():
    validate()
    catalogue = read(ROOT / "docs/port_catalogue.json")
    if catalogue.get("active_extensions") or catalogue.get("extensions") or catalogue.get("extension_counts"):
        raise ValueError("The release must contain only base WallpaperCraft, without extensions.")
    output = ROOT / "dist"
    output.mkdir(exist_ok=True)
    version = ".".join(str(part) for part in read(BP / "manifest.json")["header"]["version"])
    game = output / ("WallpaperCraft_NetEase_" + version + ".mcaddon")
    review = output / ("WallpaperCraft_NetEase_" + version + "_CodeReview.zip")
    with zipfile.ZipFile(game, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("WallpaperCraft_Behavior.mcpack", mcpack(BP))
        archive.writestr("WallpaperCraft_Resources.mcpack", mcpack(RP))
    with zipfile.ZipFile(review, "w", zipfile.ZIP_DEFLATED) as archive:
        for pack, prefix in ((BP, "behavior_pack"), (RP, "resource_pack")):
            for path, relative in files(pack):
                archive.write(path, prefix + "/" + relative)
        archive.writestr("behavior_pack/entities/", "")
    with zipfile.ZipFile(game) as archive:
        assert len(archive.namelist()) == 2
        for entry in archive.namelist():
            with zipfile.ZipFile(io.BytesIO(archive.read(entry))) as inner:
                assert "manifest.json" in inner.namelist()
                assert inner.testzip() is None
    with zipfile.ZipFile(review) as archive:
        assert {entry.split("/", 1)[0] for entry in archive.namelist()} == {"behavior_pack", "resource_pack"}
        assert "behavior_pack/entities/" in archive.namelist()
        assert "resource_pack/textures/terrain_texture.json" in archive.namelist()
        assert archive.testzip() is None
    print("PACKAGE OK: " + str(game))
    print("CODE REVIEW OK: " + str(review))
    return game, review


if __name__ == "__main__":
    package()
