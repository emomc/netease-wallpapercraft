import importlib
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "behavior_pack_4ncYvDN6"))
from wallpaperCraftScripts.common import PREFIX, block_name


class EngineSystem(object):
    def __init__(self, namespace, name):
        self.subscriptions = []
        self.notifications = []
        self.callbacks = {}

    def ListenForEvent(self, namespace, system, event, owner, callback):
        self.subscriptions.append(event)
        self.callbacks[event] = callback

    def UnListenForEvent(self, namespace, system, event, owner, callback):
        self.subscriptions.remove(event)
        del self.callbacks[event]

    def NotifyToClient(self, player, event, payload):
        self.notifications.append((player, event, payload))


class ItemComponent(object):
    def __init__(self):
        self.inventory = {0: {"itemName": PREFIX + "paintbrush", "count": 1}}
        self.selected = 0
        self.writes = []

    def GetPlayerItem(self, position, slot, userdata):
        return self.inventory.get(self.selected if position == 1 else slot)

    def GetSelectSlotId(self):
        return self.selected

    def SetPlayerAllItems(self, changes):
        self.writes.append(changes)
        for (_, slot), item in changes.items():
            self.inventory[slot] = item
        return {key: True for key in changes}


class BlockComponent(object):
    def __init__(self):
        self.world = {(0, (1, 2, 3)): {"name": block_name("solid", "gray", 0), "aux": 0},
                      (0, (1, 1, 3)): {"name": "minecraft:stone", "aux": 0}}
        self.writes = []
        self.fail = False

    def GetBlockNew(self, pos, dim):
        return self.world.get((dim, pos))

    def SetBlockNew(self, pos, data, handling, dim, legacy, updateNeighbors):
        if self.fail:
            return False
        self.writes.append((pos, data, handling, dim, legacy, updateNeighbors))
        self.world[(dim, pos)] = dict(data)
        return True


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.items = ItemComponent()
        self.blocks = BlockComponent()
        self.game = MagicMock()
        self.game.GetPlayerGameType.return_value = 0
        self.player = MagicMock()
        self.player.isSneaking.return_value = False
        self.factory = MagicMock()
        self.factory.CreateItem.return_value = self.items
        self.factory.CreateBlockInfo.return_value = self.blocks
        self.factory.CreateGame.return_value = self.game
        self.factory.CreatePlayer.return_value = self.player
        api = types.ModuleType("mod.server.extraServerApi")
        api.GetServerSystemCls = lambda: EngineSystem
        api.GetEngineCompFactory = lambda: self.factory
        api.GetLevelId = lambda: "level"
        api.GetMinecraftEnum = lambda: types.SimpleNamespace(ItemPosType=types.SimpleNamespace(CARRIED=1, INVENTORY=0))
        api.GetEngineNamespace = lambda: "Minecraft"
        api.GetEngineSystemName = lambda: "Engine"
        mod = types.ModuleType("mod")
        side = types.ModuleType("mod.server")
        mod.server = side
        side.extraServerApi = api
        with patch.dict(sys.modules, {"mod": mod, "mod.server": side, "mod.server.extraServerApi": api}):
            sys.modules.pop("wallpaperCraftScripts.server", None)
            server = importlib.import_module("wallpaperCraftScripts.server")
        self.server = server.WallpaperCraftServer("test", "test")
        self.args = {"entityId": "player", "x": 1, "y": 2, "z": 3, "dimensionId": 0, "face": 2}

    def test_registered_tick_callback_accepts_no_event_payload(self):
        self.server.callbacks["OnScriptTickServer"]()
        self.assertEqual(self.server.tick, 1)

    def test_tick_callback_also_accepts_optional_payload(self):
        self.server.callbacks["OnScriptTickServer"]({})
        self.assertEqual(self.server.tick, 1)

    def test_ticks_prune_stale_actions_but_keep_recent_actions(self):
        stale, recent = ("held", "old-player"), ("held", "recent-player")
        self.server.guard.duplicate(stale, 0)
        for _ in range(39):
            self.server.callbacks["OnScriptTickServer"]()
        self.server.guard.duplicate(recent, self.server.tick)
        self.server.callbacks["OnScriptTickServer"]()
        self.assertEqual(self.server.tick, 40)
        self.assertNotIn(stale, self.server.guard.actions)
        self.assertIn(recent, self.server.guard.actions)

    def test_world_convert_reads_authoritative_hand_and_block(self):
        args = dict(self.args, blockName="minecraft:stone", itemDict={"itemName": PREFIX + "pressred"})
        self.server.on_use_on(args)
        self.assertTrue(args["ret"])
        self.assertEqual(self.blocks.world[(0, (1, 2, 3))]["name"], block_name("solid", "green", 0))
        self.assertEqual(len(self.blocks.writes), 1)
        self.assertTrue(self.blocks.writes[0][-1])
        self.assertEqual(len(self.server.notifications), 1)
        self.assertEqual(self.items.inventory[0]["count"], 1)

    def test_repeated_use_and_changed_face_are_one_action(self):
        self.server.on_use_on(dict(self.args))
        for tick in range(1, 40):
            self.server.callbacks["OnScriptTickServer"]()
            self.server.on_use_on(dict(self.args, face=tick % 6))
        self.assertEqual(len(self.blocks.writes), 1)
        for _ in range(11):
            self.server.callbacks["OnScriptTickServer"]()
        self.server.on_use_on(dict(self.args))
        self.assertEqual(len(self.blocks.writes), 2)

    def test_adventure_and_spectator_cannot_paint(self):
        for mode in (2, 3, -1):
            self.game.GetPlayerGameType.return_value = mode
            self.server.on_use_on(dict(self.args))
        self.assertEqual(self.blocks.writes, [])

    def test_vanilla_block_and_missing_position_are_untouched(self):
        self.blocks.world[(0, (1, 2, 3))] = {"name": "minecraft:stone"}
        args = dict(self.args)
        self.server.on_use_on(args)
        self.assertNotIn("ret", args)
        self.server.on_use_on({"entityId": "player"})
        self.assertEqual(self.blocks.writes, [])

    def test_sneak_template_transforms_only_matching_inventory_items(self):
        self.player.isSneaking.return_value = True
        self.items.inventory[0] = {"itemName": PREFIX + "pressbrick", "count": 1}
        self.items.inventory[1] = {"itemName": block_name("solid", "gray", 0), "count": 64, "userData": {"name": "kept"}}
        self.items.inventory[2] = {"itemName": block_name("solid", "red", 0), "count": 12}
        self.server.on_use_on(dict(self.args))
        self.assertEqual(self.items.inventory[1]["itemName"], block_name("brick", "gray", 0))
        self.assertEqual(self.items.inventory[1]["count"], 64)
        self.assertEqual(self.items.inventory[1]["userData"], {"name": "kept"})
        self.assertEqual(self.items.inventory[2]["itemName"], block_name("solid", "red", 0))
        self.assertEqual(self.items.inventory[0]["itemName"], PREFIX + "pressbrick")
        self.assertEqual(self.blocks.writes, [])

    def test_try_use_and_use_on_do_not_cycle_twice(self):
        self.player.isSneaking.return_value = True
        self.items.inventory[0] = {"itemName": block_name("solid", "gray", 14), "count": 32}
        args = {"playerId": "player"}
        self.server.on_try_use(args)
        self.server.on_use_on(dict(self.args))
        self.assertTrue(args["cancel"])
        self.assertEqual(self.items.inventory[0]["itemName"], block_name("solid", "gray", 0))
        self.assertEqual(self.items.inventory[0]["count"], 32)
        self.assertEqual(len(self.items.writes), 1)
        self.assertEqual(self.blocks.writes, [])

    def test_client_cycle_request_checks_authoritative_sneaking_hand_and_mode(self):
        self.items.inventory[0] = {"itemName": block_name("solid", "gray", 14), "count": 32}
        self.server.on_cycle_request({"playerId": "player", "itemName": block_name("solid", "red", 0)})
        self.assertEqual(self.items.writes, [])
        self.player.isSneaking.return_value = True
        self.game.GetPlayerGameType.return_value = 2
        self.server.on_cycle_request({"playerId": "player"})
        self.assertEqual(self.items.writes, [])
        self.game.GetPlayerGameType.return_value = 0
        self.server.on_cycle_request({"playerId": "player"})
        self.server.on_cycle_request({"playerId": "player"})
        self.assertEqual(len(self.items.writes), 1)
        self.assertEqual(self.items.inventory[0]["itemName"], block_name("solid", "gray", 0))

    def test_absent_cyan_variant_does_not_destroy_block_or_inventory(self):
        self.items.inventory[0] = {"itemName": PREFIX + "presscyan", "count": 1}
        self.blocks.world[(0, (1, 2, 3))] = {"name": block_name("solid", "gray", 14)}
        self.server.on_use_on(dict(self.args))
        self.assertEqual(self.blocks.writes, [])
        self.assertEqual(self.items.writes, [])

    def test_carpet_with_air_below_cannot_be_placed(self):
        self.blocks.world[(0, (1, 1, 3))] = {"name": "minecraft:air"}
        args = dict(self.args, fullName=block_name("wool", "blue", 0, True))
        self.server.on_try_place(args)
        self.assertTrue(args["cancel"])

    def test_carpet_support_removal_destroys_with_drops_once(self):
        self.blocks.world[(0, (1, 2, 3))] = {"name": block_name("wool", "blue", 0, True)}
        self.blocks.world[(0, (1, 1, 3))] = {"name": "minecraft:air"}
        args = {"posX": 1, "posY": 2, "posZ": 3, "dimensionId": 0}
        self.server.on_neighbor(args)
        self.server.on_neighbor(args)
        self.assertEqual(len(self.blocks.writes), 1)
        self.assertEqual(self.blocks.writes[0][2], 1)
        self.assertTrue(self.blocks.writes[0][-1])

    def test_unloaded_support_is_not_treated_as_air(self):
        self.blocks.world.pop((0, (1, 1, 3)))
        args = dict(self.args, fullName=block_name("wool", "blue", 0, True))
        self.server.on_try_place(args)
        self.assertNotIn("cancel", args)

    def test_destroy_unsubscribes_all_listeners(self):
        self.assertEqual(len(self.server.subscriptions), 6)
        self.server.Destroy()
        self.assertEqual(self.server.subscriptions, [])
        self.assertEqual(self.server.callbacks, {})
        self.assertEqual(self.server.guard.actions, {})
        self.assertEqual(self.server.busy, set())

    def test_failed_conversion_does_not_notify_or_change_inventory(self):
        self.blocks.fail = True
        self.server.on_use_on(dict(self.args))
        self.assertEqual(self.blocks.writes, [])
        self.assertEqual(self.server.notifications, [])
        self.assertEqual(self.items.writes, [])
        self.assertEqual(self.server.busy, set())

    def test_removed_extension_blocks_and_items_are_untouched(self):
        for shape in ("stairs", "wall", "slab"):
            self.blocks.world[(0, (1, 2, 3))] = {"name": PREFIX + "solidgray_0_" + shape}
            args = dict(self.args)
            self.server.on_use_on(args)
            self.assertNotIn("ret", args)
            self.items.inventory[0] = {"itemName": PREFIX + "solidgray_0_" + shape, "count": 2}
            self.player.isSneaking.return_value = True
            self.server.on_try_use({"playerId": "player"})
            self.server.on_use_on(dict(self.args))
            self.items.inventory[0] = {"itemName": PREFIX + "paintbrush", "count": 1}
        self.assertEqual(self.blocks.writes, [])
        self.assertEqual(self.items.writes, [])

    def test_base_server_has_no_extension_state_or_neighbor_queue(self):
        self.factory.CreateBlockState.assert_not_called()
        self.assertNotIn("EntityPlaceBlockAfterServerEvent", self.server.subscriptions)
        self.assertNotIn("BlockRemoveServerEvent", self.server.subscriptions)
        self.assertFalse(hasattr(self.server, "pending"))
        self.assertFalse(hasattr(self.server, "merge_slab"))


if __name__ == "__main__":
    unittest.main()
