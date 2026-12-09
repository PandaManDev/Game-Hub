#!/usr/bin/env python3
"""GameHub desktop launcher.

Thin wrapper around the shared gamehub_patch core. Keeps only the
desktop-specific pieces: the local sign-in HTTP account endpoint, the
loadWindowsAccount() bootstrap call, a pure-CSS boot bar, and the
child-process re-spawn.
"""


RECOVERY_HTML = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Game Hub</title><style>:root{color-scheme:dark;font-family:"Segoe UI",Arial,sans-serif;--green:#9bf00b}*{box-sizing:border-box}body{margin:0;background:#090b09;color:#f4f7f1;min-height:100vh}.shell{min-height:100vh;display:grid;grid-template-columns:72px minmax(0,1fr)}.rail{padding:18px 10px;border-right:1px solid #252925;background:#111411;display:flex;justify-content:center}.brand{width:48px;height:48px;border:1px solid #3a4336;border-radius:12px;display:grid;place-items:center;font-weight:800;color:var(--green)}.main{padding:42px clamp(24px,5vw,72px)}.eyebrow{color:var(--green);font-size:11px;font-weight:800;letter-spacing:.16em;text-transform:uppercase}h1{margin:8px 0 10px;font-size:clamp(38px,7vw,76px);letter-spacing:-.055em}.lede{max-width:620px;margin:0 0 32px;color:#adb5a7;line-height:1.6}.grid{display:grid;grid-template-columns:repeat(3,minmax(180px,1fr));gap:16px}.card{min-height:220px;padding:20px;border:1px solid #2b3129;border-radius:14px;background:linear-gradient(145deg,#20251f,#171a17);box-shadow:0 18px 40px #0005;display:flex;flex-direction:column;justify-content:flex-end}.card:nth-child(2){background:radial-gradient(circle at 80% 20%,#9bf00b35,transparent 38%),linear-gradient(145deg,#20251f,#171a17)}.card:nth-child(3){background:radial-gradient(circle at 20% 20%,#4b78b455,transparent 40%),linear-gradient(145deg,#20251f,#171a17)}.card b{font-size:20px}.card small{margin-top:6px;color:#adb5a7}@media(max-width:760px){.shell{grid-template-columns:1fr}.rail{display:none}.main{padding:28px 18px}.grid{grid-template-columns:1fr}}</style></head>
<body><div class="shell"><aside class="rail"><div class="brand">GH</div></aside><main class="main"><div class="eyebrow">Local launcher</div><h1>Game Hub</h1><p class="lede">The original interface bundle is unavailable. This recovery view keeps the launcher open while the app assets are restored.</p><div class="grid"><article class="card"><b>Library</b><small>No local games are loaded</small></article><article class="card"><b>Play Queue</b><small>Add games from the desktop app</small></article><article class="card"><b>Apps</b><small>Launchers and tools</small></article></div></main></div></body></html>"""


def open_recovery_window(detail):
    try:
        import webview
        webview.create_window("Game Hub", html=RECOVERY_HTML, width=1160, height=720, resizable=True)
        del detail
        webview.start()
        return True
    except Exception:
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(
                0,
                "Game Hub opened in recovery mode because the bundled interface assets are missing.\n\n" + str(detail),
                "Game Hub",
                0x40,
            )
            return True
        except Exception:
            return False


def patch_js_once(old, new, label, expected=1):
    gamehub = gamehub_patch.gamehub
    count = gamehub.APP_JS.count(old)
    if count != expected:
        raise RuntimeError(f"GameHub {label} patch expected {expected} matches, found {count}")
    gamehub.APP_JS = gamehub.APP_JS.replace(old, new, 1)


def main() -> None:
    import gamehub_exe
    gamehub_exe.open_app_window()


if __name__ == "__main__":
    main()
