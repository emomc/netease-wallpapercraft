"""Port WallpaperCraft's registered assets, not unused files, to NetEase Bedrock."""

import argparse
import hashlib
import itertools
import json
import shutil
import subprocess
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BP = ROOT / "behavior_pack_4ncYvDN6"
RP = ROOT / "resource_pack_GsKwip3W"
NAMESPACE = "emomcemczhshkqzhchz"
VERSION = [1, 2, 3]
BASELINE = [1, 21, 120]
MIN_ENGINE_VERSION = [1, 21, 80]
SOURCE_COMMIT = "f10e06939aa3eb8bcd04594e016eeac2fa728555"
PATTERNS = (
    "auralamp", "solid", "brick", "checkeredwool", "clay", "colouredbrick",
    "damask", "diagonallydotted", "dotted", "fancytiles", "floral",
    "frostedglass", "rippled", "stonebrick", "stonelamp", "striped",
    "texturedglass", "tintedglass", "woodplank", "wool",
)
COLOURS = ("blue", "brown", "cyan", "gray", "green", "purple", "red", "yellow")
GLASS = {"frostedglass", "texturedglass", "tintedglass"}
GLASS_GEOMETRY = "geometry.wallpapercraft.glass"
GLASS_CULLING = NAMESPACE + ":glass"
FACES = ("north", "south", "east", "west", "up", "down")
LAMPS = {"auralamp", "stonelamp"}
ZH_PATTERNS = {
    "auralamp": "光晕灯", "solid": "纯色", "brick": "砖块", "checkeredwool": "方格羊毛",
    "clay": "黏土", "colouredbrick": "彩色砖", "damask": "锦缎花纹",
    "diagonallydotted": "斜点", "dotted": "圆点", "fancytiles": "花式瓷砖",
    "floral": "花卉", "frostedglass": "磨砂玻璃", "rippled": "波纹",
    "stonebrick": "石砖", "stonelamp": "石灯", "striped": "条纹",
    "texturedglass": "肌理玻璃", "tintedglass": "染色玻璃", "woodplank": "木板", "wool": "羊毛",
}
ZH_COLOURS = dict(zip(COLOURS, ("蓝", "棕", "青", "灰", "绿", "紫", "红", "黄")))


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(value, ensure_ascii=False, indent=2) + "\n"
    if not path.exists() or path.read_text(encoding="utf-8") != text:
        path.write_text(text, encoding="utf-8")


def target_name(name):
    return name.replace("-", "_")


def identifier(name):
    return NAMESPACE + ":" + target_name(name)


def decorative_names():
    for pattern in PATTERNS:
        for colour in COLOURS:
            for variant in range(10 if colour == "cyan" else 15):
                yield pattern, colour, variant, pattern + colour + "-" + str(variant)


def material(key, transparent=False):
    return {"*": {"texture": key, "render_method": "blend" if transparent else "opaque",
                  "ambient_occlusion": not transparent}}


def carpet_geometry():
    faces = {face: {"uv": [0, 0], "uv_size": [16, 16] if face in ("up", "down") else [16, 1]}
             for face in ("north", "south", "east", "west", "up", "down")}
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.wallpapercraft.carpet", "texture_width": 16,
                        "texture_height": 16, "visible_bounds_width": 2,
                        "visible_bounds_height": 1, "visible_bounds_offset": [0, 0.5, 0]},
        "bones": [{"name": "carpet", "pivot": [0, 0, 0], "cubes": [
            {"origin": [-8, 0, -8], "size": [16, 1, 16], "uv": faces}]}],
    }]}


def glass_geometry_component():
    return {"identifier": GLASS_GEOMETRY, "culling": GLASS_CULLING}


def glass_geometry():
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": GLASS_GEOMETRY, "texture_width": 16,
                        "texture_height": 16, "visible_bounds_width": 2,
                        "visible_bounds_height": 2, "visible_bounds_offset": [0, 0.5, 0]},
        "bones": [{"name": "glass", "pivot": [0, 0, 0], "cubes": [{
            "origin": [-8, 0, -8], "size": [16, 16, 16],
            "uv": {face: {"uv": [0, 0], "uv_size": [16, 16]} for face in FACES},
        }]}],
    }]}


