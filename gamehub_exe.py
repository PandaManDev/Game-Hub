#!/usr/bin/env python3
"""GameHub EXE launcher.

Thin wrapper around the shared gamehub_patch core. Only the parts that
genuinely differ from gamehub_desktop.py live here: how the bundled .pyc
is located, the Windows-profile payload embedding, one extra settings
patch, and the child-process re-spawn.
"""
import os
import json
import base64
import threading
import time
try:
    from pypresence import Presence
    HAS_PYPRESENCE = True
except ImportError:
    HAS_PYPRESENCE = False

APP_HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Game Hub</title>
<style>
:root{color-scheme:dark;--bg:#080a09;--panel:#121512;--panel2:#1a1e19;--line:rgba(255,255,255,.09);--text:#f2f5ef;--muted:#9ba397;--green:#9bf00b;--green2:#cfff55}
*{box-sizing:border-box}html,body{width:100%;height:100%;margin:0;overflow:hidden}body{font-family:"Segoe UI",Arial,sans-serif;background:radial-gradient(circle at 72% 12%,rgba(155,240,11,.08),transparent 24%),linear-gradient(135deg,#090c09,#050605);color:var(--text)}
button,input{font:inherit}.app{height:100vh;display:grid;grid-template-columns:76px minmax(0,1fr);grid-template-rows:68px minmax(0,1fr) 58px}.rail{grid-row:1/4;border-right:1px solid var(--line);background:rgba(13,16,13,.94);display:flex;flex-direction:column;align-items:center;padding:12px 8px}.brand{width:50px;height:50px;border:1px solid rgba(155,240,11,.25);border-radius:12px;display:grid;place-items:center;color:var(--green);font-size:11px;font-weight:900}.nav{width:100%;display:flex;flex-direction:column;gap:7px;margin-top:30px}.nav button{height:48px;border:0;border-radius:9px;background:transparent;color:#899186;display:grid;place-items:center;cursor:pointer}.nav button svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:1.7}.nav button:hover,.nav button.active{color:var(--green);background:rgba(155,240,11,.09)}.nav button.active{box-shadow:inset 3px 0 0 var(--green)}
.top{grid-column:2;display:flex;align-items:center;gap:18px;padding:0 24px;border-bottom:1px solid var(--line);background:rgba(10,12,10,.82);backdrop-filter:blur(18px)}.title{font-size:18px;font-weight:750}.search{width:min(420px,36vw);height:38px;margin-left:auto;display:flex;align-items:center;gap:9px;padding:0 11px;border:1px solid var(--line);border-radius:8px;background:rgba(255,255,255,.035)}.search svg{width:17px;height:17px;fill:none;stroke:#879081}.search input{min-width:0;flex:1;border:0;outline:0;background:transparent;color:var(--text)}.profile{display:flex;align-items:center;gap:9px}.avatar{width:34px;height:34px;border-radius:50%;display:grid;place-items:center;background:linear-gradient(135deg,var(--green),#4b7717);color:#10150d;font-weight:900}.profile b{font-size:12px}.profile small{display:block;color:var(--muted);font-size:9px;margin-top:2px}
.view{grid-column:2;overflow:auto;padding:28px 30px 36px}.page{display:none}.page.active{display:block}.hero{position:relative;min-height:260px;border:1px solid var(--line);border-radius:14px;overflow:hidden;background:linear-gradient(115deg,#20291d 0%,#11150f 55%,#0b0d0b 100%);box-shadow:0 22px 55px rgba(0,0,0,.28)}.hero:before{content:"";position:absolute;width:420px;height:420px;right:-120px;top:-220px;border-radius:50%;background:radial-gradient(circle,rgba(155,240,11,.34),rgba(155,240,11,.05) 45%,transparent 70%)}.hero-copy{position:absolute;left:34px;bottom:30px;z-index:1}.eyebrow{color:var(--green);font-size:10px;font-weight:800;letter-spacing:.16em;text-transform:uppercase}.hero h1{margin:8px 0 8px;font-size:44px;letter-spacing:-.04em}.hero p{margin:0 0 18px;color:var(--muted)}.primary{height:40px;border:0;border-radius:7px;padding:0 16px;background:var(--green);color:#11170d;font-weight:800;cursor:pointer}.primary:hover{background:var(--green2)}
.section-head{display:flex;align-items:end;justify-content:space-between;margin:26px 2px 12px}.section-head h2{margin:0;font-size:18px}.section-head button{border:0;background:transparent;color:var(--muted);cursor:pointer}.games{display:grid;grid-template-columns:repeat(5,minmax(130px,1fr));gap:14px}.game{position:relative;min-height:190px;border:1px solid var(--line);border-radius:10px;overflow:hidden;background:linear-gradient(145deg,#252b23,#151815);cursor:pointer;transition:.18s ease}.game:hover{transform:translateY(-4px);border-color:rgba(155,240,11,.35);box-shadow:0 16px 34px rgba(0,0,0,.35)}.game-art{height:135px;display:grid;place-items:center;font-size:28px;font-weight:900;color:rgba(255,255,255,.82);background:var(--art)}.game-art img{width:100%;height:100%;display:block;object-fit:cover}.game-art .game-initials{display:grid;position:absolute;inset:0;place-items:center;font-size:28px}.game-art.show-fallback .game-initials{display:grid}.game-art:not(.show-fallback) .game-initials{display:none}.game-art span.game-initials{font-size:28px}.game-info{height:55px;padding:10px 11px}.game-info b{display:block;font-size:12px}.game-info small{color:var(--muted);font-size:9px}.empty{display:none;border:1px dashed var(--line);border-radius:12px;padding:30px;text-align:center;color:var(--muted)}.empty.show{display:block}
.library-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:14px}.library-grid .game{min-height:220px}.library-grid .game-art{height:165px}.toolbar{display:flex;gap:8px;margin-bottom:14px}.toolbar button{height:38px;padding:0 13px;border:1px solid var(--line);border-radius:7px;background:var(--panel);color:var(--text);cursor:pointer}.toolbar button:hover{border-color:var(--green);color:var(--green)}
.status{grid-column:2;display:flex;align-items:center;gap:14px;padding:0 24px;border-top:1px solid var(--line);background:rgba(10,12,10,.96);color:var(--muted);font-size:11px}.status-profile{display:flex;align-items:center;gap:8px;color:var(--text)}.status-profile i{width:9px;height:9px;border-radius:50%;background:var(--green);box-shadow:0 0 10px rgba(155,240,11,.7)}.status-values{margin-left:auto;display:flex;gap:22px}.status-values b{color:var(--text)}
@media(max-width:900px){.games{grid-template-columns:repeat(3,1fr)}.profile-copy{display:none}}@media(max-width:620px){.app{grid-template-columns:58px minmax(0,1fr)}.rail{padding-inline:5px}.brand{width:42px;height:42px}.top{padding:0 12px}.search{width:180px}.view{padding:18px 12px}.games{grid-template-columns:repeat(2,1fr)}}
</style>
</head>
<body>
<div class="app">
<aside class="rail"><div class="brand">GH</div><nav class="nav">
<button class="active" data-page="home" title="Home" aria-label="Home"><svg viewBox="0 0 24 24"><path d="M3 11l9-8 9 8v9H15v-6H9v6H3z"/></svg></button>
<button data-page="library" title="Library" aria-label="Library"><svg viewBox="0 0 24 24"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/></svg></button>
<button data-page="settings" title="Settings" aria-label="Settings"><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M19 5l-2 2M7 17l-2 2"/></svg></button>
</nav></aside>
<header class="top"><div class="title" id="title">Home</div><label class="search"><svg viewBox="0 0 24 24"><circle cx="10" cy="10" r="6"/><path d="M14.5 14.5L20 20"/></svg><input id="search" placeholder="Search games"></label><div class="profile"><div class="avatar">R</div><div class="profile-copy"><b>Roslyn</b><small>LOCAL PROFILE</small></div></div></header>
<main class="view">
<section class="page active" id="home"><div class="hero"><div class="hero-copy"><div class="eyebrow">Featured in your library</div><h1 id="featured-name">Welcome to Game Hub</h1><p id="featured-copy">Your games and launchers, all in one place.</p><button class="primary" id="featured-button">Explore Library</button></div></div><div class="section-head"><h2>Recent games</h2><button data-go="library">View all</button></div><div class="games" id="recent-games"></div><div class="empty" id="empty-home">No games found yet. Add an executable or scan your local library.</div></section>
<section class="page" id="library"><div class="section-head" style="margin-top:0"><h2>Your Library</h2></div><div class="toolbar"><button id="scan-button">Scan library</button><button id="add-button">Add game</button></div><div class="library-grid" id="library-grid"></div><div class="empty" id="empty-library">No games found.</div></section>
<section class="page" id="settings"><div class="section-head" style="margin-top:0"><h2>Settings</h2></div><div class="toolbar"><button id="reset-button">Reset Game Hub</button></div></section>
</main>
<footer class="status"><div class="status-profile"><i></i><span>Roslyn</span></div><span id="status-text">Local library ready</span><div class="status-values"><span>GAMES <b id="game-count">0</b></span></div></footer>
</div>
<script>
const state={games:[],apps:[],query:''};
const art=["linear-gradient(145deg,#5f2c91,#191126)","linear-gradient(145deg,#12624a,#0a1713)","linear-gradient(145deg,#9b3f25,#22100b)","linear-gradient(145deg,#315783,#101923)","linear-gradient(145deg,#786b24,#1b190c)"];
function initials(n){return(n||"?").replace(/[^a-z0-9]/gi,"").slice(0,2).toUpperCase()}
function gameCard(g,i){const artContent=g.icon?`<img src="${g.icon}" alt="${esc(g.name)}" onerror="this.style.display='none';this.parentElement.classList.add('show-fallback')"><span class="game-initials">${initials(g.name)}</span>`:`<span class="game-initials">${initials(g.name)}</span>`;return `<article class="game" data-path="${esc(g.path)}" tabindex="0"><div class="game-art" style="--art:${art[i%art.length]}">${artContent}</div><div class="game-info"><b>${esc(g.name)}</b><small>${esc(g.kind||"Local game")}</small></div></article>`}
function esc(v){return String(v||"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]))}
function render(){
 const q=state.query.toLowerCase(); const games=state.games.filter(g=>g.name.toLowerCase().includes(q));
 document.querySelector("#game-count").textContent=state.games.length;
 document.querySelector("#recent-games").innerHTML=games.slice(0,5).map((g,i)=>gameCard(g,i)).join("");
 document.querySelector("#library-grid").innerHTML=games.map((g,i)=>gameCard(g,i)).join("");
 document.querySelector("#empty-home").classList.toggle("show",state.games.length===0);
 document.querySelector("#empty-library").classList.toggle("show",games.length===0);
 if(state.games.length){document.querySelector("#featured-name").textContent=state.games[0].name;document.querySelector("#featured-copy").textContent="Ready to launch from your local library."}
 bindCards();
}
function bindCards(){document.querySelectorAll(".game").forEach(card=>{card.onclick=()=>launch(card.dataset.path);card.onkeydown=e=>{if(e.key==="Enter")launch(card.dataset.path)}})}
async function launch(path){if(window.pywebview&&window.pywebview.api){await window.pywebview.api.launch(path||"")}}
async function scan(){
 document.querySelector("#status-text").textContent="Scanning local library...";
 if(window.pywebview&&window.pywebview.api){const result=await window.pywebview.api.scan_library();state.games=result.games||[];document.querySelector("#status-text").textContent=state.games.length?"Library updated":"No games found"}
 render();
}
document.querySelectorAll(".nav button").forEach(b=>b.onclick=()=>{document.querySelectorAll(".nav button").forEach(x=>x.classList.remove("active"));b.classList.add("active");document.querySelectorAll(".page").forEach(p=>p.classList.remove("active"));document.querySelector("#"+b.dataset.page).classList.add("active");document.querySelector("#title").textContent=b.dataset.page[0].toUpperCase()+b.dataset.page.slice(1)});
document.querySelectorAll("[data-go]").forEach(b=>b.onclick=()=>document.querySelector(`.nav button[data-page="${b.dataset.go}"]`).click());
document.querySelector("#search").addEventListener("input",e=>{state.query=e.target.value.toLowerCase();render()});
document.querySelector("#featured-button").onclick=()=>document.querySelector('.nav button[data-page="library"]').click();
document.querySelector("#scan-button").onclick=scan;
document.querySelector("#add-button").onclick=async()=>{if(window.pywebview&&window.pywebview.api){const result=await window.pywebview.api.add_game();if(result.game){state.games.unshift(result.game);render()}}};
document.querySelector("#reset-button").onclick=()=>{state.games=[];render();document.querySelector("#status-text").textContent="Library reset"};
window.addEventListener("pywebviewready",scan);
render();
</script>
</body></html>"""


class GameHubBridge:
    def _steam_cdn_icon(self, appid):
        if not appid:
            return ""
        import urllib.request
        url = "https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/" + appid + "/library_600x900.jpg"
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "GameHub/1.0"})
            with urllib.request.urlopen(request, timeout=2) as response:
                data = response.read()
            if data[:3] == b"\xff\xd8\xff" or data.startswith(b"\x89PNG"):
                return "data:image/jpeg;base64," + base64.b64encode(data).decode("ascii")
        except Exception:
            pass
        return ""

    def _icon_data(self, path):
        if not path or not os.path.isfile(path):
            return ""
        try:
            with open(path, "rb") as image:
                mime = "image/png" if path.lower().endswith(".png") else "image/jpeg"
                return "data:" + mime + ";base64," + base64.b64encode(image.read()).decode("ascii")
        except Exception:
            return ""

    def _steam_icon(self, steam_root, appid):
        if not appid:
            return ""
        cache_roots = [
            os.path.join(steam_root, "appcache", "librarycache", appid),
            os.path.join(steam_root, "appcache", "librarycache", appid, "library_600x900"),
        ]
        names = (
            "library_600x900.jpg",
            "library_600x900_2x.jpg",
            "library_600x900.png",
            "library_600x900_2x.png",
            "library_capsule.jpg",
            "library_capsule_2x.jpg",
            "header.jpg",
            "capsule_616x353.jpg",
            "icon.jpg",
        )
        for cache_root in cache_roots:
            for name in names:
                path = os.path.join(cache_root, name)
                if os.path.isfile(path):
                    try:
                        with open(path, "rb") as image:
                            mime = "image/png" if path.lower().endswith(".png") else "image/jpeg"
                            return "data:" + mime + ";base64," + base64.b64encode(image.read()).decode("ascii")
                    except Exception:
                        pass
        return ""

    def scan_library(self):
        games = []
        seen_games = set()

        steam_roots = []
        if sys.platform == 'win32':
            try:
                import winreg
                for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
                    for view in (winreg.KEY_READ | getattr(winreg, "KEY_WOW64_64KEY", 0),
                                 winreg.KEY_READ | getattr(winreg, "KEY_WOW64_32KEY", 0)):
                        try:
                            with winreg.OpenKey(hive, r"SOFTWARE\Valve\Steam", 0, view) as key:
                                steam_path = winreg.QueryValueEx(key, "InstallPath")[0]
                                if steam_path:
                                    steam_roots.append(steam_path)
                                break
                        except OSError:
                            pass
            except Exception:
                pass

            steam_roots += [
                os.path.expandvars(r"%PROGRAMFILES(X86)%\Steam"),
                os.path.expandvars(r"%PROGRAMFILES%\Steam"),
            ]
        elif sys.platform == 'darwin':
            # macOS Steam locations
            steam_roots += [
                os.path.expanduser("~/Library/Application Support/Steam"),
                "/Applications/Steam.app/Contents/MacOS",
            ]
        else:
            # Linux Steam locations
            steam_roots += [
                os.path.expanduser("~/.steam/steam"),
                os.path.expanduser("~/.local/share/Steam"),
                os.path.expanduser("~/Steam"),
                "/usr/share/steam",
                "/var/lib/flatpak/app/com.valvesoftware.Steam/current/active/files/steam",
            ]
        library_roots = []
        seen_steam_roots = set()
        for steam_root in steam_roots:
            if not steam_root or not os.path.isdir(steam_root):
                continue
            key = os.path.normcase(os.path.abspath(steam_root))
            if key in seen_steam_roots:
                continue
            seen_steam_roots.add(key)
            library_roots.append(steam_root)
            library_file = os.path.join(steam_root, "steamapps", "libraryfolders.vdf")
            if os.path.isfile(library_file):
                try:
                    text = open(library_file, "r", encoding="utf-8", errors="replace").read()
                    import re
                    for quoted in re.findall(r'"path"\s*"([^"]+)"', text, re.I):
                        library_roots.append(quoted.replace("\\\\", "\\"))
                except Exception:
                    pass

        for library_root in library_roots:
            steamapps = os.path.join(library_root, "steamapps")
            if not os.path.isdir(steamapps):
                continue
            for name in os.listdir(steamapps):
                if not name.lower().startswith("appmanifest_") or not name.lower().endswith(".acf"):
                    continue
                manifest = os.path.join(steamapps, name)
                try:
                    text = open(manifest, "r", encoding="utf-8", errors="replace").read()
                    import re
                    appid_match = re.search(r'"appid"\s*"([^"]+)"', text, re.I)
                    title_match = re.search(r'"name"\s*"([^"]+)"', text, re.I)
                    install_match = re.search(r'"installdir"\s*"([^"]+)"', text, re.I)
                    if not title_match:
                        continue
                    title = title_match.group(1)
                    appid = appid_match.group(1) if appid_match else ""
                    key = title.lower()
                    if key in seen_games:
                        continue
                    seen_games.add(key)
                    if appid:
                        launch_path = "steam://rungameid/" + appid
                    elif sys.platform == 'win32':
                        launch_path = os.path.join(library_root, "Steam.exe")
                    elif sys.platform == 'darwin':
                        launch_path = os.path.join(library_root, "steam_osx")
                    else:
                        launch_path = os.path.join(library_root, "steam")
                    icon = self._steam_icon(library_root, appid)
                    if not icon:
                        for steam_root in steam_roots:
                            icon = self._steam_icon(steam_root, appid)
                            if icon:
                                break
                    if not icon:
                        icon = self._steam_cdn_icon(appid)
                    games.append({"name": title, "path": launch_path, "kind": "Steam", "icon": icon})
                except Exception:
                    pass

        # Epic Games (Windows only - no official Linux/macOS support)
        if sys.platform == 'win32':
            epic_root = os.path.expandvars(r"%PROGRAMDATA%\Epic\EpicGamesLauncher\Data\Manifests")
            if os.path.isdir(epic_root):
                for name in os.listdir(epic_root):
                    if not name.lower().endswith(".item"):
                        continue
                    try:
                        data = json.loads(open(os.path.join(epic_root, name), "r", encoding="utf-8").read())
                        title = data.get("DisplayName") or data.get("AppName")
                        executable = data.get("LaunchExecutable")
                        install_location = data.get("InstallLocation")
                        if not title:
                            continue
                        launch_path = os.path.join(install_location, executable) if install_location and executable else ""
                        if launch_path and not os.path.isfile(launch_path):
                            launch_path = ""
                        if launch_path:
                            key = title.lower()
                            if key not in seen_games:
                                seen_games.add(key)
                                icon = ""
                                for field in ("AppIcon", "Icon", "SmallIcon", "SplashImage"):
                                    candidate = data.get(field)
                                    if isinstance(candidate, str):
                                        candidate_path = candidate if os.path.isabs(candidate) else os.path.join(install_location or "", candidate)
                                        icon = self._icon_data(candidate_path)
                                        if icon:
                                            break
                                games.append({"name": title, "path": launch_path, "kind": "Epic Games", "icon": icon})
                    except Exception:
                        pass

        if sys.platform == 'win32':
            library_file = os.path.join(os.path.expandvars(r"%APPDATA%"), "GameHub", "library.json")
        else:
            library_file = os.path.join(os.path.expanduser("~/.config"), "GameHub", "library.json")
        if os.path.isfile(library_file):
            try:
                saved = json.loads(open(library_file, "r", encoding="utf-8").read())
                for item in saved if isinstance(saved, list) else []:
                    title = str(item.get("name") or "").strip()
                    path = str(item.get("path") or "").strip()
                    if title and path:
                        key = title.lower()
                        if key not in seen_games:
                            seen_games.add(key)
                            games.append({"name": title, "path": path, "kind": "Added game"})
            except Exception:
                pass

        games.sort(key=lambda x: x["name"].lower())
        return {"games": games[:40], "apps": []}

    def add_game(self):
        try:
            import tkinter as tk
            from tkinter import filedialog
            root = tk.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            if sys.platform == 'win32':
                filetypes = [("Executables", "*.exe"), ("Shortcuts", "*.lnk"), ("All files", "*.*")]
            elif sys.platform == 'darwin':
                filetypes = [("Applications", "*.app"), ("All files", "*.*")]
            else:
                filetypes = [("Executables", "*"), ("All files", "*.*")]
            path = filedialog.askopenfilename(
                title="Add game",
                filetypes=filetypes,
            )
            root.destroy()
            if not path:
                return {"game": None}
            name = os.path.splitext(os.path.basename(path))[0]
            item = {"name": name, "path": path, "kind": "Added game"}
            if sys.platform == 'win32':
                library_dir = os.path.join(os.path.expandvars(r"%APPDATA%"), "GameHub")
            else:
                library_dir = os.path.join(os.path.expanduser("~/.config"), "GameHub")
            os.makedirs(library_dir, exist_ok=True)
            library_file = os.path.join(library_dir, "library.json")
            saved = []
            if os.path.isfile(library_file):
                try:
                    saved = json.loads(open(library_file, "r", encoding="utf-8").read())
                    if not isinstance(saved, list):
                        saved = []
                except Exception:
                    saved = []
            saved = [entry for entry in saved if str(entry.get("name", "")).lower() != name.lower()]
            saved.append(item)
            with open(library_file, "w", encoding="utf-8") as handle:
                json.dump(saved, handle, ensure_ascii=False)
            return {"game": item}
        except Exception as error:
            return {"game": None, "error": str(error)}

    def launch(self, path):
        if path:
            try:
                if sys.platform == 'win32':
                    os.startfile(path)
                elif sys.platform == 'darwin':
                    subprocess.run(['open', path], check=True)
                else:
                    subprocess.run(['xdg-open', path], check=True)
            except Exception as error:
                return {"ok": False, "error": str(error)}
        return {"ok": True}

    # Discord Rich Presence
    def _get_discord_rpc(self):
        """Get or create Discord RPC connection."""
        if not hasattr(self, '_discord_rpc'):
            self._discord_rpc = None
            self._discord_rpc_connected = False
            self._discord_rpc_thread = None
            self._discord_rpc_game = None
            self._discord_rpc_enabled = True
        return self._discord_rpc

    def discord_rpc_connect(self):
        """Connect to Discord RPC."""
        if not HAS_PYPRESENCE:
            return {"ok": False, "error": "pypresence not installed"}
        
        try:
            rpc = Presence("1333788203267362886")  # GameHub application ID
            rpc.connect()
            self._discord_rpc = rpc
            self._discord_rpc_connected = True
            
            # Start update thread
            self._discord_rpc_thread = threading.Thread(target=self._discord_rpc_loop, daemon=True)
            self._discord_rpc_thread.start()
            
            return {"ok": True}
        except Exception as error:
            return {"ok": False, "error": str(error)}

    def discord_rpc_disconnect(self):
        """Disconnect from Discord RPC."""
        self._discord_rpc_connected = False
        if self._discord_rpc:
            try:
                self._discord_rpc.close()
            except Exception:
                pass
            self._discord_rpc = None
        return {"ok": True}

    def _discord_rpc_loop(self):
        """Background thread to update Discord RPC."""
        while self._discord_rpc_connected and self._discord_rpc:
            try:
                if self._discord_rpc_game and self._discord_rpc_enabled:
                    self._discord_rpc.update(
                        state=f"Playing {self._discord_rpc_game.get('name', 'Unknown')}",
                        details=self._discord_rpc_game.get('name', 'Game Hub'),
                        large_image="gamehub",
                        large_text="Game Hub",
                        small_image="play",
                        small_text="Playing",
                        start=int(time.time()),
                    )
                elif self._discord_rpc_enabled:
                    self._discord_rpc.update(
                        state="Browsing library",
                        details="Game Hub",
                        large_image="gamehub",
                        large_text="Game Hub",
                    )
                else:
                    self._discord_rpc.clear()
            except Exception:
                self._discord_rpc_connected = False
                break
            time.sleep(15)  # Discord RPC rate limit

    def discord_rpc_set_game(self, game_name):
        """Set the currently playing game for Discord RPC."""
        if game_name:
            self._discord_rpc_game = {"name": game_name, "start": time.time()}
        else:
            self._discord_rpc_game = None
        return {"ok": True}

    def discord_rpc_set_enabled(self, enabled):
        """Enable or disable Discord RPC."""
        self._discord_rpc_enabled = enabled
        if not enabled and self._discord_rpc:
            try:
                self._discord_rpc.clear()
            except Exception:
                pass
        return {"ok": True, "enabled": self._discord_rpc_enabled}

    def discord_rpc_update(self, data):
        """Update Discord Rich Presence with game data."""
        if not self._discord_rpc_connected or not self._discord_rpc:
            return {"ok": False, "error": "Discord RPC not connected"}
        
        try:
            self._discord_rpc.update(
                details=data.get("details", "Playing a game"),
                state=data.get("state", "In-game"),
                large_image=data.get("largeImageKey", "gamehub_logo"),
                large_text=data.get("largeImageText", "Game Hub"),
                small_image=data.get("smallImageKey", "gamehub_logo"),
                small_text=data.get("smallImageText", "Game Hub"),
                start=data.get("startTimestamp", time.time())
            )
            self._discord_rpc_game = {
                "name": data.get("details"),
                "state": data.get("state"),
                "start": data.get("startTimestamp", time.time())
            }
            return {"ok": True}
        except Exception as error:
            return {"ok": False, "error": str(error)}

    def discord_rpc_clear(self):
        """Clear Discord Rich Presence."""
        if self._discord_rpc:
            try:
                self._discord_rpc.clear()
            except Exception:
                pass
        self._discord_rpc_game = None
        return {"ok": True}

    def discord_rpc_get_status(self):
        """Get Discord RPC status."""
        return {
            "connected": self._discord_rpc_connected,
            "enabled": getattr(self, '_discord_rpc_enabled', True),
            "current_game": self._discord_rpc_game.get('name') if self._discord_rpc_game else None,
            "available": HAS_PYPRESENCE,
        }


def open_app_window():
    import webview
    window = webview.create_window(
        "Game Hub",
        html=APP_HTML,
        width=1180,
        height=760,
        resizable=True,
        fullscreen=False,
        js_api=GameHubBridge(),
    )
    del window
    webview.start()


def patch_js_once(old, new, label, expected=1):
    gamehub = gamehub_patch.gamehub
    count = gamehub.APP_JS.count(old)
    if count != expected:
        raise RuntimeError(f"GameHub {label} patch expected {expected} matches, found {count}")
    gamehub.APP_JS = gamehub.APP_JS.replace(old, new, 1)


def main() -> None:
    open_app_window()


if __name__ == "__main__":
    main()
