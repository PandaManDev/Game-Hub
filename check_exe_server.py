import urllib.request
import re

# Run the EXE version to serve
import subprocess
import sys
import os

# We need to check what the EXE serves
# Let's check the gamehub_exe.py code to see what patches it applies
import gamehub_patch

def patch_js_once(old, new, label, expected=1):
    count = gamehub_patch.gamehub.APP_JS.count(old)
    if count != expected:
        raise RuntimeError(f'GameHub {label} patch expected {expected} matches, found {count}')
    gamehub_patch.gamehub.APP_JS = gamehub_patch.gamehub.APP_JS.replace(old, new, 1)

# Run all the patches from gamehub_exe.py
gamehub_patch.gamehub = gamehub_patch.load_gamehub_module(
    gamehub_patch.resolve_pyc_path()
)
gamehub = gamehub_patch.gamehub

# Clean up existing variable initialization if present, then define GAMEHUB_WINDOWS_ACCOUNT.
profile_marker = "let GAMEHUB_WINDOWS_ACCOUNT = null;"
if profile_marker in gamehub.APP_JS:
    gamehub.APP_JS = gamehub.APP_JS.replace(
        profile_marker,
        "let GAMEHUB_WINDOWS_ACCOUNT = " + gamehub_patch.windows_profile_payload() + ";",
        1,
    )
else:
    gamehub.APP_JS = "let GAMEHUB_WINDOWS_ACCOUNT = " + gamehub_patch.windows_profile_payload() + ";\n" + gamehub.APP_JS

patch_js_once("\ninit();", "\nwindow.setTimeout(init, 0);", "defer app initialization")

gamehub_patch.repair_drawer_css(gamehub)
gamehub_patch.apply_common_patches(gamehub, patch_js_once)
gamehub_patch.apply_theme_row_removal(gamehub, patch_js_once)
gamehub_patch.apply_xbox_pc_layout(gamehub, patch_js_once)
gamehub_patch.apply_boot_screen(gamehub, patch_js_once, windows_profile=True)
gamehub_patch.apply_dashboard(gamehub, patch_js_once)
gamehub_patch.apply_guide(gamehub, patch_js_once)
gamehub_patch.apply_collections(gamehub, patch_js_once)
gamehub_patch.apply_profile_and_controller(gamehub, patch_js_once)
gamehub_patch.apply_window_controls(gamehub)
gamehub_patch.apply_hub_rename(gamehub)

# Check results
print('xbox-loading in INDEX_HTML:', 'xbox-loading' in gamehub.INDEX_HTML)
print('xbox-signin in INDEX_HTML:', 'xbox-signin' in gamehub.INDEX_HTML)
print('showXboxStartup in APP_JS:', 'showXboxStartup' in gamehub.APP_JS)

# Print the showXboxStartup function
match = re.search(r'function showXboxStartup\(\) \{.*?^\}', gamehub.APP_JS, re.MULTILINE | re.DOTALL)
if match:
    print(match.group(0)[:1000])