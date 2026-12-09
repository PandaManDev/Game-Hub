#!/usr/bin/env python3
"""Generate an improved GameHub logo as a multi-size ICO file."""
from pathlib import Path
from PIL import Image, ImageDraw
import math
import struct
import io

ROOT = Path(__file__).resolve().parent
GREEN = (155, 240, 11)
GREEN_LIGHT = (195, 255, 60)
WHITE = (232, 255, 217)
BG_DARK = (8, 14, 10)
BG_MID = (14, 24, 16)


def make_logo(size: int) -> Image.Image:
    """Create a polished GameHub logo at the given pixel size."""
    cx, cy = size / 2, size / 2
    margin = max(4, size * 0.06)

    # --- Background: rounded square with gradient ---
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

    # Outer glow border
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

    inner_margin = margin + border_width + 2
    if inner_margin < size // 2:
        bg_draw.rounded_rectangle(
            (int(inner_margin), int(inner_margin), int(size - 1 - inner_margin), int(size - 1 - inner_margin)),
            radius=max(1, int(margin - inner_margin)),
            outline=(GREEN[0], GREEN[1], GREEN[2], 60), width=1)

    img = Image.alpha_composite(bg, Image.new("RGBA", (size, size), (0, 0, 0, 0)))
    draw = ImageDraw.Draw(img)

    # --- Hexagon ---
    hex_margin = max(8, size * 0.18)
    hex_r = max(5, size // 2 - hex_margin)

    hex_points = []
    for i in range(6):
        angle = math.radians(60 * i - 30)
        hex_points.append((cx + hex_r * math.cos(angle), cy + hex_r * math.sin(angle)))

    # Soft glow behind hexagon
    glow_img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow_img)
    for g in range(6, 0, -1):
        glow_pts = [(cx + (px - cx) * (1 + g * 0.025), cy + (py - cy) * (1 + g * 0.025)) for px, py in hex_points]
        glow_draw.polygon(glow_pts, outline=(GREEN[0], GREEN[1], GREEN[2], max(3, 25 - g * 4)), width=1)
    img = Image.alpha_composite(img, glow_img)

    draw.polygon(hex_points, fill=(10, 20, 12, 255), outline=GREEN, width=max(2, size // 50))

    inner_hex_r = max(3, hex_r - int(size * 0.06))
    inner_hex_points = [(cx + inner_hex_r * math.cos(math.radians(60 * i - 30)),
                         cy + inner_hex_r * math.sin(math.radians(60 * i - 30))) for i in range(6)]
    draw.polygon(inner_hex_points, outline=(GREEN[0], GREEN[1], GREEN[2], 100), width=max(1, size // 100))

    # --- Stylized "H" with gamepad circle ---
    hs = size / 256
    h_bar_w = max(4, int(28 * hs))
    h_cross_h = max(4, int(10 * hs))
    h_circle_r = max(3, int(10 * hs))

    h_left = max(0, int(cx - 32 * hs))
    h_right = min(size - h_bar_w, int(cx + 32 * hs - h_bar_w))
    h_top = max(0, int(cy - 30 * hs))
    h_bottom = min(size, int(cy + 30 * hs))

    # H shadow
    so = max(1, int(3 * hs))
    draw.rectangle([h_left + so, h_top + so, h_left + h_bar_w - 1 + so, h_bottom], fill=(0, 0, 0, 120))
    draw.rectangle([h_right + so, h_top + so, h_right + h_bar_w - 1 + so, h_bottom], fill=(0, 0, 0, 120))
    draw.rectangle([h_left + so, h_bottom - h_cross_h + so, h_right + h_bar_w - 1 + so, h_bottom + so], fill=(0, 0, 0, 120))

    # H bars with gradient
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

    # --- Center circle ---
    circle_y = int(h_bottom - h_cross_h // 2)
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

    # Circle outer ring
    ci = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    cd = ImageDraw.Draw(ci)
    if circle_outer_r >= 1:
        cd.ellipse((cx - circle_outer_r, circle_y - circle_outer_r, cx + circle_outer_r, circle_y + circle_outer_r),
                   outline=GREEN, width=max(2, int(3 * hs)))
    img = Image.alpha_composite(img, ci)

    # Circle inner fill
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

    return img


def make_ico(images, output_path):
    """Save images as a multi-size ICO file."""
    images_sorted = sorted(images, key=lambda x: x[1], reverse=True)
    offset = 6
    entries = []

    for img, s in images_sorted:
        rgb_img = img.convert("RGB")
        buf = io.BytesIO()
        rgb_img.save(buf, format="BMP")
        bmp_data = buf.getvalue()
        buf.close()

        data_offset = offset
        data_size = len(bmp_data)
        w = 0 if s >= 256 else s
        h = 0 if s >= 256 else s
        entry = struct.pack('<BBBBHHII', w, h, 0, 0, 1, 32, data_size, data_offset)
        entries.append(entry)
        offset = data_offset + data_size
        img._bmp_data = bmp_data

    with open(output_path, 'wb') as f:
        f.write(struct.pack('<HHH', 0, 1, len(entries)))
        for entry in entries:
            f.write(entry)
        for img, s in images_sorted:
            f.write(img._bmp_data)


def main():
    sizes = [256, 128, 64, 48, 32, 16]
    images = []
    for s in sizes:
        img = make_logo(s)
        images.append((img, s))
        img.save(ROOT / f"gamehub_logo_{s}.png", "PNG")
        print(f"Generated gamehub_logo_{s}.png")

    make_ico(images, ROOT / "gamehub.ico")
    print("Generated gamehub.ico (multi-size)")


if __name__ == "__main__":
    main()