def glass_culling_rules():
    return {"format_version": "1.21.80", "minecraft:block_culling_rules": {
        "description": {"identifier": GLASS_CULLING},
        "rules": [{"direction": face, "condition": "same_block",
                   "cull_against_full_and_opaque": True,
                   "geometry_part": {"bone": "glass", "cube": 0, "face": face}}
                  for face in FACES],
    }}


def write_glass_resources():
    dump(RP / "models/blocks/glass.geo.json", glass_geometry())
    dump(RP / "block_culling/glass.culling.json", glass_culling_rules())


def block_definition(name, pattern, texture, carpet=False):
    transparent = pattern in GLASS
    hardness = 0.8 if carpet else 0.3 if transparent else 2.0 if name in ("compressed", "hardened") else 1.5
    components = {
        "minecraft:geometry": "geometry.wallpapercraft.carpet" if carpet else "minecraft:geometry.full_block",
        "minecraft:material_instances": material(texture, transparent),
        "minecraft:destructible_by_mining": {"seconds_to_destroy": hardness},
        "minecraft:destructible_by_explosion": {"explosion_resistance": hardness},
        "minecraft:light_emission": 15 if pattern in LAMPS else 0,
        "minecraft:light_dampening": 0 if transparent or carpet else 15,
        "minecraft:friction": 0.6,
        "minecraft:loot": "loot_tables/blocks/" + target_name(name) + ".json",
        "minecraft:display_name": "tile." + identifier(name) + ".name",
    }
    if transparent:
        components["minecraft:geometry"] = glass_geometry_component()
    if transparent or carpet:
        components["netease:solid"] = {"value": False}
    if carpet:
        box = {"origin": [-8, 0, -8], "size": [16, 1, 16]}
        components["minecraft:collision_box"] = box
        components["minecraft:selection_box"] = box
        components["minecraft:item_visual"] = {"geometry": "geometry.wallpapercraft.carpet",
                                               "material_instances": material(texture)}
        components["netease:neighborchanged_sendto_script"] = {"value": True}
        components["netease:water_destory"] = {"value": True}
    return {"format_version": "1.21.80" if transparent else "1.21.60", "minecraft:block": {
        "description": {"identifier": identifier(name), "category": "wallpapercraft",
                        "register_to_create_menu": True}, "components": components,
    }}


def sound_for(pattern):
    if pattern in GLASS:
        return "glass"
    if pattern in ("wool", "checkeredwool"):
        return "cloth"
    if pattern == "woodplank":
        return "wood"
    return "stone"


def remap_ingredient(value):
    value = dict(value)
    item = value.get("item", "")
    if item.startswith("wallpapercraft:"):
        value["item"] = identifier(item.split(":", 1)[1])
    elif item:
        aliases = {"minecraft:terracotta": "minecraft:hardened_clay",
                   "minecraft:bricks": "minecraft:brick_block", "minecraft:sugar_cane": "minecraft:reeds"}
        value["item"] = aliases.get(item, item)
    tag = value.get("tag", "")
    if tag.startswith("forge:dyes/"):
        return {"item": "minecraft:" + tag.rsplit("/", 1)[1] + "_dye"}
    # These two tags are used by recipes shipped with the selected runtime.
    if tag in ("minecraft:planks", "minecraft:wool"):
        return value
    if tag:
        raise ValueError("Unmapped source tag: " + tag)
    return value


RECIPE_ALTERNATIVES = {
    "forge:dyes": [{"item": "minecraft:" + colour + "_dye"} for colour in (
        "white", "orange", "magenta", "light_blue", "yellow", "lime", "pink", "gray",
        "light_gray", "cyan", "purple", "blue", "brown", "green", "red", "black")],
    "minecraft:sand": [{"item": "minecraft:sand"}, {"item": "minecraft:red_sand"}],
    "minecraft:stone_bricks": [{"item": "minecraft:" + block} for block in (
        "stone_bricks", "mossy_stone_bricks", "cracked_stone_bricks", "chiseled_stone_bricks")],
    "minecraft:small_flowers": [{"item": "minecraft:" + flower} for flower in (
        "dandelion", "poppy", "blue_orchid", "allium", "azure_bluet", "red_tulip",
        "orange_tulip", "white_tulip", "pink_tulip", "oxeye_daisy", "cornflower", "lily_of_the_valley")],
    "minecraft:wooden_trapdoors": [{"item": "minecraft:" + wood + "_trapdoor"} for wood in (
        "spruce", "birch", "jungle", "acacia", "dark_oak", "crimson", "warped", "mangrove",
        "cherry", "bamboo", "pale_oak")] + [{"item": "minecraft:trapdoor"}],
}


