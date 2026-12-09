from PIL import Image, ImageDraw

# Test: does draw object follow img reassignment?
img = Image.new("RGBA", (100, 100), (0, 0, 0, 0))
draw = ImageDraw.Draw(img)
draw.rectangle([10, 10, 50, 50], fill=(255, 0, 0, 255))  # Red rectangle

print("Before reassignment:")
print("  Pixel at (30, 30):", img.getpixel((30, 30)))

# Reassign img
img2 = Image.new("RGBA", (100, 100), (0, 0, 255, 255))  # Blue image
img = Image.alpha_composite(img, img2)

print("After reassignment:")
print("  Pixel at (30, 30) in new img:", img.getpixel((30, 30)))

# Draw on old draw object
draw.rectangle([60, 60, 90, 90], fill=(0, 255, 0, 255))  # Green rectangle

print("After drawing on old draw object:")
print("  Pixel at (30, 30) in new img:", img.getpixel((30, 30)))
print("  Pixel at (75, 75) in new img:", img.getpixel((75, 75)))

# Check old img
print("  Pixel at (30, 30) in old img:", img.getpixel((30, 30)))
