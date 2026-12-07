import mod.server.extraServerApi as serverApi
from .common import (ACTIVE_EXTENSIONS, AIR, NAMESPACE, REGISTERED_BLOCKS, REGISTERED_ITEMS, VERSION, ActionGuard, convert, cycle_variant, is_tool, item_name,
                     parse_block, replace_item)


class WallpaperCraftServer(serverApi.GetServerSystemCls()):
    def __init__(self, namespace, name):
        super(WallpaperCraftServer, self).__init__(namespace, name)
        self.level = serverApi.GetLevelId()
        self.factory = serverApi.GetEngineCompFactory()
        self.blocks = self.factory.CreateBlockInfo(self.level)
        self.game = self.factory.CreateGame(self.level)
        self.positions = serverApi.GetMinecraftEnum().ItemPosType
        self.tick = 0
        self.guard = ActionGuard()
        self.busy = set()
        self.listeners = (("ServerItemUseOnEvent", self.on_use_on),
                          ("ServerItemTryUseEvent", self.on_try_use),
                          ("ServerEntityTryPlaceBlockEvent", self.on_try_place),
                          ("BlockNeighborChangedServerEvent", self.on_neighbor),
                          ("OnScriptTickServer", self.on_tick))
        for event, callback in self.listeners:
            self.ListenForEvent(serverApi.GetEngineNamespace(), serverApi.GetEngineSystemName(), event, self, callback)
        self.ListenForEvent(NAMESPACE, "WallpaperCraftClient", "WallpaperCraftCycle", self, self.on_cycle_request)
        print("[WallpaperCraft] loaded " + VERSION + ": " + str(REGISTERED_BLOCKS) +
              " blocks, " + str(REGISTERED_ITEMS) + " items; active extensions: " +
              (", ".join(ACTIVE_EXTENSIONS) if ACTIVE_EXTENSIONS else "none"))

    def Destroy(self):
        for event, callback in self.listeners:
            self.UnListenForEvent(serverApi.GetEngineNamespace(), serverApi.GetEngineSystemName(), event, self, callback)
        self.UnListenForEvent(NAMESPACE, "WallpaperCraftClient", "WallpaperCraftCycle", self, self.on_cycle_request)
        self.guard.actions.clear()
        self.busy.clear()

    def on_tick(self, args=None):
        self.tick += 1
        if self.tick % 40 == 0:
            self.guard.prune(self.tick)

    def position(self, args):
        for keys in (("x", "y", "z"), ("posX", "posY", "posZ")):
            if all(args.get(key) is not None for key in keys):
                return tuple(int(args[key]) for key in keys)
        return None

    def carried(self, player):
        return self.factory.CreateItem(player).GetPlayerItem(self.positions.CARRIED, 0, True)

    def editable(self, player):
        return player and self.game.GetPlayerGameType(player) in (0, 1)

    def sneaking(self, player):
        return self.factory.CreatePlayer(player).isSneaking()

    def cycle_held(self, player):
        item = self.carried(player)
        target = cycle_variant(item_name(item))
        if not target or self.guard.duplicate(("held", player), self.tick):
            return
        comp = self.factory.CreateItem(player)
        slot = comp.GetSelectSlotId()
        if slot is None or slot < 0:
            return
        key = (self.positions.INVENTORY, slot)
        result = comp.SetPlayerAllItems({key: replace_item(item, target)})
        if not result or not result.get(key):
            print("[WallpaperCraft] held variant write failed for " + str(player))

    def on_try_use(self, args):
        player = args.get("playerId")
        if not self.editable(player):
            return
        item = self.carried(player)
        if parse_block(item_name(item)) and self.sneaking(player):
            args["cancel"] = True
            self.cycle_held(player)

    def on_cycle_request(self, args):
        player = args.get("playerId")
        # The client sends no item/target, and all authority stays on the server.
        if self.editable(player) and self.sneaking(player):
            self.cycle_held(player)

    def on_use_on(self, args):
        player = args.get("entityId")
        if not self.editable(player):
            return
        tool = item_name(self.carried(player))
        if parse_block(tool) and self.sneaking(player):
            args["ret"] = True
            self.cycle_held(player)
            return
        if not is_tool(tool):
            return
        pos = self.position(args)
        dim = args.get("dimensionId")
        if pos is None or dim is None:
            return
        source = (self.blocks.GetBlockNew(pos, dim) or {}).get("name", "")
        if not parse_block(source):
            return
        args["ret"] = True
        # Held-use callbacks can change face and tool, so neither belongs in the key.
        if self.guard.duplicate(("paint", player, dim) + pos, self.tick):
            return
        target = convert(source, tool)
        if not target or target == source:
            return
        if self.sneaking(player):
            self.convert_inventory(player, source, target)
            return
        key = (dim,) + pos
        if key in self.busy:
            return
        self.busy.add(key)
        try:
            if not self.blocks.SetBlockNew(pos, {"name": target, "aux": 0}, 0, dim, True, updateNeighbors=True):
                print("[WallpaperCraft] block conversion failed: " + source + " -> " + target)
            else:
                self.NotifyToClient(player, "WallpaperCraftSound", {"pos": pos, "dimensionId": dim})
        finally:
            self.busy.discard(key)

    def convert_inventory(self, player, source, target):
        comp = self.factory.CreateItem(player)
        changes = {}
        for slot in range(36):
            item = comp.GetPlayerItem(self.positions.INVENTORY, slot, True)
            if item_name(item) == source and item.get("count", 0) > 0:
                changes[(self.positions.INVENTORY, slot)] = replace_item(item, target)
        if changes:
            results = comp.SetPlayerAllItems(changes) or {}
            if any(not results.get(key) for key in changes):
                print("[WallpaperCraft] some inventory conversions failed for " + str(player))

    def supported(self, pos, dim):
        below = self.blocks.GetBlockNew((pos[0], pos[1] - 1, pos[2]), dim)
        if below is None:
            return None
        return below.get("name") not in AIR

    def on_try_place(self, args):
        source = parse_block(args.get("fullName"))
        if not source or source[3] is not True:
            return
        pos, dim = self.position(args), args.get("dimensionId")
        if pos is not None and dim is not None and self.supported(pos, dim) is False:
            args["cancel"] = True

    def on_neighbor(self, args):
        pos, dim = self.position(args), args.get("dimensionId")
        if pos is None or dim is None:
            return
        key = (dim,) + pos
        if key in self.busy:
            return
        source = parse_block((self.blocks.GetBlockNew(pos, dim) or {}).get("name"))
        if not source or source[3] is not True or self.supported(pos, dim) is not False:
            return
        self.busy.add(key)
        try:
            self.blocks.SetBlockNew(pos, {"name": "minecraft:air", "aux": 0}, 1, dim, True, updateNeighbors=True)
        finally:
            self.busy.discard(key)

