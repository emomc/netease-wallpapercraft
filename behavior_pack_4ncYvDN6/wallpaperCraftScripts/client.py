import mod.client.extraClientApi as clientApi
from .common import NAMESPACE, item_name, parse_block


class WallpaperCraftClient(clientApi.GetClientSystemCls()):
    def __init__(self, namespace, name):
        super(WallpaperCraftClient, self).__init__(namespace, name)
        self.player = clientApi.GetLocalPlayerId()
        self.factory = clientApi.GetEngineCompFactory()
        self.ListenForEvent(NAMESPACE, "WallpaperCraftServer", "WallpaperCraftSound", self, self.on_sound)
        self.listeners = (("ClientItemTryUseEvent", self.on_try_use), ("ClientItemUseOnEvent", self.on_use_on))
        for event, callback in self.listeners:
            self.ListenForEvent(clientApi.GetEngineNamespace(), clientApi.GetEngineSystemName(), event, self, callback)

    def Destroy(self):
        self.UnListenForEvent(NAMESPACE, "WallpaperCraftServer", "WallpaperCraftSound", self, self.on_sound)
        for event, callback in self.listeners:
            self.UnListenForEvent(clientApi.GetEngineNamespace(), clientApi.GetEngineSystemName(), event, self, callback)

    def can_cycle(self):
        item = self.factory.CreateItem(self.player).GetPlayerItem(clientApi.GetMinecraftEnum().ItemPosType.CARRIED, 0)
        return parse_block(item_name(item)) and self.factory.CreatePlayer(self.player).isSneaking()

    def on_try_use(self, args):
        if self.can_cycle():
            args["cancel"] = True
            self.NotifyToServer("WallpaperCraftCycle", {"playerId": self.player})

    def on_use_on(self, args):
        if self.can_cycle():
            args["ret"] = True
            self.NotifyToServer("WallpaperCraftCycle", {"playerId": self.player})

    def on_sound(self, args):
        factory = clientApi.GetEngineCompFactory()
        level = clientApi.GetLevelId()
        if factory.CreateGame(level).GetCurrentDimension() != args.get("dimensionId"):
            return
        pos = args.get("pos")
        if isinstance(pos, (list, tuple)) and len(pos) == 3:
            factory.CreateCustomAudio(level).PlayCustomMusic("wallpapercraft.block_change", tuple(pos), 1, 1, False, None)
