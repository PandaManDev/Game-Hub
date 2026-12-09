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

# Crossbar
cb_left, cb_right = h_left, h_right + h_bar_w
cb_top = h_bottom - max(4, int(10 * hs))
cb_h = max(1, h_bottom - cb_top)
for y in range(cb_h):
    br = 0.8 + 0.2 * (1 - abs(y - cb_h / 2) / max(1, cb_h / 2))
    c = (int(WHITE[0] * br), int(WHITE[1] * br), int(WHITE[2] * br), 255)
    draw.rectangle([cb_left, cb_top + y, cb_right - 1, cb_top + y], fill=c)

print("After H draw:")
print("  Pixel at (110, 120):", img.getpixel((110, 120)))

# Now do ALL the circle alpha_composite calls exactly as in the code
circle_y = int(h_bottom - max(4, int(10 * hs)) // 2)
h_circle_r = max(3, int(10 * hs))
circle_outer_r = max(2, h_circle_r + max(2, int(3 * hs)))

# Circle glow
for glow in range(5, 0, -1):
    gr = circle_outer_r + glow * 2
    if gr < size // 2:
        ci = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        cd = ImageDraw.Draw(ci)
        cd.ellipse((cx - gr, circle_y - gr, cx + gr, circle_y + gr),
                   outline=(GREEN[0], GREEN[1], GREEN[2], max(5, 30 - glow * 6)))
        img = Image.alpha_composite(img, ci)

print("After circle glow:")
print("  Pixel at (110, 120):", img.getpixel((110, 120)))

# Circle outer ring
ci = Image.new("RGBA", (size, size), (0, 0, 0, 0))
cd = ImageDraw.Draw(ci)
if circle_outer_r >= 1:
    cd.ellipse((cx - circle_outer_r, circle_y - circle_outer_r, cx + circle_outer_r, circle_y + circle_outer_r),
               outline=GREEN, width=max(2, int(3 * hs)))
img = Image.alpha_composite(img, ci)

print("After circle outer ring:")
print("  Pixel at (110, 120):", img.getpixel((110, 120)))

# Circle inner fill
icr = max(1, circle_outer_r - max(3, int(4 * hs)))
if icr >= 1:
    ci = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    cd = ImageDraw.Draw(ci)
    cd.ellipse((cx - icr, circle_y - icr, cx + icr, circle_y + icr), fill=(12, 22, 14, 255))
    img = Image.alpha_composite(img, ci)

print("After circle inner fill:")
print("  Pixel at (110, 120):", img.getpixel((110, 120)))

# Inner ring
irr = max(1, icr - max(2, int(2 * hs)))
if irr >= 1:
    ci = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    cd = ImageDraw.Draw(ci)
    cd.ellipse((cx - irr, circle_y - irr, cx + irr, circle_y + irr),
               outline=(195, 255, 60), width=max(1, int(1.5 * hs)))
    img = Image.alpha_composite(img, ci)

print("After inner ring:")
print("  Pixel at (110, 120):", img.getpixel((110, 120)))

# Center dot
dr = max(1, int(3 * hs))
ci = Image.new("RGBA", (size, size), (0, 0, 0, 0))
cd = ImageDraw.Draw(ci)
cd.ellipse((cx - dr, circle_y - dr, cx + dr, circle_y + dr), fill=(195, 255, 60))
img = Image.alpha_composite(img, ci)

print("After center dot:")
print("  Pixel at (110, 120):", img.getpixel((110, 120)))

img.save(f"{ROOT}/debug_step_by_step.png", "PNG")
print("saved debug_step_by_step.png")
