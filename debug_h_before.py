from PIL import Image, ImageDraw
import math

size = 256
cx, cy = size / 2, size / 2
GREEN = (155, 240, 11)
WHITE = (232, 255, 217)

img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
draw = ImageDraw.Draw(img)

hex_margin = max(8, size * 0.18)
hex_r = max(5, size // 2 - hex_margin)
hex_points = [(cx + hex_r * math.cos(math.radians(60 * i - 30)), cy + hex_r * math.sin(math.radians(60 * i - 30))) for i in range(6)]
draw.polygon(hex_points, fill=(10, 20, 12, 255), outline=GREEN, width=max(2, size // 50))

hs = size / 256
h_bar_w = max(4, int(28 * hs))
h_left = max(0, int(cx - 32 * hs))
h_right = min(size - h_bar_w, int(cx + 32 * hs - h_bar_w))
h_top = max(0, int(cy - 30 * hs))
h_bottom = min(size, int(cy + 30 * hs))

bar_h = max(1, h_bottom - h_top)
for y in range(bar_h):
    br = 0.85 + 0.15 * math.sin(math.pi * y / max(1, bar_h - 1))
    c = (int(WHITE[0] * br), int(WHITE[1] * br), int(WHITE[2] * br), 255)
    draw.rectangle([h_left, h_top + y, h_left + h_bar_w - 1, h_top + y], fill=c)
    draw.rectangle([h_right, h_top + y, h_right + h_bar_w - 1, h_top + y], fill=c)

print("After H draw:")
print("  Pixel at (110, 120):", img.getpixel((110, 120)))
print("  Pixel at (100, 120):", img.getpixel((100, 120)))
print("  Pixel at (140, 120):", img.getpixel((140, 120)))
print("  Pixel at (128, 120):", img.getpixel((128, 120)))

img.save("debug_h_before_circle2.png", "PNG")
print("saved debug_h_before_circle2.png")
