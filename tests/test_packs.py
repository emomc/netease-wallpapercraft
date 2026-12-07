import io
import json
import sys
import unittest
import zipfile
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from build_wallpapercraft import (FACES, GLASS, GLASS_CULLING, GLASS_GEOMETRY,
                                 block_definition, decorative_names,
                                 glass_culling_rules, glass_geometry,
                                 glass_geometry_component, remap_ingredient,
                                 target_name, trim_pattern)
from validate_pack import BP, RP, read, validate, validate_culling_reference
sys.path.insert(0, str(BP))
from wallpaperCraftScripts.common import ACTIVE_EXTENSIONS, REGISTERED_BLOCKS


def archive_paths():
    version = ".".join(str(part) for part in read(BP / "manifest.json")["header"]["version"])
    stem = "WallpaperCraft_NetEase_" + version
    return ROOT / "dist" / (stem + ".mcaddon"), ROOT / "dist" / (stem + "_CodeReview.zip")


class PackTests(unittest.TestCase):
    def test_entire_pack_reference_graph(self):
        summary = validate()
        self.assertEqual(summary["blocks"], 2417)
        self.assertEqual(summary["recipes"], 237)
        self.assertEqual(summary["groups"], 170)
        self.assertEqual(ACTIVE_EXTENSIONS, ())
        self.assertEqual(REGISTERED_BLOCKS, 2417)
        self.assertEqual(read(ROOT / "docs/port_catalogue.json")["active_extensions"], [])

    def test_glass_uses_original_alpha_and_blend(self):
        for pattern in ("frostedglass", "texturedglass", "tintedglass"):
            data = read(BP / "blocks" / (pattern + "blue_0.json"))["minecraft:block"]["components"]
            self.assertEqual(data["minecraft:material_instances"]["*"]["render_method"], "blend")
            self.assertEqual(data["minecraft:light_dampening"], 0)
            image = RP / "textures/blocks/wallpapercraft" / pattern / (pattern + "blue-0.png")
            with Image.open(image) as texture:
                self.assertLess(texture.convert("RGBA").getchannel("A").getextrema()[0], 255)

    def test_all_glass_blocks_reference_internal_face_culling(self):
        count = 0
        for pattern, _, _, name in decorative_names():
            if pattern not in GLASS:
                continue
            document = read(BP / "blocks" / (target_name(name) + ".json"))
            components = document["minecraft:block"]["components"]
            self.assertEqual(document["format_version"], "1.21.80", name)
            self.assertEqual(components["minecraft:geometry"], glass_geometry_component(), name)
            self.assertEqual(components["minecraft:material_instances"]["*"]["render_method"], "blend", name)
            self.assertFalse(components["minecraft:material_instances"]["*"]["ambient_occlusion"], name)
            self.assertFalse(components["netease:solid"]["value"], name)
            self.assertEqual(components["minecraft:light_dampening"], 0, name)
            count += 1
        self.assertEqual(count, 345)

    def test_glass_culling_only_removes_same_block_contact_faces(self):
        rules = read(RP / "block_culling/glass.culling.json")["minecraft:block_culling_rules"]
        self.assertEqual(rules["description"]["identifier"], GLASS_CULLING)
        self.assertEqual(len(rules["rules"]), 6)
        self.assertEqual({rule["direction"] for rule in rules["rules"]}, set(FACES))
        for rule in rules["rules"]:
            self.assertEqual(rule["condition"], "same_block")
            self.assertTrue(rule["cull_against_full_and_opaque"])
            self.assertEqual(rule["geometry_part"], {"bone": "glass", "cube": 0, "face": rule["direction"]})
        self.assertEqual(read(RP / "block_culling/glass.culling.json"), glass_culling_rules())

    def test_glass_geometry_keeps_six_complete_outer_faces(self):
        document = read(RP / "models/blocks/glass.geo.json")
        self.assertEqual(document, glass_geometry())
        model = document["minecraft:geometry"][0]
        self.assertEqual(model["description"]["identifier"], GLASS_GEOMETRY)
        self.assertEqual(model["description"]["texture_width"], 16)
        self.assertEqual(model["description"]["texture_height"], 16)
        self.assertEqual(len(model["bones"]), 1)
        bone = model["bones"][0]
        self.assertEqual(bone["name"], "glass")
        self.assertEqual(len(bone["cubes"]), 1)
        cube = bone["cubes"][0]
        self.assertEqual(cube["origin"], [-8, 0, -8])
        self.assertEqual(cube["size"], [16, 16, 16])
        self.assertEqual(set(cube["uv"]), set(FACES))
        for uv in cube["uv"].values():
            self.assertEqual(uv, {"uv": [0, 0], "uv_size": [16, 16]})

    def test_generator_keeps_glass_culling_and_opaque_blocks_unchanged(self):
        for pattern in GLASS:
            block = block_definition(pattern + "blue-0", pattern, "test")["minecraft:block"]
            self.assertEqual(block["components"]["minecraft:geometry"], glass_geometry_component())
            self.assertEqual(block["components"]["minecraft:material_instances"]["*"]["render_method"], "blend")
        opaque = block_definition("solidblue-0", "solid", "test")["minecraft:block"]["components"]
        self.assertEqual(opaque["minecraft:geometry"], "minecraft:geometry.full_block")
        self.assertEqual(opaque["minecraft:material_instances"]["*"]["render_method"], "opaque")
        carpet = block_definition("woolblue-0_carpet", "wool", "test", True)["minecraft:block"]["components"]
        self.assertEqual(carpet["minecraft:geometry"], "geometry.wallpapercraft.carpet")

    def test_culling_validator_rejects_missing_rules_or_geometry_parts(self):
        geometry = {GLASS_GEOMETRY: glass_geometry()["minecraft:geometry"][0]}
        rules = glass_culling_rules()["minecraft:block_culling_rules"]
        validate_culling_reference(glass_geometry_component(), geometry, {GLASS_CULLING: rules})
        with self.assertRaisesRegex(ValueError, "Missing culling rules"):
            validate_culling_reference(glass_geometry_component(), geometry, {})
        for key, value, error in (("bone", "missing", "bone"), ("cube", 1, "cube"), ("face", "invalid", "face")):
            broken = deepcopy(rules)
            broken["rules"][0]["geometry_part"][key] = value
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "culling " + error):
                validate_culling_reference(glass_geometry_component(), geometry, {GLASS_CULLING: broken})

    def test_lamps_emit_level_fifteen(self):
        for pattern in ("auralamp", "stonelamp"):
            self.assertEqual(read(BP / "blocks" / (pattern + "gray_0.json"))["minecraft:block"]["components"]["minecraft:light_emission"], 15)

    def test_carpet_model_and_collision_are_one_pixel_high(self):
        block = read(BP / "blocks/woolblue_0_carpet.json")["minecraft:block"]["components"]
        self.assertEqual(block["minecraft:collision_box"]["size"], [16, 1, 16])
        self.assertEqual(block["minecraft:item_visual"]["geometry"], "geometry.wallpapercraft.carpet")
        self.assertEqual(read(RP / "models/blocks/carpet.geo.json")["minecraft:geometry"][0]["bones"][0]["cubes"][0]["size"], [16, 1, 16])

    def test_item_icons_use_supported_direct_string(self):
        for path in (RP / "netease_items_res").glob("*.json"):
            data = read(path)["minecraft:item"]
            self.assertIsInstance(data["components"]["minecraft:icon"], str)
            self.assertNotIn("category", data["description"])

    def test_java_tags_and_terracotta_remap(self):
        self.assertEqual(remap_ingredient({"item": "minecraft:terracotta"}), {"item": "minecraft:hardened_clay"})
        self.assertEqual(remap_ingredient({"tag": "forge:dyes/blue"}), {"item": "minecraft:blue_dye"})
        self.assertEqual(remap_ingredient({"item": "minecraft:stone_brick_slab"}), {"item": "minecraft:stone_brick_slab"})
        self.assertEqual(remap_ingredient({"item": "minecraft:bricks"}), {"item": "minecraft:brick_block"})
        self.assertEqual(remap_ingredient({"item": "minecraft:sugar_cane"}), {"item": "minecraft:reeds"})
        with self.assertRaisesRegex(ValueError, "Unmapped"):
            remap_ingredient({"tag": "forge:unknown"})

    def test_empty_source_pattern_margins_are_removed(self):
        self.assertEqual(trim_pattern(["   ", "mb ", "   "]), ["mb"])
        self.assertEqual(trim_pattern(["  w", " p ", "s  "]), ["  w", " p ", "s  "])

    def test_two_wool_make_three_matching_carpets(self):
        for path in (BP / "recipes").glob("*_carpet.json"):
            body = read(path)["minecraft:recipe_shaped"]
            self.assertEqual(body["pattern"], ["##"])
            self.assertEqual(body["result"]["count"], 3)
            self.assertEqual(body["result"]["item"], body["key"]["#"]["item"] + "_carpet")
        self.assertEqual(len(list((BP / "recipes").glob("*_carpet.json"))), 115)

    def test_workspace_contains_no_extension_resources_or_modules(self):
        for suffix in ("stairs", "wall", "slab"):
            self.assertFalse(list((BP / "blocks").glob("*_" + suffix + ".json")))
            self.assertFalse(list((BP / "loot_tables/blocks").glob("*_" + suffix + "*.json")))
            self.assertFalse(list((BP / "recipes").glob("ext_" + suffix + "_*.json")))
        self.assertFalse((RP / "models/blocks/extensions.geo.json").exists())
        self.assertFalse((BP / "wallpaperCraftScripts/shapes.py").exists())
        for pack in (BP, RP):
            self.assertFalse(list(pack.glob("LICENSE-WallpaperCraft-*.txt")))
            self.assertNotIn("Shape extensions:", (pack / "CREDITS.txt").read_text(encoding="utf-8"))
        for locale in ("en_US", "zh_CN"):
            text = (RP / "texts" / (locale + ".lang")).read_text(encoding="utf-8")
            self.assertNotIn("wallpapercraft_ext_", text)
            self.assertNotIn("_stairs.name=", text)
            self.assertNotIn("_wall.name=", text)
            self.assertNotIn("_slab.name=", text)

    def test_compact_review_and_import_archive_structure(self):
        game, review = archive_paths()
        if not game.exists():
            self.skipTest("Run package_addon.py before archive checks")
        with zipfile.ZipFile(game) as archive:
            self.assertEqual(len(archive.namelist()), 2)
            for name in archive.namelist():
                with zipfile.ZipFile(io.BytesIO(archive.read(name))) as pack:
                    self.assertIn("manifest.json", pack.namelist())
                    self.assertFalse(any("__pycache__" in path for path in pack.namelist()))
        with zipfile.ZipFile(review) as archive:
            self.assertEqual({path.split("/", 1)[0] for path in archive.namelist()}, {"behavior_pack", "resource_pack"})
            self.assertIn("behavior_pack/entities/", archive.namelist())
            self.assertFalse(any("\\" in path for path in archive.namelist()))

    def test_packaged_runtime_scripts_match_workspace(self):
        game, review = archive_paths()
        if not game.exists() or not review.exists():
            self.skipTest("Run package_addon.py before archive checks")
        sources = sorted((BP / "wallpaperCraftScripts").glob("*.py"))
        self.assertEqual(len(sources), 5)
        with zipfile.ZipFile(game) as addon, zipfile.ZipFile(review) as upload:
            with zipfile.ZipFile(io.BytesIO(addon.read("WallpaperCraft_Behavior.mcpack"))) as behavior:
                for source in sources:
                    relative = source.relative_to(BP).as_posix()
                    self.assertEqual(behavior.read(relative), source.read_bytes(), relative)
                    self.assertEqual(upload.read("behavior_pack/" + relative), source.read_bytes(), relative)

    def test_release_archive_includes_every_glass_fix(self):
        glass_paths = ["blocks/" + target_name(name) + ".json"
                       for pattern, _, _, name in decorative_names() if pattern in GLASS]
        resources = ("models/blocks/glass.geo.json", "block_culling/glass.culling.json")
        expected_version = read(BP / "manifest.json")["header"]["version"]
        game, review = archive_paths()
        self.assertTrue(game.is_file() and review.is_file(), "Build the release before archive checks")
        with zipfile.ZipFile(game) as addon, zipfile.ZipFile(review) as upload:
            for filename, source, prefix, relatives in (
                    ("WallpaperCraft_Behavior.mcpack", BP, "behavior_pack/", glass_paths),
                    ("WallpaperCraft_Resources.mcpack", RP, "resource_pack/", resources)):
                with zipfile.ZipFile(io.BytesIO(addon.read(filename))) as pack:
                    manifest = json.loads(pack.read("manifest.json"))
                    self.assertEqual(manifest["header"]["version"], expected_version)
                    self.assertEqual(manifest["header"]["min_engine_version"], [1, 21, 80])
                    for relative in relatives:
                        expected = (source / relative).read_bytes()
                        self.assertEqual(pack.read(relative), expected, relative)
                        self.assertEqual(upload.read(prefix + relative), expected, relative)

    def test_base_archive_has_no_extensions_and_retains_tick_fix(self):
        game, review = archive_paths()
        self.assertTrue(game.is_file() and review.is_file(), "Build the base release before archive checks")
        with zipfile.ZipFile(game) as addon, zipfile.ZipFile(review) as upload:
            packs = {}
            for filename in addon.namelist():
                with zipfile.ZipFile(io.BytesIO(addon.read(filename))) as pack:
                    packs[filename] = {name: pack.read(name) for name in pack.namelist() if not name.endswith("/")}
            behavior = packs["WallpaperCraft_Behavior.mcpack"]
            resources = packs["WallpaperCraft_Resources.mcpack"]
            self.assertEqual(len([name for name in behavior if name.startswith("blocks/") and name.endswith(".json")]), 2417)
            self.assertIn("def on_tick(self, args=None):", behavior["wallpaperCraftScripts/server.py"].decode("utf-8"))
            for suffix in ("stairs", "wall", "slab"):
                self.assertEqual(sum(name.startswith("blocks/") and name.endswith("_" + suffix + ".json")
                                     for name in behavior), 0)
            self.assertEqual(len(json.loads(behavior["netease_tab/category_config.json"])["category"]), 1)
            self.assertEqual(len(json.loads(behavior["netease_group/group_config.json"])["groups"]), 170)
            self.assertNotIn("wallpaperCraftScripts/shapes.py", behavior)
            self.assertNotIn("models/blocks/extensions.geo.json", resources)
            self.assertFalse(any(name.startswith("recipes/ext_") for name in behavior))
            for source in (BP / "wallpaperCraftScripts").glob("*.py"):
                expected = source.read_bytes()
                relative = "wallpaperCraftScripts/" + source.name
                self.assertEqual(behavior[relative], expected)
                self.assertEqual(upload.read("behavior_pack/" + relative), expected)

    def test_release_packager_rejects_extensions(self):
        from package_addon import package
        with patch("package_addon.validate"), patch("package_addon.read", return_value={"active_extensions": ["slabs"]}):
            with self.assertRaisesRegex(ValueError, "only base WallpaperCraft"):
                package()

    def test_every_packaged_file_matches_base_workspace(self):
        from package_addon import files
        game, review = archive_paths()
        with zipfile.ZipFile(game) as addon, zipfile.ZipFile(review) as upload:
            self.assertIsNone(addon.testzip())
            self.assertIsNone(upload.testzip())
            for source, filename, prefix in ((BP, "WallpaperCraft_Behavior.mcpack", "behavior_pack/"),
                                              (RP, "WallpaperCraft_Resources.mcpack", "resource_pack/")):
                expected = {relative: path for path, relative in files(source)}
                with zipfile.ZipFile(io.BytesIO(addon.read(filename))) as pack:
                    self.assertIsNone(pack.testzip())
                    self.assertEqual({name for name in pack.namelist() if not name.endswith("/")}, set(expected))
                    self.assertEqual({name[len(prefix):] for name in upload.namelist()
                                      if name.startswith(prefix) and not name.endswith("/")}, set(expected))
                    for relative, path in expected.items():
                        self.assertEqual(pack.read(relative), path.read_bytes(), relative)
                        self.assertEqual(upload.read(prefix + relative), path.read_bytes(), relative)


if __name__ == "__main__":
    unittest.main()
