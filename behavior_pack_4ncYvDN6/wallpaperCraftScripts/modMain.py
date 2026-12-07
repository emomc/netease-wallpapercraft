from mod.common.mod import Mod
import mod.server.extraServerApi as serverApi
import mod.client.extraClientApi as clientApi
from .common import VERSION


@Mod.Binding(name="emomcemczhshkqzhchzWallpaperCraft", version=VERSION)
class WallpaperCraftMod(object):
    @Mod.InitServer()
    def init_server(self):
        serverApi.RegisterSystem("emomcemczhshkqzhchz", "WallpaperCraftServer",
                                 "wallpaperCraftScripts.server.WallpaperCraftServer")

    @Mod.InitClient()
    def init_client(self):
        clientApi.RegisterSystem("emomcemczhshkqzhchz", "WallpaperCraftClient",
                                 "wallpaperCraftScripts.client.WallpaperCraftClient")

    @Mod.DestroyServer()
    def destroy_server(self):
        pass

    @Mod.DestroyClient()
    def destroy_client(self):
        pass
