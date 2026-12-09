from PIL import Image, ImageDraw
import math

ROOT = "d:/Downloads/Game Hub"
GREEN = (155, 240, 11)
GREEN_LIGHT = (195, 255, 60)
WHITE = (232, 255, 217)
BG_DARK = (8, 14, 10)
BG_MID = (14, 24, 16)

size = 256
cx, cy = size / 2, size / 2
margin = max(4, size * 0.06)

bg = Image.new("RGBA", (size, size), (0, 0, 0, 0))
bg_draw = ImageDraw.Draw(bg)

for y in range(size):
    for x in range(size):
        dx = (x - cx) / cx
        dy = (y - cy) / cy
        dist = math.sqrt(dx * dx + dy * dy)
        rx = abs(x - cx) - (size // 2 - margin)
        ry = abs(y - cy) - (size // 2 - margin)
        if max(rx, ry, 0) <= margin:
            brightness = 0.6 + 0.4 * (1 - dist)
            r = int(BG_DARK[0] + (BG_MID[0] - BG_DARK[0]) * brightness)
            g = int(BG_DARK[1] + (BG_MID[1] - BG_DARK[1]) * brightness)
            b = int(BG_DARK[2] + (BG_MID[2] - BG_DARK[2]) * brightness)
            bg_draw.point((x, y), fill=(r, g, b, 255))

border_width = max(2, size // 40)
for bw in range(border_width, 0, -1):
    alpha = int(80 * (1 - bw / border_width))
    bg_draw.rounded_rectangle(
        (bw, bw, size - 1 - bw, size - 1 - bw),
        radius=max(1, int(margin - bw)),
        outline=(GREEN[0], GREEN[1], GREEN[2], alpha), width=1)

bg_draw.rounded_rectangle(
    (0, 0, size - 1, size - 1), radius=int(margin),
    outline=GREEN, width=border_width)

img = Image.alpha_composite(bg, Image.new("RGBA", (size, size), (0, 0, 0, 0)))
draw = ImageDraw.Draw(img)

# Hexagon
hex_margin = max(8, size * 0.18)
hex_r = max(5, size // 2 - hex_margin)
hex_points = [(cx + hex_r * math.cos(math.radians(60 * i - 30)), cy + hex_r * math.sin(math.radians(60 * i - 30))) for i in range(6)]

# Glow
glow_img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
glow_draw = ImageDraw.Draw(glow_img)
for g in range(6, 0, -1):
    glow_pts = [(cx + (px - cx) * (1 + g * 0.025), cy + (py - cy) * (1 + g * 0.025)) for px, py in hex_points]
    glow_draw.polygon(glow_pts, outline=(GREEN[0], GREEN[1], GREEN[2], max(3, 25 - g * 4)), width=1)
img = Image.alpha_composite(img, glow_img)

# Hexagon fill - THIS IS THE PROBLEM!
draw.polygon(hex_points, fill=(10, 20, 12, 255), outline=GREEN, width=max(2, size // 50))

# Inner hex
inner_hex_r = max(3, hex_r - int(size * 0.06))
inner_hex_points = [(cx + inner_hex_r * math.cos(math.radians(60 * i - 30)),
                     cy + inner_hex_r * math.sin(math.radians(60 * i - 30))) for i in range(6)]
draw.polygon(inner_hex_points, outline=(GREEN[0], GREEN[1], GREEN[2], 100), width=max(1, size // 100))

# H
hs = size / 256
h_bar_w = max(4, int(28 * hs))
h_cross_h = max(4, int(10 * hs))
h_circle_r = max(3, int(10 * hs))

h_left = max(0, int(cx - 32 * hs))
h_right = min(size - h_bar_w, int(cx + 32 * hs - h_bar_w))
h_top = max(0, int(cy - 30 * hs))
h_bottom = min(size, int(cy + 30 * hs))

print(f"H coords: left={h_left}, right={h_right}, top={h_top}, bottom={h_bottom}, bar_w={h_bar_w}")
print(f"H center: x={h_left + h_bar_w/2}, y={h_top + (h_bottom-h_top)/2}")
print(f"Hex points: {[(int(p[0]), int(p[1])) for p in hex_points]}")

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

# Circle
circle_y = int(h_bottom - h_cross_h // 2)
circle_outer_r = max(2, h_circle_r + max(2, int(3 * hs)))
print(f"Circle: y={circle_y}, r={circle_outer_r}")

# Circle glow
for glow in range(5, 0, -1):
    gr = circle_outer_r + glow * 2
    if gr < size // 2:
        ci = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        cd = ImageDraw.Draw(ci)
        cd.ellipse((cx - gr, circle_y - gr, cx + gr, circle_y + gr),
                   outline=(GREEN[0], GREEN[1], GREEN[2], max(5, 30 - glow * 6)))
        img = Image.alpha_composite(img, ci)

# Circle outer ring
ci = Image.new("RGBA", (size, size), (0, 0, 0, 0))
cd = ImageDraw.Draw(ci)
if circle_outer_r >= 1:
    cd.ellipse((cx - circle_outer_r, circle_y - circle_outer_r, cx + circle_outer_r, circle_y + circle_outer_r),
               outline=GREEN, width=max(2, int(3 * hs)))
img = Image.alpha_composite(img, ci)

# Circle inner fill - THIS OVERWRITES THE H!
icr = max(1, circle_outer_r - max(3, int(4 * hs)))
if icr >= 1:
    ci = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    cd = ImageDraw.Draw(ci)
    cd.ellipse((cx - icr, circle_y - icr, cx + icr, circle_y + icr), fill=(12, 22, 14, 255))
    img = Image.alpha_composite(img, ci)

# Inner ring
irr = max(1, icr - max(2, int(2 * hs)))
if irr >= 1:
    ci = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    cd = ImageDraw.Draw(ci)
    cd.ellipse((cx - irr, circle_y - irr, cx + irr, circle_y + irr),
               outline=GREEN_LIGHT, width=max(1, int(1.5 * hs)))
    img = Image.alpha_composite(img, ci)

# Center dot
dr = max(1, int(3 * hs))
ci = Image.new("RGBA", (size, size), (0, 0, 0, 0))
cd = ImageDraw.Draw(ci)
cd.ellipse((cx - dr, circle_y - dr, cx + dr, circle_y + dr), fill=GREEN_LIGHT)
img = Image.alpha_composite(img, ci)

img.save(f"{ROOT}/debug_full.png", "PNG")
print("saved debug_full.png")
