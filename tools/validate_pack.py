"""Verify the migrated packs and all generated reference chains before packaging."""

import ast
import hashlib
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BP = ROOT / "behavior_pack_4ncYvDN6"
RP = ROOT / "resource_pack_GsKwip3W"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def version(value):
    if isinstance(value, str):
        return tuple(int(number) for number in value.split("."))
    return tuple(value)


def validate_culling_reference(component, geometry, culling):
    model = component["identifier"] if isinstance(component, dict) else component
    require(model == "minecraft:geometry.full_block" or model in geometry, "Missing geometry: " + model)
    if not isinstance(component, dict) or "culling" not in component:
        return
    name = component["culling"]
    require(name in culling, "Missing culling rules: " + name)
    require(model in geometry, "Culling requires custom geometry: " + model)
    bones = {bone["name"]: bone for bone in geometry[model]["bones"]}
    faces = {"north", "south", "east", "west", "up", "down"}
    for rule in culling[name]["rules"]:
        require(rule["direction"] in faces, "Invalid culling direction: " + name)
        require(rule.get("condition") in (None, "same_block", "same_block_permutation", "same_culling_layer"),
                "Invalid culling condition: " + name)
        require(isinstance(rule.get("cull_against_full_and_opaque", True), bool),
                "Invalid opaque culling flag: " + name)
        part = rule["geometry_part"]
        require(part["bone"] in bones, "Missing culling bone: " + name)
        if "cube" in part:
            cubes = bones[part["bone"]].get("cubes", [])
            require(type(part["cube"]) is int and 0 <= part["cube"] < len(cubes),
                    "Missing culling cube: " + name)
        if "face" in part:
            require("cube" in part and part["face"] in faces, "Invalid culling face: " + name)


def item_references(value):
    if isinstance(value, dict):
        for key, child in value.items():
            if key == "item" and isinstance(child, str):
                yield child
            else:
                yield from item_references(child)
    elif isinstance(value, list):
        for child in value:
            yield from item_references(child)


def validate_vanilla(runtime):
    data = runtime / "data"
    known = {"minecraft:" + key.removeprefix("minecraft:") for key in
             read(data / "resource_packs/vanilla/blocks.json") if key != "format_version"}
    for path in (data / "behavior_packs/vanilla/recipes").glob("*.json"):
        known.update(name if ":" in name else "minecraft:" + name for name in item_references(read(path)))
    actual = set()
    for path in (BP / "recipes").glob("*.json"):
        actual.update(name for name in item_references(read(path)) if name.startswith("minecraft:"))
    missing = actual - known
    require(not missing, "Ingredients absent from the selected vanilla runtime: " + ", ".join(sorted(missing)))
    return len(actual)


