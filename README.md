# Game Hub

A Windows game launcher. Python + pywebview shell with an HTML/JS UI
(Home, Library, Settings), local game scanning, and Discord Rich Presence.

## Layout

| File | Purpose |
|---|---|
| `gamehub_exe.py` | Entry point for the packaged `.exe` |
| `gamehub_desktop.py` | Entry point for running from source |
| `gamehub_patch.py` | Shared patch pipeline applied to the bundled UI |
| `gamehub_desktop.cpython-313.pyc` / `-315.pyc` | Precompiled UI bundles (tests use 313, the build uses 315) |
| `test_gamehub_patches.py` | Tests for the patch pipeline |
| `generate_logo.py`, `generate_setup_art.py` | Regenerate the icon and installer art |
| `GameHub.spec`, `GameHubDebug.spec`, `build_exe.bat` | PyInstaller build |
| `GameHub_Setup.iss` | Inno Setup installer script |

## Build

Needs Python 3.15 (the bundled `.pyc` is 3.15 bytecode) and Inno Setup.

    build_exe.bat

Outputs `dist\GameHub.exe` and `installer\GameHub_Setup.exe`.
Both are git-ignored; attach them to a GitHub Release.

## Tests

    pip install pytest
    pytest test_gamehub_patches.py
