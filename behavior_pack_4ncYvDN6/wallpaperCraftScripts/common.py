"""Pure conversion rules shared by the server and offline regression tests."""

NAMESPACE = "emomcemczhshkqzhchz"
VERSION = "1.2.3"
REGISTERED_BLOCKS = 2417
REGISTERED_ITEMS = 45
ACTIVE_EXTENSIONS = ()
PATTERNS = (
    "auralamp", "solid", "brick", "checkeredwool", "clay", "colouredbrick",
    "damask", "diagonallydotted", "dotted", "fancytiles", "floral", "frostedglass",
    "rippled", "stonebrick", "stonelamp", "striped", "texturedglass", "tintedglass", "woodplank", "wool",
)
COLOURS = ("blue", "brown", "cyan", "gray", "green", "purple", "red", "yellow")
PREFIX = NAMESPACE + ":"
AIR = ("minecraft:air", "minecraft:cave_air", "minecraft:void_air")


def item_name(item):
    return (item or {}).get("newItemName") or (item or {}).get("itemName", "")


def parse_block(name):
    if not name or not name.startswith(PREFIX):
        return None
    local = name[len(PREFIX):]
    carpet = local.endswith("_carpet")
    if carpet:
        local = local[:-len("_carpet")]
    stem, separator, number = local.rpartition("_")
    if not separator or not number.isdigit():
        return None
    variant = int(number)
    for colour in COLOURS:
        if stem.endswith(colour):
            pattern = stem[:-len(colour)]
            if pattern in PATTERNS and variant < (10 if colour == "cyan" else 15):
                if carpet and pattern != "wool":
                    return None
                return pattern, colour, variant, carpet
    return None


def block_name(pattern, colour, variant, carpet=False):
    if pattern not in PATTERNS or colour not in COLOURS:
        return None
    if variant < 0 or variant >= (10 if colour == "cyan" else 15) or (carpet is True and pattern != "wool"):
        return None
    if carpet is not True and carpet is not False:
        return None
    suffix = "_carpet" if carpet else ""
    return PREFIX + pattern + colour + "_" + str(variant) + suffix


def is_tool(name):
    if not name or not name.startswith(PREFIX):
        return False
    local = name[len(PREFIX):]
    return (local == "paintbrush" or local in tuple("press" + value for value in PATTERNS + COLOURS)
            or local in tuple("pressvariant" + str(value) for value in range(15)))


def convert(name, tool):
    source = parse_block(name)
    if source is None or not is_tool(tool):
        return None
    pattern, colour, variant, carpet = source
    local = tool[len(PREFIX):]
    if local == "paintbrush":
        start = COLOURS.index(colour)
        for offset in range(1, len(COLOURS) + 1):
            target = block_name(pattern, COLOURS[(start + offset) % len(COLOURS)], variant, carpet)
            if target:
                return target
    if local.startswith("pressvariant"):
        variant = int(local[len("pressvariant"):])
    elif local[5:] in COLOURS:
        colour = local[5:]
    else:
        pattern = local[5:]
    return block_name(pattern, colour, variant, carpet)


def cycle_variant(name):
    source = parse_block(name)
    if not source:
        return None
    pattern, colour, variant, carpet = source
    return block_name(pattern, colour, (variant + 1) % (10 if colour == "cyan" else 15), carpet)


def replace_item(item, target):
    result = dict(item)
    result.update(itemName=target, newItemName=target, auxValue=0, newAuxValue=0)
    return result


class ActionGuard(object):
    def __init__(self, window=8):
        self.window = window
        self.actions = {}

    def duplicate(self, key, tick):
        previous = self.actions.get(key, -1000000)
        self.actions[key] = tick
        return tick - previous < self.window

    def prune(self, tick):
        self.actions = dict((key, seen) for key, seen in self.actions.items() if tick - seen < 40)
