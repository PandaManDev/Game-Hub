from PIL import Image
img = Image.open("d:/Downloads/Game Hub/gamehub_logo_256.png")

# The hexagon vertices are at:
# p0: (199, 87), p1: (199, 169), p2: (128, 210), p3: (57, 169), p4: (57, 87), p5: (128, 46)
# The outline width is 5, so the outline extends 2 pixels on each side

# Check along the top edge (from p5 to p4)
print("Top edge (p5 to p4):")
for x in range(50, 200, 5):
    p = img.getpixel((x, 46))
    print(f"  ({x}, 46): {p}")

# Check along the left edge (from p4 to p3)
print("\nLeft edge (p4 to p3):")
for y in range(80, 180, 5):
    p = img.getpixel((57, y))
    print(f"  (57, {y}): {p}")

# Check along the right edge (from p0 to p1)
print("\nRight edge (p0 to p1):")
for y in range(80, 180, 5):
    p = img.getpixel((198, y))
    print(f"  (198, {y}): {p}")

# Check along the bottom edges
print("\nBottom-left edge (p3 to p2):")
for x in range(60, 130, 5):
    y = int(169 + (210 - 169) * (x - 57) / (128 - 57))
    p = img.getpixel((x, y))
    print(f"  ({x}, {y}): {p}")

print("\nBottom-right edge (p2 to p1):")
for x in range(125, 200, 5):
    y = int(210 - (210 - 169) * (x - 128) / (199 - 128))
    p = img.getpixel((x, y))
    print(f"  ({x}, {y}): {p}")
