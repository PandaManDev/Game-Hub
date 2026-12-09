from PIL import Image, ImageDraw

# Test: does draw object follow img reassignment?
img = Image.new("RGBA", (100, 100), (0, 0, 0, 0))
draw = ImageDraw.Draw(img)
draw.rectangle([10, 10, 50, 50], fill=(255, 0, 0, 255))  # Red rectangle

# Reassign img with alpha_composite
img = Image.alpha_composite(img, Image.new("RGBA", (100, 100), (0, 0, 255, 255)))

# Now draw on the old draw object
draw.rectangle([60, 60, 90, 90], fill=(0, 255, 0, 255))  # Green rectangle

# Check if the green rectangle is in the new img
print("Pixel at (30, 30) in new img:", img.getpixel((30, 30)))  # Should be blue (from alpha_composite)
print("Pixel at (75, 75) in new img:", img.getpixel((75, 75)))  # Should be green (from draw) or blue
