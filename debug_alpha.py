from PIL import Image, ImageDraw
import math

ROOT = "d:/Downloads/Game Hub"
GREEN = (155, 240, 11)
WHITE = (232, 255, 217)

size = 256
cx, cy = size / 2, size / 2

# Create base image with hexagon
img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
draw = ImageDraw.Draw(img)

hex_margin = max(8, size * 0.18)
hex_r = max(5, size // 2 - hex_margin)
hex_points = [(cx + hex_r * math.cos(math.radians(60 * i - 30)), cy + hex_r * math.sin(math.radians(60 * i - 30))) for i in range(6)]
draw.polygon(hex_points, fill=(10, 20, 12, 255), outline=GREEN, width=max(2, size // 50))

# Draw H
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

print("Before alpha_composite:")
print("  Pixel at (110, 120):", img.getpixel((110, 120)))

# Now do what the code does - alpha_composite with a blank image
img2 = Image.alpha_composite(img, Image.new("RGBA", (size, size), (0, 0, 0, 0)))
print("After alpha_composite with blank:")
print("  Pixel at (110, 120):", img2.getpixel((110, 120)))

# Now draw circle inner fill
circle_y = int(h_bottom - 5)
icr = 9
ci = Image.new("RGBA", (size, size), (0, 0, 0, 0))
cd = ImageDraw.Draw(ci)
cd.ellipse((cx - icr, circle_y - icr, cx + icr, circle_y + icr), fill=(12, 22, 14, 255))
img3 = Image.alpha_composite(img2, ci)
print("After circle inner fill:")
print("  Pixel at (110, 120):", img3.getpixel((110, 120)))
print("  Pixel at (128, 153):", img3.getpixel((128, 153)))

img3.save(f"{ROOT}/debug_alpha_test.png", "PNG")
print("saved debug_alpha_test.png")