def trim_pattern(pattern):
    rows = [row for row in pattern if row.strip()]
    left = min(len(row) - len(row.lstrip()) for row in rows)
    right = max(len(row.rstrip()) for row in rows)
    return [row[left:right] for row in rows]


def port_recipes(source):
    count = 0
    for path in sorted(source.glob("*.json")):
        recipe = load(path)
        kind = recipe["type"]
        if kind == "wallpapercraft:presscrafting":
            continue
        ingredients = list(recipe.get("key", {}).values()) + recipe.get("ingredients", [])
        tags = sorted({value["tag"] for value in ingredients if value.get("tag") in RECIPE_ALTERNATIVES})
        alternatives = itertools.product(*(RECIPE_ALTERNATIVES[tag] for tag in tags))
        for index, combination in enumerate(alternatives):
            choices = dict(zip(tags, combination))

            def ingredient(value):
                return choices[value["tag"]] if value.get("tag") in choices else remap_ingredient(value)

            suffix = "_" + str(index) if index else ""
            body = {"description": {"identifier": identifier("recipe_" + path.stem + suffix)},
                    "tags": ["crafting_table"], "unlock": {"context": "AlwaysUnlocked"},
                    "result": remap_ingredient(recipe["result"])}
            if kind == "minecraft:crafting_shaped":
                body["pattern"] = trim_pattern(recipe["pattern"])
                body["key"] = {key: ingredient(value) for key, value in recipe["key"].items()}
                component = "minecraft:recipe_shaped"
            elif kind == "minecraft:crafting_shapeless":
                body["ingredients"] = [ingredient(value) for value in recipe["ingredients"]]
                component = "minecraft:recipe_shapeless"
            else:
                raise ValueError("Unsupported recipe: " + kind)
            dump(BP / "recipes" / (target_name(path.stem) + suffix + ".json"),
                 {"format_version": "1.20.10", component: body})
            count += 1
    # The source has a hardened block but no furnace recipe; restore that progression.
    dump(BP / "recipes/hardened_furnace.json", {"format_version": "1.20.10", "minecraft:recipe_furnace": {
        "description": {"identifier": identifier("hardened_furnace")}, "tags": ["furnace"],
        "input": identifier("compressed"), "output": identifier("hardened"),
    }})
    return count + 1


