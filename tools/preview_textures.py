"""Make an offline contact sheet of actual migrated textures, not a game screenshot."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from build_wallpapercraft import COLOURS, PATTERNS, RP, ROOT


def preview():
    font_path = Path("C:/Windows/Fonts/arial.ttf")
    font = ImageFont.truetype(str(font_path), 16) if font_path.exists() else ImageFont.load_default()
    title_font = ImageFont.truetype(str(font_path), 23) if font_path.exists() else font
    width, header, row, label, cell = 1080, 116, 86, 170, 110
    canvas = Image.new("RGB", (width, header + row * len(PATTERNS) + 32), "#f3f5f7")
    draw = ImageDraw.Draw(canvas)
    draw.text((24, 20), "WallpaperCraft | Migrated Original Textures", font=title_font, fill="#20252a")
    draw.text((24, 57), "20 patterns / 115 colour-shade combinations / 16 x 16 original PNGs", font=font, fill="#53616b")
    for column, colour in enumerate(COLOURS):
        draw.text((label + column * cell + 10, 88), colour.title(), font=font, fill="#35414b")
    for index, pattern in enumerate(PATTERNS):
        y = header + index * row
        draw.text((24, y + 26), pattern, font=font, fill="#27333c")
        draw.line((24, y + row - 5, width - 24, y + row - 5), fill="#dae0e5")
        for column, colour in enumerate(COLOURS):
            x = label + column * cell + 8
            tile = Image.new("RGBA", (64, 64))
            background = ImageDraw.Draw(tile)
            for cx in range(0, 64, 8):
                for cy in range(0, 64, 8):
                    background.rectangle((cx, cy, cx + 7, cy + 7), fill="#ffffff" if (cx + cy) // 8 % 2 else "#c8d0d7")
            path = RP / "textures/blocks/wallpapercraft" / pattern / (pattern + colour + "-3.png")
            with Image.open(path) as image:
                tile.alpha_composite(image.convert("RGBA").resize((64, 64), Image.Resampling.NEAREST))
            canvas.paste(tile.convert("RGB"), (x, y + 7))
    output = ROOT / "docs/texture_preview.png"
    canvas.save(output)
    print(output)


if __name__ == "__main__":
    preview()
