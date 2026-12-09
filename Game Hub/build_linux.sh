#!/bin/bash
# Build script for Linux (AppImage)

set -e

echo "=== Game Hub Linux Build ==="

# Install system dependencies
echo "Installing system dependencies..."
sudo apt-get update
sudo apt-get install -y libwebkit2gtk-4.1-dev libgtk-3-dev libayatana-appindicator3-dev

# Install Python dependencies
echo "Installing Python dependencies..."
pip install pyinstaller pywebview[gtk] pypresence requests

# Build with PyInstaller
echo "Building with PyInstaller..."
pyinstaller GameHub.spec --clean --noconfirm

# Create AppImage
echo "Creating AppImage..."
wget -q https://github.com/AppImage/AppImageKit/releases/download/continuous/appimagetool-x86_64.AppImage
chmod +x appimagetool-x86_64.AppImage

mkdir -p GameHub.AppDir/usr/bin
mkdir -p GameHub.AppDir/usr/share/applications
mkdir -p GameHub.AppDir/usr/share/icons/hicolor/256x256/apps

cp dist/GameHub GameHub.AppDir/usr/bin/
cp gamehub.ico GameHub.AppDir/usr/share/icons/hicolor/256x256/apps/gamehub.png

cat > GameHub.AppDir/gamehub.desktop << 'EOF'
[Desktop Entry]
Type=Application
Name=Game Hub
Exec=GameHub
Icon=gamehub
Categories=Game;
EOF

cp GameHub.AppDir/gamehub.desktop GameHub.AppDir/usr/share/applications/

cat > GameHub.AppDir/AppRun << 'EOF'
#!/bin/bash
HERE="$(dirname "$(readlink -f "${0}")")"
export LD_LIBRARY_PATH="${HERE}/usr/lib:${LD_LIBRARY_PATH}"
exec "${HERE}/usr/bin/GameHub" "$@"
EOF

chmod +x GameHub.AppDir/AppRun
./appimagetool-x86_64.AppImage GameHub.AppDir GameHub-x86_64.AppImage

echo "=== Build complete! ==="
echo "AppImage: GameHub-x86_64.AppImage"