from PIL import Image, ImageDraw
import math

ROOT = "d:/Downloads/Game Hub"
GREEN = (155, 240, 11)
GREEN_LIGHT = (195, 255, 60)
WHITE = (232, 255, 217)

size = 256
cx, cy = size / 2, size / 2

img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
draw = ImageDraw.Draw(img)

# Draw hexagon
hex_margin = max(8, size * 0.18)
hex_r = max(5, size // 2 - hex_margin)
hex_points = [(cx + hex_r * math.cos(math.radians(60 * i - 30)), cy + hex_r * math.sin(math.radians(60 * i - 30))) for i in range(6)]
draw.polygon(hex_points, fill=(10, 20, 12, 255), outline=GREEN, width=max(2, size // 50))

# Draw H
hs = size / 256
h_bar_w = max(4, int(28 * hs))
h_cross_h = max(4, int(10 * hs))
h_left = max(0, int(cx - 32 * hs))
h_right = min(size - h_bar_w, int(cx + 32 * hs - h_bar_w))
h_top = max(0, int(cy - 30 * hs))
h_bottom = min(size, int(cy + 30 * hs))

# Draw H bars
bar_h = max(1, h_bottom - h_top)
for y in range(bar_h):
    br = 0.85 + 0.15 * math.sin(math.pi * y / max(1, bar_h - 1))
    c = (int(WHITE[0] * br), int(WHITE[1] * br), int(WHITE[2] * br), 255)
    draw.rectangle([h_left, h_top + y, h_left + h_bar_w - 1, h_top + y], fill=c)
    draw.rectangle([h_right, h_top + y, h_right + h_bar_w - 1, h_top + y], fill=c)

# Crossbar
cb_left, cb_right = h_left, h_right + h_bar_w
cb_top = h_bottom - h_cross_h
cb_h = max(1, h_bottom - cb_top)
for y in range(cb_h):
    br = 0.8 + 0.2 * (1 - abs(y - cb_h / 2) / max(1, cb_h / 2))
    c = (int(WHITE[0] * br), int(WHITE[1] * br), int(WHITE[2] * br), 255)
    draw.rectangle([cb_left, cb_top + y, cb_right - 1, cb_top + y], fill=c)

# Now draw circle inner fill (the problematic part)
circle_y = int(h_bottom - h_cross_h // 2)
h_circle_r = max(3, int(10 * hs))
circle_outer_r = max(2, h_circle_r + max(2, int(3 * hs)))
icr = max(1, circle_outer_r - max(3, int(4 * hs)))

ci = Image.new("RGBA", (size, size), (0, 0, 0, 0))
cd = ImageDraw.Draw(ci)
cd.ellipse((cx - icr, circle_y - icr, cx + icr, circle_y + icr), fill=(12, 22, 14, 255))
img = Image.alpha_composite(img, ci)

img.save(f"{ROOT}/debug_h_only.png", "PNG")
print(f"H: ({h_left},{h_top}) to ({h_right+h_bar_w},{h_bottom}), bar_w={h_bar_w}")
print(f"Circle: y={circle_y}, icr={icr}")
print(f"Circle covers: x={cx-icr} to {cx+icr}, y={circle_y-icr} to {circle_y+icr}")

# Check pixel at H left bar
print(f"Pixel at (100, 120) before circle: should be white-ish")
img2 = Image.new("RGBA", (size, size), (0, 0, 0, 0))
draw2 = ImageDraw.Draw(img2)
draw2.polygon(hex_points, fill=(10, 20, 12, 255), outline=GREEN, width=max(2, size // 50))
for y in range(bar_h):
    br = 0.85 + 0.15 * math.sin(math.pi * y / max(1, bar_h - 1))
    c = (int(WHITE[0] * br), int(WHITE[1] * br), int(WHITE[2] * br), 255)
    draw2.rectangle([h_left, h_top + y, h_left + h_bar_w - 1, h_top + y], fill=c)
    draw2.rectangle([h_right, h_top + y, h_right + h_bar_w - 1, h_top + y], fill=c)
print(f"Pixel at (100, 120) after H: {img2.getpixel((100, 120))}")
img2.save(f"{ROOT}/debug_h_before_circle.png", "PNG")