def build(source, runtime):
    vanilla = load(runtime / "data/resource_packs/vanilla/manifest.json")
    if vanilla["header"]["min_engine_version"] != BASELINE:
        raise ValueError("The selected runtime must have the confirmed 1.21.120 baseline")
    commit = subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip()
    if commit != SOURCE_COMMIT:
        raise ValueError("Source revision differs from the reviewed revision: " + commit)
    assets = source / "src/main/resources/assets/wallpapercraft"
    for pack, label in ((BP, "Behavior"), (RP, "Resources")):
        manifest = load(pack / "manifest.json")
        manifest["header"].update(name="WallpaperCraft - " + label, version=VERSION,
                                  min_engine_version=MIN_ENGINE_VERSION,
                                  description="WallpaperCraft NetEase port. Original textures and MIT attribution included.")
        for module in manifest["modules"]:
            module["version"] = VERSION
        manifest["metadata"] = {"authors": ["Ommina", "AarronMc", "oliviaoliviasson", "toby20_"],
                                "url": "https://github.com/Ommina/WallpaperCraft"}
        dump(pack / "manifest.json", manifest)
    manifest = load(BP / "manifest.json")
    manifest["dependencies"] = [{"uuid": load(RP / "manifest.json")["header"]["uuid"], "version": VERSION}]
    dump(BP / "manifest.json", manifest)
    terrain, sounds, records, hashes = {}, {"format_version": "1.21.60"}, [], {}
    texts = {locale: load(assets / "lang" / (locale.lower() + ".json")) for locale in ("en_US", "zh_CN")}
    translations = {locale: {} for locale in texts}

    def copy_asset(relative, target):
        path = assets / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if path.suffix == ".png":
            with Image.open(path) as image:
                image.verify()
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if not target.exists() or hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            shutil.copyfile(path, target)
        hashes[target.relative_to(RP).as_posix()] = digest

    def add_block(name, pattern, colour=None, variant=None, carpet=False):
        model = load(assets / "models/block" / (name + ".json"))
        texture_source = next(iter(model["textures"].values())).split(":", 1)[1]
        texture_path = "textures/" + texture_source.replace("block/", "blocks/wallpapercraft/", 1)
        key = "wallpapercraft_" + target_name(texture_source.rsplit("/", 1)[1])
        terrain[key] = {"textures": texture_path}
        copy_asset("textures/" + texture_source + ".png", RP / (texture_path + ".png"))
        dump(BP / "blocks" / (target_name(name) + ".json"), block_definition(name, pattern, key, carpet))
        dump(BP / "loot_tables/blocks" / (target_name(name) + ".json"), {"pools": [{
            "rolls": 1, "entries": [{"type": "item", "name": identifier(name), "weight": 1}],
        }]})
        sounds[identifier(name)] = {"sound": sound_for(pattern)}
        records.append({"source": "wallpapercraft:" + name, "identifier": identifier(name),
                        "pattern": pattern, "colour": colour, "variant": variant, "carpet": carpet})
        for locale, lang in texts.items():
            title = lang.get("block.wallpapercraft." + name)
            if not title:
                base_title = lang.get("block.wallpapercraft." + name.replace("_carpet", ""), name)
                title = base_title + ("地毯" if locale == "zh_CN" and carpet else " Carpet" if carpet else "")
            translations[locale]["tile." + identifier(name) + ".name"] = title

    for pattern, colour, variant, name in decorative_names():
        add_block(name, pattern, colour, variant)
    for colour in COLOURS:
        for variant in range(10 if colour == "cyan" else 15):
            add_block("wool" + colour + "-" + str(variant) + "_carpet", "wool", colour, variant, True)
    for name in ("compressed", "hardened"):
        add_block(name, "solid")
    dump(RP / "textures/terrain_texture.json", {"resource_pack_name": "wallpapercraft",
         "texture_name": "atlas.terrain", "padding": 8, "num_mip_levels": 4, "texture_data": terrain})
    dump(RP / "blocks.json", sounds)
    dump(RP / "models/blocks/carpet.geo.json", carpet_geometry())
    write_glass_resources()

    tools = ["paintbrush", "pressblank"] + ["press" + pattern for pattern in PATTERNS]
    tools += ["press" + colour for colour in COLOURS] + ["pressvariant" + str(n) for n in range(15)]
    item_textures = {}
    for tool in tools:
        model = load(assets / "models/item" / (tool + ".json"))
        texture_source = model["textures"]["layer0"].split(":", 1)[1]
        texture_path = "textures/" + texture_source.replace("item/", "items/wallpapercraft/", 1)
        key = "wallpapercraft_" + tool
        copy_asset("textures/" + texture_source + ".png", RP / (texture_path + ".png"))
        item_textures[key] = {"textures": texture_path}
        dump(BP / "netease_items_beh" / (tool + ".json"), {"format_version": "1.10", "minecraft:item": {
            "description": {"identifier": identifier(tool), "category": "wallpapercraft"},
            "components": {"minecraft:max_stack_size": 64 if tool == "pressblank" else 1},
        }})
        dump(RP / "netease_items_res" / (tool + ".json"), {"format_version": "1.10", "minecraft:item": {
            "description": {"identifier": identifier(tool)},
            "components": {"minecraft:icon": key, "minecraft:hand_equipped": tool == "paintbrush"},
        }})
        for locale, lang in texts.items():
            translations[locale]["item." + identifier(tool) + ".name"] = lang.get("item.wallpapercraft." + tool, tool)
    dump(RP / "textures/item_texture.json", {"resource_pack_name": "wallpapercraft",
         "texture_name": "atlas.items", "texture_data": item_textures})

    groups = []
    for pattern in PATTERNS + ("carpet",):
        for colour in COLOURS:
            items = [r["identifier"] for r in records if r["colour"] == colour and
                     ((r["carpet"] and pattern == "carpet") or (not r["carpet"] and r["pattern"] == pattern))]
            group = "itemGroup.name.wallpapercraft_" + pattern + "_" + colour
            groups.append({"group_name": group, "icon": items[0], "list": items})
            translations["en_US"][group] = ("Wool Carpet" if pattern == "carpet" else pattern.title()) + " - " + colour.title()
            translations["zh_CN"][group] = ("羊毛地毯" if pattern == "carpet" else ZH_PATTERNS[pattern]) + " · " + ZH_COLOURS[colour] + "色"
    for suffix, items in (("materials", [identifier("compressed"), identifier("hardened")]),
                          ("tools", [identifier(name) for name in tools])):
        key = "itemGroup.name.wallpapercraft_" + suffix
        groups.append({"group_name": key, "icon": items[0], "list": items})
        translations["en_US"][key] = suffix.title()
        translations["zh_CN"][key] = "基础材料" if suffix == "materials" else "画笔与模板"
    dump(BP / "netease_group/group_config.json", {"groups": groups})
    dump(BP / "netease_tab/category_config.json", {"category": [{"name": "wallpapercraft",
         "labelText": "itemCategory.name.wallpapercraft", "icon": "textures/items/wallpapercraft/paintbrush",
         "sort_by_identifier": False}]})
    for locale, lines in translations.items():
        lines["itemCategory.name.wallpapercraft"] = "墙纸创造" if locale == "zh_CN" else "WallpaperCraft"
        path = RP / "texts" / (locale + ".lang")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(key + "=" + value.replace("\n", " ") for key, value in sorted(lines.items())) + "\n", encoding="utf-8")
    dump(RP / "texts/languages.json", ["en_US", "zh_CN"])
    copy_asset("sounds/block_change_in_world.ogg", RP / "sounds/wallpapercraft/block_change_in_world.ogg")
    dump(RP / "sounds/sound_definitions.json", {"format_version": "1.14.0", "sound_definitions": {
        "wallpapercraft.block_change": {"category": "block", "sounds": ["sounds/wallpapercraft/block_change_in_world"]},
    }})
    recipe_count = port_recipes(source / "src/main/resources/data/wallpapercraft/recipes")
    for pack in (BP, RP):
        shutil.copyfile(source / "LICENSE", pack / "LICENSE-WallpaperCraft.txt")
        (pack / "CREDITS.txt").write_text(
            "WallpaperCraft NetEase port\nhttps://github.com/Ommina/WallpaperCraft\n"
            "Source: " + commit + "\nMIT license: see LICENSE-WallpaperCraft.txt.\n"
            "Code: Ommina. Original textures: AarronMc / oliviaoliviasson.\n"
            "Wood plank textures: toby20_. This is an independent port, not an official release.\n", encoding="utf-8")
    (BP / "entities").mkdir(exist_ok=True)
    studio = load(ROOT / "studio.json")
    studio["CodeEnable"] = True
    dump(ROOT / "studio.json", studio)
    dump(ROOT / "docs/port_catalogue.json", {"source_url": "https://github.com/Ommina/WallpaperCraft",
         "source_commit": commit, "runtime": str(runtime), "runtime_baseline": BASELINE,
         "blocks": records, "tools": [identifier(tool) for tool in tools],
         "recipes": recipe_count, "groups": len(groups), "active_extensions": [],
         "extensions": {}, "extension_counts": {}, "asset_sha256": hashes})
    print("Built %d blocks, %d tools, %d textures, %d recipes, %d groups" %
          (len(records), len(tools), len(terrain), recipe_count, len(groups)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--runtime", type=Path, required=True)
    args = parser.parse_args()
    build(args.source.resolve(), args.runtime.resolve())
