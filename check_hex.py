from PIL import Image
img = Image.open("d:/Downloads/Game Hub/gamehub_logo_256.png")

# Check hexagon outline position (should be around x=57, y=87 for top-left corner)
print("Hexagon outline positions:")
print("  (57, 87):", img.getpixel((57, 87)))  # Top-left corner
print("  (198, 87):", img.getpixel((198, 87)))  # Top-right corner
print("  (128, 46):", img.getpixel((128, 46)))  # Top corner
print("  (128, 209):", img.getpixel((128, 209)))  # Bottom corner
print("  (57, 168):", img.getpixel((57, 168)))  # Bottom-left corner
print("  (198, 168):", img.getpixel((198, 168)))  # Bottom-right corner

# Check hexagon fill position
print("\nHexagon fill positions:")
print("  (128, 128):", img.getpixel((128, 128)))  # Center
print("  (100, 120):", img.getpixel((100, 120)))  # Left of center

# Check background position
print("\nBackground positions:")
print("  (10, 10):", img.getpixel((10, 10)))  # Top-left corner
print("  (246, 246):", img.getpixel((246, 246)))  # Bottom-right corner
