#!/bin/bash
# Build script for macOS (DMG)

set -e

echo "=== Game Hub macOS Build ==="

# Install system dependencies
echo "Installing system dependencies..."
brew install pywebview

# Install Python dependencies
echo "Installing Python dependencies..."
pip install pyinstaller pywebview[cocoa] pypresence requests

# Build with PyInstaller
echo "Building with PyInstaller..."
pyinstaller GameHub.spec --clean --noconfirm

# Create DMG
echo "Creating DMG..."
mkdir -p dmg
cp -r dist/GameHub.app dmg/
hdiutil create -volname "Game Hub" -srcfolder dmg -ov -format UDZO GameHub-macos.dmg

echo "=== Build complete! ==="
echo "DMG: GameHub-macos.dmg"