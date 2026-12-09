# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all

datas = []
binaries = []
hiddenimports = [
    'webview', 'winreg', 'ctypes', 'http.server', 'socketserver', 
    'urllib.parse', 'urllib.request', 'threading', 'subprocess', 'json',
    'pypresence', 'discord_rpc', 'requests', 'PIL', 'PIL.Image'
]
tmp_ret = collect_all('webview')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]

# Add platform-specific hidden imports
import sys
if sys.platform == 'darwin':
    hiddenimports += ['webview.platforms.cocoa', 'AppKit', 'Foundation', 'WebKit']
elif sys.platform.startswith('linux'):
    hiddenimports += ['webview.platforms.gtk', 'gi', 'gi.repository.Gtk', 'gi.repository.WebKit2', 'gi.repository.GLib']


a = Analysis(
    ['gamehub_exe.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

# Add data files for icons - add them to datas list
datas += [
    ('gamehub.ico', '.'),
    ('gamehub_logo_16.png', '.'),
    ('gamehub_logo_32.png', '.'),
    ('gamehub_logo_48.png', '.'),
    ('gamehub_logo_64.png', '.'),
    ('gamehub_logo_128.png', '.'),
    ('gamehub_logo_256.png', '.'),
]

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='GameHub',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='gamehub.ico',
)