def validate():
    catalogue = read(ROOT / "docs/port_catalogue.json")
    require(not catalogue.get("active_extensions") and not catalogue.get("extensions") and
            not catalogue.get("extension_counts"), "Only base WallpaperCraft may be registered")
    baseline = tuple(catalogue["runtime_baseline"])
    manifests = [read(pack / "manifest.json") for pack in (BP, RP)]
    uuids = [entry["header"]["uuid"] for entry in manifests]
    uuids += [module["uuid"] for entry in manifests for module in entry["modules"]]
    require(len(uuids) == len(set(uuids)), "Duplicate manifest UUID")
    require(manifests[0]["header"]["version"] == manifests[1]["header"]["version"], "BP/RP version mismatch")
    require(manifests[0]["dependencies"] == [{"uuid": manifests[1]["header"]["uuid"],
            "version": manifests[1]["header"]["version"]}], "Resource dependency mismatch")
    for pack, manifest in zip((BP, RP), manifests):
        require(version(manifest["header"]["min_engine_version"]) <= baseline, "Runtime baseline exceeded")
        require(all(module["version"] == manifest["header"]["version"] for module in manifest["modules"]), "Module version mismatch")
        require((pack / "LICENSE-WallpaperCraft.txt").is_file(), "Missing upstream license")
        require((pack / "CREDITS.txt").is_file(), "Missing upstream credits")
        require(not list(pack.glob("LICENSE-WallpaperCraft-*.txt")), "Leftover extension license")
        for path in pack.rglob("*.json"):
            data = read(path)
            if isinstance(data, dict) and isinstance(data.get("format_version"), str):
                require(version(data["format_version"]) <= baseline, "Unsupported format: " + str(path))
    textures = read(RP / "textures/terrain_texture.json")["texture_data"]
    item_textures = read(RP / "textures/item_texture.json")["texture_data"]
    for registry in (textures, item_textures):
        for key, value in registry.items():
            require((RP / (value["textures"] + ".png")).is_file(), "Missing texture: " + key)
    sizes = set()
    for path in (RP / "textures").rglob("*.png"):
        with Image.open(path) as image:
            sizes.add(image.size)
            require(image.width in (16, 32, 64) and image.height in (16, 32, 64), "Unexpected PNG size: " + str(path))
            image.verify()
    for path, digest in catalogue["asset_sha256"].items():
        require(hashlib.sha256((RP / path).read_bytes()).hexdigest() == digest, "Modified upstream asset: " + path)
    geometry = {}
    for path in (RP / "models").rglob("*.json"):
        for entry in read(path).get("minecraft:geometry", []):
            name = entry["description"]["identifier"]
            require(name not in geometry, "Duplicate geometry: " + name)
            geometry[name] = entry
    culling = {}
    for path in (RP / "block_culling").glob("*.json"):
        entry = read(path)["minecraft:block_culling_rules"]
        name = entry["description"]["identifier"]
        require(name not in culling, "Duplicate culling rules: " + name)
        culling[name] = entry
    languages = {}
    for locale in ("zh_CN", "en_US"):
        lines = (RP / "texts" / (locale + ".lang")).read_text(encoding="utf-8").splitlines()
        languages[locale] = dict(line.split("=", 1) for line in lines if line and not line.startswith("#"))
        require(len(languages[locale]) == len(lines), "Duplicate/malformed language keys")
    blocks = {}
    for path in (BP / "blocks").glob("*.json"):
        data = read(path)["minecraft:block"]
        name = data["description"]["identifier"]
        require(name not in blocks, "Duplicate block: " + name)
        blocks[name] = data
        components = data["components"]
        for values in [components] + [entry["components"] for entry in data.get("permutations", [])]:
            model = values.get("minecraft:geometry", components["minecraft:geometry"])
            validate_culling_reference(model, geometry, culling)
            if "minecraft:loot" in values:
                require((BP / values["minecraft:loot"]).is_file(), "Missing permutation loot: " + name)
            if "minecraft:item_visual" in values:
                require(values["minecraft:item_visual"]["geometry"] in geometry, "Missing item geometry: " + name)
        for value in components["minecraft:material_instances"].values():
            require(value["texture"] in textures, "Unregistered terrain key: " + name)
        table = BP / components["minecraft:loot"]
        require(table.is_file(), "Missing loot table: " + name)
        loot = read(table)["pools"][0]["entries"][0]
        require(loot["name"] == name, "Drop identifier mismatch: " + name)
        require(all(components["minecraft:display_name"] in keys for keys in languages.values()), "Missing block translation: " + name)
        states = data["description"].get("states", {})
        require(all(isinstance(values, list) and 0 < len(values) <= 16 for values in states.values()), "Invalid block state enum")
        require(sum((len(values) - 1).bit_length() for values in states.values()) <= 16, "Too many block state bits")
        trait_bits = {"minecraft:cardinal_direction": 2, "minecraft:vertical_half": 1}
        require(sum((len(values) - 1).bit_length() for values in states.values()) +
                sum(trait_bits[state] for trait in data["description"].get("traits", {}).values()
                    for state in trait["enabled_states"]) <= 16, "Too many total shape/trait bits")
    require(len(blocks) == len(catalogue["blocks"]), "Registered block count mismatch")
    require(len(blocks) == 2417 and all(not record.get("extension") for record in catalogue["blocks"]),
            "Base block registration count mismatch")
    require(set(blocks) == {entry["identifier"] for entry in catalogue["blocks"]}, "Catalogue mismatch")
    require(len(textures) == 2302, "Expected 2302 terrain textures")
    resource_blocks = read(RP / "blocks.json")
    require(set(resource_blocks) - {"format_version"} == set(blocks), "Block sound mapping mismatch")
    items = {}
    for path in (BP / "netease_items_beh").glob("*.json"):
        item = read(path)["minecraft:item"]
        name = item["description"]["identifier"]
        require(name not in items and name not in blocks, "Duplicate item: " + name)
        items[name] = item
        client = read(RP / "netease_items_res" / path.name)["minecraft:item"]
        require(client["description"]["identifier"] == name, "Item BP/RP mismatch")
        require(client["components"]["minecraft:icon"] in item_textures, "Missing item icon")
        require(all("item." + name + ".name" in keys for keys in languages.values()), "Missing item translation")
    require(len(items) == 45 and set(items) == set(catalogue["tools"]), "Tool catalogue mismatch")
    identifiers = set(blocks) | set(items)
    groups = read(BP / "netease_group/group_config.json")["groups"]
    categories = read(BP / "netease_tab/category_config.json")["category"]
    require(len(categories) == 1 and categories[0]["name"] == "wallpapercraft", "Base creative tab mismatch")
    require(all(category["labelText"] in keys for category in categories for keys in languages.values()), "Missing category translation")
    category_names = {category["name"] for category in categories}
    require(all(block["description"]["category"] in category_names for block in blocks.values()), "Unknown creative category")
    grouped = []
    require(isinstance(groups, list) and len(groups) == catalogue["groups"], "Invalid group array")
    for group in groups:
        require(len(group["list"]) >= 2 and group["icon"] in group["list"], "Invalid group icon/size")
        require(all(item in identifiers for item in group["list"]), "Unknown group item")
        require(all(group["group_name"] in keys for keys in languages.values()), "Missing group translation")
        grouped.extend(group["list"])
    require(set(grouped) == identifiers and len(grouped) == len(set(grouped)), "Ungrouped or multiply grouped item")
    recipe_ids = set()
    for path in (BP / "recipes").glob("*.json"):
        data = read(path)
        component = next(key for key in data if key.startswith("minecraft:recipe_"))
        recipe = data[component]
        name = recipe["description"]["identifier"]
        require(name not in recipe_ids, "Duplicate recipe identifier")
        recipe_ids.add(name)
        if component != "minecraft:recipe_furnace":
            require(recipe["unlock"] == {"context": "AlwaysUnlocked"}, "Missing/invalid recipe unlock: " + name)
            refs = list(recipe.get("key", {}).values()) + recipe.get("ingredients", []) + [recipe["result"]]
            for entry in refs:
                ref = entry.get("item", "")
                require(ref.startswith("minecraft:") or ref in identifiers or not ref, "Unknown recipe item: " + ref)
                require(entry.get("tag", "") in ("", "minecraft:planks", "minecraft:wool"), "Unsupported recipe tag")
            if component == "minecraft:recipe_shaped":
                pattern = recipe["pattern"]
                require(1 <= len(pattern) <= 3 and len({len(row) for row in pattern}) == 1, "Invalid shaped pattern")
                require(1 <= len(pattern[0]) <= 3, "Invalid pattern width")
                require({character for row in pattern for character in row if character != " "} == set(recipe["key"]), "Recipe key mismatch")
            else:
                require(1 <= len(recipe["ingredients"]) <= 9, "Invalid ingredient count")
        else:
            require(recipe["input"] in identifiers and recipe["output"] in identifiers, "Invalid furnace reference")
    require(len(recipe_ids) == catalogue["recipes"], "Recipe count mismatch")
    require(len(recipe_ids) == 237 and not list((BP / "recipes").glob("ext_*.json")), "Leftover extension recipes")
    require(not (RP / "models/blocks/extensions.geo.json").exists(), "Leftover extension geometry")
    require(not (BP / "wallpaperCraftScripts/shapes.py").exists(), "Leftover extension runtime")
    require(not list((BP / "loot_tables/blocks").glob("*_slab_double.json")), "Leftover double slab loot")
    runtime_metadata = {}
    for path in (BP / "wallpaperCraftScripts").glob("*.py"):
        syntax = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        if path.name == "common.py":
            for node in syntax.body:
                if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                    key = node.targets[0].id
                    if key in ("VERSION", "REGISTERED_BLOCKS", "REGISTERED_ITEMS", "ACTIVE_EXTENSIONS"):
                        runtime_metadata[key] = ast.literal_eval(node.value)
    require(runtime_metadata.get("VERSION") == ".".join(str(part) for part in manifests[0]["header"]["version"]),
            "Runtime script version mismatch")
    require(runtime_metadata.get("REGISTERED_BLOCKS") == len(blocks), "Runtime script block count mismatch")
    require(runtime_metadata.get("REGISTERED_ITEMS") == len(items), "Runtime script item count mismatch")
    require(tuple(runtime_metadata.get("ACTIVE_EXTENSIONS", ())) == tuple(catalogue.get("active_extensions", [])),
            "Runtime script active extensions mismatch")
    require(read(ROOT / "studio.json")["CodeEnable"] is True, "Mod Python disabled")
    runtime = Path(catalogue["runtime"])
    if runtime.exists():
        validate_vanilla(runtime)
    summary = {"blocks": len(blocks), "items": len(items), "textures": len(textures),
               "recipes": len(recipe_ids), "groups": len(groups), "png_sizes": sorted(sizes)}
    print("PACK VALIDATION OK: " + json.dumps(summary))
    return summary


if __name__ == "__main__":
    try:
        validate()
    except (KeyError, ValueError, OSError, SyntaxError) as error:
        print("PACK VALIDATION FAILED: " + str(error), file=sys.stderr)
        raise SystemExit(1)
