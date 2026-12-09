from PIL import Image
img = Image.open("d:/Downloads/Game Hub/gamehub_logo_256.png")
print("Size:", img.size, "Mode:", img.mode)
for x in range(90, 170, 10):
    for y in range(90, 170, 10):
        p = img.getpixel((x, y))
        print(f"  ({x},{y}): {p}")
