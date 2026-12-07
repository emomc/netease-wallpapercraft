"""Update glass rendering without regenerating textures or active extensions."""

from build_wallpapercraft import (BP, GLASS, decorative_names, dump,
                                 glass_geometry_component, load, target_name,
                                 write_glass_resources)


def fix_glass():
    paths = [BP / "blocks" / (target_name(name) + ".json")
             for pattern, _, _, name in decorative_names() if pattern in GLASS]
    blocks = [(path, load(path)) for path in paths]
    for path, data in blocks:
        data["format_version"] = "1.21.80"
        data["minecraft:block"]["components"]["minecraft:geometry"] = glass_geometry_component()
        dump(path, data)
    write_glass_resources()
    print("GLASS FIX OK: %d blocks; original textures and extensions unchanged" % len(blocks))


if __name__ == "__main__":
    fix_glass()
