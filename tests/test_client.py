import importlib
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "behavior_pack_4ncYvDN6"))
from wallpaperCraftScripts.common import PREFIX, block_name


class ClientSystem(object):
    def __init__(self, namespace, name):
        self.messages = []
        self.subscriptions = []

    def ListenForEvent(self, namespace, system, event, owner, callback):
        self.subscriptions.append(event)

    def UnListenForEvent(self, namespace, system, event, owner, callback):
        self.subscriptions.remove(event)

    def NotifyToServer(self, event, payload):
        self.messages.append((event, payload))


class ClientTests(unittest.TestCase):
    def setUp(self):
        self.factory = MagicMock()
        self.factory.CreateItem.return_value.GetPlayerItem.return_value = {"itemName": block_name("solid", "gray", 0)}
        self.factory.CreatePlayer.return_value.isSneaking.return_value = True
        api = types.ModuleType("mod.client.extraClientApi")
        api.GetClientSystemCls = lambda: ClientSystem
        api.GetEngineCompFactory = lambda: self.factory
        api.GetLocalPlayerId = lambda: "player"
        api.GetLevelId = lambda: "level"
        api.GetMinecraftEnum = lambda: types.SimpleNamespace(ItemPosType=types.SimpleNamespace(CARRIED=1))
        api.GetEngineNamespace = lambda: "Minecraft"
        api.GetEngineSystemName = lambda: "Engine"
        mod = types.ModuleType("mod")
        side = types.ModuleType("mod.client")
        mod.client = side
        side.extraClientApi = api
        with patch.dict(sys.modules, {"mod": mod, "mod.client": side, "mod.client.extraClientApi": api}):
            sys.modules.pop("wallpaperCraftScripts.client", None)
            client = importlib.import_module("wallpaperCraftScripts.client")
        self.client = client.WallpaperCraftClient("test", "test")

    def test_sneak_held_block_use_cancels_placement_and_requests_cycle(self):
        air, block = {}, {}
        self.client.on_try_use(air)
        self.client.on_use_on(block)
        self.assertTrue(air["cancel"])
        self.assertTrue(block["ret"])
        self.assertEqual(len(self.client.messages), 2)

    def test_template_events_are_never_cancelled_on_client(self):
        for tool in ("paintbrush", "pressred", "presssolid", "pressvariant0"):
            self.factory.CreateItem.return_value.GetPlayerItem.return_value = {"itemName": PREFIX + tool}
            air, block = {}, {}
            self.client.on_try_use(air)
            self.client.on_use_on(block)
            self.assertEqual(air, {})
            self.assertEqual(block, {})
        self.assertEqual(self.client.messages, [])

    def test_normal_use_can_place_blocks(self):
        self.factory.CreatePlayer.return_value.isSneaking.return_value = False
        args = {}
        self.client.on_use_on(args)
        self.assertEqual(args, {})

    def test_removed_extension_items_are_never_intercepted(self):
        for shape in ("stairs", "wall", "slab"):
            self.factory.CreateItem.return_value.GetPlayerItem.return_value = {"itemName": PREFIX + "solidgray_0_" + shape}
            for sneaking in (False, True):
                self.factory.CreatePlayer.return_value.isSneaking.return_value = sneaking
                air, block = {}, {}
                self.client.on_try_use(air)
                self.client.on_use_on(block)
                self.assertEqual(air, {})
                self.assertEqual(block, {})
        self.assertEqual(self.client.messages, [])

    def test_destroy_unsubscribes_all_client_listeners(self):
        self.client.Destroy()
        self.assertEqual(self.client.subscriptions, [])


if __name__ == "__main__":
    unittest.main()
