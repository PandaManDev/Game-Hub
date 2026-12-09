"Generate the artwork bitmaps used by GameHub_Setup.iss."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont
ROOT = Path(__file__).resolve().parent
GREEN = (155, 240, 11)
PALE = (238, 255, 224)
INK = (10, 16, 13)


def draw_gamehub_mark(draw, box):
    # Draw the linked-play Game Hub monogram at any size.
    left, top, right, bottom = box
    unit = min(right - left, bottom - top) / 100
    x = lambda value: left + value * unit
    y = lambda value: top + value * unit
    # Oversampling keeps the mark smooth in the tiny installer and tray variants.
    scale = 4
    mark = Image.new("RGBA", (round((right - left) * scale), round((bottom - top) * scale)), (0, 0, 0, 0))
    mark_draw = ImageDraw.Draw(mark)
    mx = lambda value: (x(value) - left) * scale
    my = lambda value: (y(value) - top) * scale
    unit_i = max(1, round(unit))
    # Solid controller silhouette reads cleanly at app-icon and installer scale.
    body = [
        (18, 31), (25, 22), (36, 20), (46, 22), (54, 26), (64, 26),
        (72, 22), (83, 21), (91, 29), (96, 47), (99, 63), (95, 71),
        (89, 74), (83, 70), (75, 59), (67, 56), (33, 56), (25, 59),
        (17, 70), (11, 74), (5, 71), (2, 65), (7, 48),
    ]
    mark_draw.polygon([(mx(px), my(py)) for px, py in body], fill=GREEN)
    # Dark controls are knocked out of the bright silhouette for a crisp, memorable mark.
    thickness = max(2, round(6 * unit)) * scale
    cx, cy = mx(24.5), my(45)
    mark_draw.rounded_rectangle((cx - thickness / 2, my(34), cx + thickness / 2, my(56)), radius=max(1, unit_i * scale), fill=INK)
    mark_draw.rounded_rectangle((mx(10), cy - thickness / 2, mx(39), cy + thickness / 2), radius=max(1, unit_i * scale), fill=INK)
    mark_draw.polygon([(mx(53), my(33)), (mx(69), my(43)), (mx(53), my(53))], fill=INK)
    mark_draw.ellipse((mx(77), my(35), mx(83), my(41)), fill=INK)
    mark_draw.ellipse((mx(85), my(46), mx(91), my(52)), fill=INK)
    # Downsample the whole mark together to keep control edges clean at every size.
    mark = mark.resize((round(right - left), round(bottom - top)), Image.Resampling.LANCZOS)
    draw._image.paste(mark, (round(left), round(top)), mark)


def font(size, bold=False):
    candidates = [
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
    ]
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            pass
    return ImageFont.load_default()


def make_wizard_banner():
    width, height = 164, 314
    image = Image.new("RGB", (width, height))
    pixels = image.load()
    for y in range(height):
        for x in range(width):
            glow = max(0.0, 1.0 - (((x - 115) / 130) ** 2 + ((y - 82) / 155) ** 2) ** 0.5)
            base = (10, 15, 17)
            pixels[x, y] = tuple(int(base[i] + (17, 57, 24)[i] * glow * .75) for i in range(3))

    aura = Image.new("RGBA", image.size, (0, 0, 0, 0))
    aura_draw = ImageDraw.Draw(aura)
    aura_draw.ellipse((28, 12, 174, 158), fill=(155, 240, 11, 33))
    aura = aura.filter(ImageFilter.GaussianBlur(24))
    image = Image.alpha_composite(image.convert("RGBA"), aura)
    draw = ImageDraw.Draw(image)

    # Fine framing and low-contrast geometric dashboard texture.
    draw.line((16, 0, 16, height), fill=(255, 255, 255, 18), width=1)
    draw.line((width - 17, 0, width - 17, height), fill=(255, 255, 255, 18), width=1)
    for y in range(178, 300, 22):
        draw.rounded_rectangle((29, y, 135, y + 10), radius=5, fill=(255, 255, 255, 13))
        draw.rounded_rectangle((29, y, 29 + (40 + (y % 44)), y + 10), radius=5, fill=(155, 240, 11, 26))

    # Controller mark in a softly lit badge.
    draw.rounded_rectangle((38, 33, 126, 121), radius=25, fill=(255, 255, 255, 12), outline=(155, 240, 11, 110), width=1)
    draw_gamehub_mark(draw, (45, 50, 119, 104))

    draw.text((28, 137), "GAME", font=font(19, True), fill=(248, 250, 246, 255))
    draw.text((28, 158), "HUB", font=font(19, True), fill=GREEN + (255,))
    draw.text((29, 194), "YOUR GAMES.", font=font(9, True), fill=(190, 203, 193, 255))
    draw.text((29, 208), "ONE PLACE.", font=font(9, True), fill=(190, 203, 193, 255))
    draw.rounded_rectangle((29, 238, 135, 240), radius=1, fill=(155, 240, 11, 170))
    draw.text((29, 252), "A BETTER WAY", font=font(8, True), fill=(143, 158, 147, 255))
    draw.text((29, 265), "TO PLAY", font=font(8, True), fill=(143, 158, 147, 255))

    image.convert("RGB").save(ROOT / "GameHub_Wizard.bmp", format="BMP")


def make_small_mark():
    size = 55
    image = Image.new("RGB", (size, size), (13, 19, 16))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((2, 2, 52, 52), radius=14, fill=(24, 37, 27), outline=(155, 240, 11), width=2)
    draw_gamehub_mark(draw, (6, 12, 49, 43))
    image.save(ROOT / "GameHub_WizardSmall.bmp", format="BMP")


def make_app_icon():
    size = 512
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    shadow = Image.new("RGBA", image.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((40, 40, 472, 472), radius=112, fill=(0, 0, 0, 150))
    shadow = shadow.filter(ImageFilter.GaussianBlur(22))
    image = Image.alpha_composite(image, shadow)
    draw = ImageDraw.Draw(image)
    # Subtle diagonal emerald lighting, clipped to a rounded-square app tile.
    tile = Image.new("RGBA", image.size, (0, 0, 0, 0))
    pixels = tile.load()
    for py in range(size):
        for px in range(size):
            t = (px + py) / (2 * (size - 1))
            glow = max(0.0, 1.0 - (((px - 145) / 330) ** 2 + ((py - 105) / 280) ** 2) ** 0.5)
            pixels[px, py] = (int(17 - 9 * t + 7 * glow), int(37 - 22 * t + 24 * glow), int(27 - 16 * t + 6 * glow), 255)
    mask = Image.new("L", image.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((40, 32, 472, 464), radius=112, fill=255)
    image = Image.alpha_composite(image, Image.composite(tile, Image.new("RGBA", image.size, (0, 0, 0, 0)), mask))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((40, 32, 472, 464), radius=112, outline=(155, 240, 11, 235), width=6)
    draw.rounded_rectangle((52, 44, 460, 452), radius=101, outline=(238, 255, 224, 28), width=2)
    # Use a square design area so the controller fills the icon instead of shrinking into a wide box.
    draw_gamehub_mark(draw, (96, 96, 416, 416))
    image.save(ROOT / "gamehub.ico", format="ICO", sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    image.resize((256, 256), Image.Resampling.LANCZOS).save(ROOT / "gamehub_current.png")

if __name__ == "__main__":
    make_wizard_banner()
    make_small_mark()
    make_app_icon()
    print("Generated the Game Hub app icon and setup artwork.")
