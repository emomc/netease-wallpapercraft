import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "behavior_pack_4ncYvDN6"))
from wallpaperCraftScripts.common import (COLOURS, PATTERNS, PREFIX, ActionGuard, block_name,
    convert, cycle_variant, is_tool, parse_block, replace_item)


class ConversionTests(unittest.TestCase):
    def test_every_decorative_variant_roundtrips(self):
        names = set()
        for pattern in PATTERNS:
            for colour in COLOURS:
                for variant in range(10 if colour == "cyan" else 15):
                    name = block_name(pattern, colour, variant)
                    names.add(name)
                    self.assertEqual(parse_block(name), (pattern, colour, variant, False))
        self.assertEqual(len(names), 2300)

    def test_carpet_roundtrips_and_non_wool_carpet_is_rejected(self):
        for colour in COLOURS:
            for variant in range(10 if colour == "cyan" else 15):
                self.assertEqual(parse_block(block_name("wool", colour, variant, True)), ("wool", colour, variant, True))
        self.assertIsNone(block_name("brick", "blue", 0, True))
        self.assertIsNone(parse_block(PREFIX + "brickblue_0_carpet"))

    def test_foreign_and_base_material_blocks_are_not_convertible(self):
        for name in ("minecraft:stone", "wallpapercraft:solidgray-0", PREFIX + "hardened",
                     PREFIX + "compressed", PREFIX + "solidblue_15", PREFIX + "solidcyan_10", None):
            self.assertIsNone(parse_block(name))

    def test_removed_extension_names_cannot_be_parsed_or_created(self):
        for shape in ("stairs", "wall", "slab"):
            name = PREFIX + "solidgray_0_" + shape
            self.assertIsNone(parse_block(name))
            self.assertIsNone(block_name("solid", "gray", 0, shape))
            self.assertIsNone(convert(name, PREFIX + "paintbrush"))
            self.assertIsNone(cycle_variant(name))

    def test_paintbrush_cycles_and_skips_missing_cyan(self):
        self.assertEqual(convert(block_name("solid", "brown", 14), PREFIX + "paintbrush"), block_name("solid", "gray", 14))
        self.assertEqual(convert(block_name("solid", "brown", 9), PREFIX + "paintbrush"), block_name("solid", "cyan", 9))
        self.assertEqual(convert(block_name("solid", "yellow", 0), PREFIX + "paintbrush"), block_name("solid", "blue", 0))

    def test_colour_and_variant_presses_never_return_unregistered_blocks(self):
        self.assertIsNone(convert(block_name("floral", "blue", 14), PREFIX + "presscyan"))
        self.assertIsNone(convert(block_name("floral", "cyan", 9), PREFIX + "pressvariant14"))
        self.assertEqual(convert(block_name("floral", "cyan", 9), PREFIX + "pressvariant0"), block_name("floral", "cyan", 0))

    def test_pattern_press_preserves_colour_and_variant(self):
        self.assertEqual(convert(block_name("solid", "red", 7), PREFIX + "pressauralamp"), block_name("auralamp", "red", 7))

    def test_carpet_colour_and_variant_keep_shape(self):
        self.assertEqual(convert(block_name("wool", "blue", 0, True), PREFIX + "pressred"), block_name("wool", "red", 0, True))
        self.assertIsNone(convert(block_name("wool", "blue", 0, True), PREFIX + "pressbrick"))

    def test_variant_wraps_at_the_correct_palette_size(self):
        for colour in COLOURS:
            count = 10 if colour == "cyan" else 15
            self.assertEqual(cycle_variant(block_name("woodplank", colour, count - 1)), block_name("woodplank", colour, 0))

    def test_tools_exclude_blank_and_unregistered_jewel_stamp(self):
        for local in ("pressblank", "pressjewel", "pressstamp", "pressvariant15", "solidgray_0"):
            self.assertFalse(is_tool(PREFIX + local))
        self.assertTrue(is_tool(PREFIX + "pressvariant14"))

    def test_item_conversion_preserves_quantity_name_and_userdata(self):
        data = {"itemName": block_name("solid", "red", 0), "newItemName": block_name("solid", "red", 0),
                "count": 64, "auxValue": 3, "newAuxValue": 3, "userData": {"display": {"Name": "custom"}}, "extraId": "xyz"}
        result = replace_item(data, block_name("brick", "red", 0))
        self.assertEqual(result["count"], 64)
        self.assertEqual(result["userData"], data["userData"])
        self.assertEqual(result["extraId"], "xyz")
        self.assertEqual(result["auxValue"], 0)
        self.assertEqual(data["auxValue"], 3)

    def test_sliding_guard_suppresses_long_hold_but_allows_release(self):
        guard = ActionGuard()
        key = ("paint", "player", 0, 1, 2, 3)
        self.assertFalse(guard.duplicate(key, 0))
        for tick in range(1, 30):
            self.assertTrue(guard.duplicate(key, tick))
        self.assertFalse(guard.duplicate(key, 40))
        self.assertFalse(guard.duplicate(("paint", "other", 0, 1, 2, 3), 40))
        guard.prune(100)
        self.assertEqual(guard.actions, {})

    def test_all_tool_targets_belong_to_source_registered_set(self):
        valid = {block_name(pattern, colour, variant) for pattern in PATTERNS for colour in COLOURS
                 for variant in range(10 if colour == "cyan" else 15)}
        tools = [PREFIX + "paintbrush"] + [PREFIX + "press" + v for v in PATTERNS + COLOURS]
        tools += [PREFIX + "pressvariant" + str(n) for n in range(15)]
        for name in valid:
            for tool in tools:
                result = convert(name, tool)
                self.assertTrue(result is None or result in valid, (name, tool, result))


if __name__ == "__main__":
    unittest.main()
