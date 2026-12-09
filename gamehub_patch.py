#!/usr/bin/env python3
"""Shared GameHub launcher core.

Loads the bundled gamehub_desktop bytecode module and applies the common
UI patches (drawer repair, Play Queue, Xbox shell, dashboard, Guide,
Friends, Collections, boot screen, window controls). The per-launcher
entry points (gamehub_exe.py / gamehub_desktop.py) keep only the parts
that genuinely differ: how the .pyc is located, and launcher-specific
extra patches.
"""
import importlib.machinery
import importlib.util
import os
import sys
from pathlib import Path


def _pyc_name() -> str:
    """Return the expected .pyc filename for this Python version (e.g., gamehub_desktop.cpython-313.pyc)."""
    return f"gamehub_desktop.cpython-{sys.version_info.major}{sys.version_info.minor}.pyc"


def resolve_pyc_path(explicit_here: Path | None = None) -> Path:
    """Locate gamehub_desktop .pyc next to the running launcher.

    Handles three layouts:
    - a frozen PyInstaller run (sys._MEIPASS),
    - a launcher imported from a __pycache__ directory,
    - a launcher sitting next to the .pyc.
    """
    from_meipass = Path(getattr(sys, "_MEIPASS", None) or "")
    if from_meipass.is_dir():
        return from_meipass / _pyc_name()
    entry = Path(os.path.abspath(sys.argv[0]))
    if entry.parent.name.lower() == "__pycache__":
        return entry.parent.parent / _pyc_name()
    base = explicit_here or entry.parent
    return base / _pyc_name()


def load_gamehub_module(app_pyc: Path):
    """Load the bundled GameHub module from its compiled bytecode."""
    if not app_pyc.is_file():
        raise FileNotFoundError(f"GameHub bytecode is missing: {app_pyc}")
    loader = importlib.machinery.SourcelessFileLoader("_gamehub_original", str(app_pyc))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    gamehub = importlib.util.module_from_spec(spec)
    loader.exec_module(gamehub)
    return gamehub


def jsf(expr: str) -> str:
    """Interpolate a JavaScript expression into a template string: `${expr}`."""
    return "${" + expr + "}"


def repair_drawer_css(gamehub) -> None:
    """The closed drawer styled the full-screen container instead of its panel."""
    old_rule = "#drawer, #modal .dlg, .dlg {"
    new_rule = "#drawer .panel, #modal .dlg, .dlg {"
    if gamehub.STYLE_CSS.count(old_rule) != 1:
        raise RuntimeError("Could not locate the full-screen drawer background rule")
    gamehub.STYLE_CSS = gamehub.STYLE_CSS.replace(old_rule, new_rule, 1)




def apply_common_patches(gamehub, patch_js_once) -> None:
    """Apply every JS/CSS patch shared by both launchers.

    `patch_js_once` comes from the launcher module so the strict
    replace-once behaviour stays local to the code that raises on drift.
    """
    patch_js_once("'use strict';", """'use strict';
const PLAY_QUEUE_KEY = 'gamehub_play_queue';
let PLAY_QUEUE = [];
try {
  const savedCookie = document.cookie.split(';').map(x => x.trim()).find(x => x.startsWith(PLAY_QUEUE_KEY + '='));
  const savedQueue = savedCookie ? JSON.parse(decodeURIComponent(savedCookie.slice(PLAY_QUEUE_KEY.length + 1))) : [];
  if (Array.isArray(savedQueue)) PLAY_QUEUE = savedQueue.filter(x => typeof x === 'string').slice(0, 50);
} catch (e) {}
""", "queue storage")
    patch_js_once("const P = {", """const P = {
  queue: '<path d="M9 6h12M9 12h12M9 18h12"/><circle cx="4" cy="6" r="1"/><circle cx="4" cy="12" r="1"/><circle cx="4" cy="18" r="1"/>',
  shuffle: '<path d="M16 3h5v5M4 20L21 3M21 16v5h-5M4 4l5 5M14 14l7 7"/>',""", "feature icons")
    patch_js_once("const TITLES = { home: 'Home', library: 'Library', apps: 'Apps', system: 'System', settings: 'Settings' };", "const TITLES = { home: 'Home', library: 'Library', queue: 'Play Queue', apps: 'Apps', system: 'System', settings: 'Settings' };", "queue page title")
    patch_js_once("const NAV = [['home', 'home'], ['library', 'grid'], ['apps', 'apps'], ['system', 'pulse'], ['settings', 'sliders']];", "const NAV = [['home', 'home'], ['library', 'grid'], ['queue', 'queue'], ['apps', 'apps'], ['system', 'pulse'], ['settings', 'sliders']];", "queue navigation")
    fref = jsf("f.id")
    home_old = '<button class="btn big" data-act="open" data-id="' + fref + '">Details</button>'
    home_new = home_old + '<button class="btn big surprise-btn" data-act="surprise">' + jsf("I('shuffle', 17)") + ' Surprise me</button>'
    patch_js_once(home_old, home_new, "home surprise action")
    # Fix 6: anchored markers with the enclosing context so each call site
    # is matched exactly once instead of relying on a bare count.
    patch_js_once(
        "function tile(g, mode) {\n  const live = S.playing && S.playing.id === g.id;",
        "function tile(g, mode) {\n  const live = S.playing && S.playing.id === g.id;\n  const queued = PLAY_QUEUE.includes(g.id);",
        "tile queue state (tile)", expected=1)
    patch_js_once(
        "if (!g) { closeDrawer(); return; }\n  const live = S.playing && S.playing.id === g.id;",
        "if (!g) { closeDrawer(); return; }\n  const live = S.playing && S.playing.id === g.id;\n  const queued = PLAY_QUEUE.includes(g.id);",
        "tile queue state (renderDrawer)", expected=1)
    gref = jsf("g.id")
    qclass = jsf("queued ? 'on' : ''")
    qsource = jsf("queued ? 'Remove from' : 'Add to'")
    qicon = jsf("I(queued ? 'check' : 'plus', 16)")
    tile_old = '<button class="play" tabindex="-1" data-act="play" data-id="' + gref + '" title="Play">'
    tile_new = '<button class="queue-toggle ' + qclass + '" tabindex="-1" data-act="queueToggle" data-id="' + gref + '" title="' + qsource + ' Play Queue" aria-label="' + qsource + ' Play Queue">' + qicon + '</button>' + tile_old
    patch_js_once(tile_old, tile_new, "tile queue control")
    patch_js_once("const PAGES = { home: pageHome, library: pageLibrary, apps: pageApps, system: pageSystem, settings: pageSettings };", "const PAGES = { home: pageHome, library: pageLibrary, queue: pageQueue, apps: pageApps, system: pageSystem, settings: pageSettings };", "queue page routing")
    nav_ref = jsf("TITLES[k]")
    nav_extra = jsf("k === 'queue' && PLAY_QUEUE.length ? '<b class=\"nav-count\">' + PLAY_QUEUE.length + '</b>' : ''")
    patch_js_once('<span>' + nav_ref + '</span>', '<span>' + nav_ref + '</span>' + nav_extra, "queue count badge")
    patch_js_once("if (e.altKey && /^[1-5]$/.test(e.key)) { go(NAV[+e.key - 1][0]); return; }", "if (e.altKey && /^[1-6]$/.test(e.key)) { go(NAV[+e.key - 1][0]); return; }", "keyboard shortcut range")
    iref = jsf("esc(initials(g.name))")
    nref = jsf("esc(g.name)")
    patch_js_once('<span class="ini">' + iref + '</span>', '<span class="ini">' + iref + '</span><span class="fallback-name">' + nref + '</span>', "art fallback title")
    patch_js_once("if (!url) return;", "if (!url) { wrap.classList.add('fallback'); return; }", "missing icon fallback")
    patch_js_once("ic.onload = () => { wrap.appendChild(ic); wrap.classList.add('has-icon'); };", "ic.onload = () => { wrap.appendChild(ic); wrap.classList.add('has-icon'); };\n    ic.onerror = () => wrap.classList.add('fallback');", "broken icon fallback")
    event_marker = "/* ============================================================ events */"
    patch_js_once(event_marker, """ACT.queueToggle = el => togglePlayQueue(el.dataset.id);
ACT.queueClear = () => { PLAY_QUEUE = []; persistPlayQueue(); renderNav(); render(); toast('Play Queue cleared'); };
ACT.surprise = () => surprisePick();

/* ============================================================ events */""", "queue actions")
    gamehub.APP_JS += r"""

/* Persistent Play Queue and random discovery. */
function persistPlayQueue() {
  try {
    document.cookie = PLAY_QUEUE_KEY + '=' + encodeURIComponent(JSON.stringify(PLAY_QUEUE)) + '; Path=/; Max-Age=31536000; SameSite=Lax';
  } catch (e) { toast('Could not save Play Queue', true); }
}
function togglePlayQueue(id) {
  if (!byId(id)) return;
  const index = PLAY_QUEUE.indexOf(id);
  if (index >= 0) { PLAY_QUEUE.splice(index, 1); toast('Removed from Play Queue'); }
  else { PLAY_QUEUE.push(id); toast('Added to Play Queue'); }
  persistPlayQueue(); renderNav(); render();
}
function surprisePick() {
  const available = S.games.filter(g => !g.hidden && !g.missing);
  if (!available.length) { toast('Add a game to your library first', true); return; }
  const fresh = available.filter(g => !PLAY_QUEUE.includes(g.id));
  const pool = fresh.length ? fresh : available;
  openDrawer(pool[Math.floor(Math.random() * pool.length)].id);
}
function pageQueue() {
  const games = PLAY_QUEUE.map(id => byId(id)).filter(g => g && !g.hidden && !g.missing);
  if (games.length !== PLAY_QUEUE.length) { PLAY_QUEUE = games.map(g => g.id); persistPlayQueue(); }
  const count = games.length;
  const clear = count ? '<button class="btn sm" data-act="queueClear">Clear queue</button>' : '';
  const cards = games.map(g => tile(g, '')).join('');
  const content = count
    ? '<div class="grid queue-grid">' + cards + '</div>'
    : '<section class="card queue-empty"><div class="queue-empty-mark">' + I('queue', 30) + '</div><h2>Nothing queued yet</h2><p>Add a game with the plus button on its cover, or let Game Hub pick something for you.</p><button class="btn primary" data-act="surprise">' + I('shuffle', 17) + ' Surprise me</button></section>';
  return '<div class="page queue-page"><div class="queue-heading"><div><div class="eyebrow">YOUR NEXT SESSIONS</div><h1>Play Queue</h1><p>Keep the games you want to get back to in one spot. Your order is saved on this PC.</p></div><div class="queue-heading-actions"><span class="queue-count">' + count + ' ' + (count === 1 ? 'game' : 'games') + '</span>' + clear + '</div></div>' + content + '</div>';
}
"""
    # Xbox shell: labelled navigation, recent games sidebar, compact feature panel.
    rail_marker = '    <nav id="nav"></nav>'
    if gamehub.INDEX_HTML.count(rail_marker) != 1:
        raise RuntimeError("Could not locate the navigation rail")
    gamehub.INDEX_HTML = gamehub.INDEX_HTML.replace(
        rail_marker,
        rail_marker + '\n    <section id="rail-recents" aria-label="Recent games"></section>',
        1,
    )
    brand_mark = '<path d="M16 3.5l10.5 6v13L16 28.5 5.5 22.5v-13z"/><path d="M11.5 12.5v7M20.5 12.5v7M11.5 16h9" stroke-linecap="round"/>'
    xbox_mark = '<path d="M8 13.5l2.5-4h11l2.5 4 3 9a2 2 0 0 1-3.4 1.9l-3.2-3.4h-8.8l-3.2 3.4A2 2 0 0 1 5 22.5z" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/><path d="M11 14v6M8 17h6" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/><path d="M17 14l4 3-4 3z" fill="currentColor" stroke="none"/><circle cx="23" cy="15" r="1" fill="currentColor"/><circle cx="25.5" cy="18" r="1" fill="currentColor"/>'
    if gamehub.INDEX_HTML.count(brand_mark) != 1:
        raise RuntimeError("Could not locate the GameHub mark")
    gamehub.INDEX_HTML = gamehub.INDEX_HTML.replace(brand_mark, xbox_mark, 1)

    old_side = '<aside class="home-side">${quickApps()}${weekCard()}${topCard(gs)}${libCard(gs)}</aside>'
    new_side = '<aside class="home-side">${xboxQueueCard()}${quickApps()}</aside><div class="home-info">${weekCard()}${topCard(gs)}${libCard(gs)}</div>'
    patch_js_once(old_side, new_side, "Xbox home hierarchy")
    # Intentionally no theme-swatch removal here: the EXE launcher adds that
    # extra patch separately (apply_theme_row_removal).
    nav_marker = "  $('#nav2').innerHTML = navBtn('settings', 'sliders');"
    patch_js_once(nav_marker, nav_marker + '\n  renderXboxSidebar();', "recent games sidebar")
    gamehub.APP_JS += r"""

function xboxRecentCard(gs) {
  let list = gs.filter(g => g.last).sort((a, b) => b.last - a.last).slice(0, 3);
  const isRecent = list.length > 0;
  if (!list.length) list = [...gs].sort((a, b) => b.added - a.added).slice(0, 3);
  const rows = list.map(g =>
    '<button class="xbox-recent-item" data-act="open" data-id="' + esc(g.id) + '" data-ctx="game">' +
      '<span class="xbox-recent-thumb"><span class="art-slot" data-id="' + esc(g.id) + '" data-slot="cover"></span></span>' +
      '<span class="xbox-recent-copy"><b>' + esc(g.name) + '</b><small>' + (isRecent ? 'Last played ' + esc(ago(g.last)) : 'Recently added') + '</small></span>' +
    '</button>'
  ).join('');
  return '<section class="card xbox-recent"><h3>Most recent <button class="link" data-act="nav" data-v="library">Library</button></h3>' +
    (rows || '<p class="note">Your games will appear here after a scan.</p>') + '</section>';
}
function xboxQueueCard() {
  const games = PLAY_QUEUE.map(id => byId(id)).filter(g => g && !g.hidden && !g.missing);
  const count = games.length;
  const items = games.slice(0, 2).map(g =>
    '<button class="xbox-queue-item" data-act="open" data-id="' + esc(g.id) + '" data-ctx="game">' +
      '<span class="xbox-queue-thumb"><span class="art-slot" data-id="' + esc(g.id) + '" data-slot="cover"></span></span>' +
      '<span class="xbox-queue-copy"><b>' + esc(g.name) + '</b><small>In your Play Queue</small></span>' +
    '</button>'
  ).join('');
  const empty = '<div class="xbox-queue-empty"><span class="xbox-queue-empty-icon">' + I('queue', 18) + '</span><div class="xbox-queue-empty-copy"><b>Build your next session</b><p>Save games here to jump back in.</p></div><button class="btn sm xbox-queue-browse" data-act="nav" data-v="library">Browse</button></div>';
  return '<section class="card xbox-queue-card"><h3>Play Queue <button class="link" data-act="nav" data-v="queue">See all</button></h3>' +
    (items || empty) + '<div class="xbox-queue-foot">' + count + ' ' + (count === 1 ? 'game' : 'games') + ' saved for later</div></section>';
}
function renderXboxSidebar() {
  const root = $('#rail-recents');
  if (!root) return;
  let list = S.games.filter(g => !g.hidden && !g.missing && g.last).sort((a, b) => b.last - a.last).slice(0, 5);
  const isRecent = list.length > 0;
  if (!list.length) list = S.games.filter(g => !g.hidden && !g.missing).sort((a, b) => b.added - a.added).slice(0, 5);
  root.innerHTML = '<div class="rail-label">' + (isRecent ? 'Recently played' : 'Your games') + '</div>' +
    (list.length ? list.map(g =>
      '<button class="rail-recent" data-act="open" data-id="' + esc(g.id) + '" data-ctx="game" title="' + esc(g.name) + '">' +
        '<span class="rail-recent-thumb"><span class="art-slot" data-id="' + esc(g.id) + '" data-slot="cover"></span></span>' +
        '<span class="rail-recent-copy"><b>' + esc(g.name) + '</b><small>' + (isRecent ? esc(ago(g.last)) : 'Recently added') + '</small></span>' +
      '</button>'
    ).join('') : '<div class="rail-recent-empty">Scan to add games to your library.</div>');
  hydrate(root);
}
"""


# --------------------------------------------------------------------------
# Xbox shell styles. The original launchers stacked "Aurora" â†’ "Xbox shell"
# â†’ "Xbox PC layout" on top of each other; every Aurora rule that the Xbox
# blocks fully override has been removed here (fix 4), leaving one
# stylesheet rather than three conflicting ones.
# --------------------------------------------------------------------------

STYLE_XBOX_SHELL = r"""

/* Xbox-inspired shell: matched backgrounds, green focus, refreshed settings. */
:root {
  --bg:#101010; --text:#f5f5f5; --text2:#c8c8c8; --text3:#999;
  --line:rgba(255,255,255,.10); --line2:rgba(255,255,255,.20);
  --accent:#9bf00b; --accent-ink:#101800; --accent-rgb:155,240,11;
  --glass:linear-gradient(145deg,rgba(34,34,34,.94),rgba(24,24,24,.96));
  --rail:84px; --r:18px; --r-sm:12px;
}
[data-theme="noir"] { --accent:#9bf00b; --accent-ink:#101800; --accent-rgb:155,240,11; }
[data-theme="xbox"] { --accent:#4ccb3d; --accent-ink:#04140a; --accent-rgb:76,203,61; }
[data-theme="ember"] { --accent:#ff6a3d; --accent-ink:#1a0600; --accent-rgb:255,106,61; }
[data-theme="ocean"] { --accent:#3aa6ff; --accent-ink:#00101f; --accent-rgb:58,166,255; }
[data-theme="violet"] { --accent:#a98bff; --accent-ink:#10062a; --accent-rgb:169,139,255; }
[data-theme="rose"] { --accent:#ff4d8d; --accent-ink:#20000e; --accent-rgb:255,77,141; }
[data-theme="gold"] { --accent:#ffd23f; --accent-ink:#1c1400; --accent-rgb:255,210,63; }
html, body { background-color:#101010; color:var(--text); }
body {
  background:
    radial-gradient(ellipse at 14% -18%,rgba(16,124,16,.25),transparent 38%),
    radial-gradient(ellipse at 92% 76%,rgba(155,240,11,.055),transparent 34%),
    linear-gradient(135deg,#111 0%,#171717 48%,#101010 100%);
}
#bg { opacity:.38; }
#bg::before { background:radial-gradient(circle at 18% 22%,rgba(155,240,11,.08),transparent 25%),radial-gradient(circle at 86% 76%,rgba(16,124,16,.13),transparent 30%); }
#bg .grain { opacity:.035; }
#app { background:transparent; }
#rail { background:#111; border-right:1px solid rgba(255,255,255,.075); box-shadow:8px 0 28px rgba(0,0,0,.18); backdrop-filter:none; }
.brand { border-radius:12px; color:#101010; background:#9bf00b; border:0; box-shadow:0 5px 20px rgba(155,240,11,.14); }
.brand svg { width:30px; height:30px; filter:none; }
.rail-btn { color:#aaa; border-radius:9px; letter-spacing:.06em; }
.rail-btn.on, .rail-btn.active { color:#fff; background:#242424; border-color:rgba(255,255,255,.07); box-shadow:inset 3px 0 var(--accent); }
.rail-btn:hover, .rail-btn:focus-visible { color:#fff; background:#292929; }
#top { min-height:74px; border-bottom:1px solid rgba(255,255,255,.07); background:rgba(17,17,17,.94); backdrop-filter:blur(18px); }
#hubname { color:#f5f5f5; }
#ptitle { color:var(--accent); font-weight:700; }
.search { border-radius:9px; border-color:rgba(255,255,255,.12); background:#202020; box-shadow:none; }
.search:focus-within { border-color:var(--accent); background:#252525; box-shadow:0 0 0 3px rgba(var(--accent-rgb),.10); }
.search input { color:#fff; }
.search input::placeholder { color:#999; }
.search kbd { border-radius:5px; color:#aaa; background:#2b2b2b; border-color:#414141; }
.pill-btn { color:#111; border:0; border-radius:8px; background:var(--accent); box-shadow:none; }
.pill-btn:hover { color:#111; background:var(--accent); filter:brightness(1.08); box-shadow:0 0 0 3px rgba(var(--accent-rgb),.15); }
#clock { color:#ddd; background:#202020; border:1px solid rgba(255,255,255,.08); border-radius:8px; box-shadow:none; }
#view { padding-top:22px; }
.hero { border-radius:18px; border-color:rgba(255,255,255,.13); background:#171717; box-shadow:0 18px 48px rgba(0,0,0,.3); }
.hero-shade { background:linear-gradient(90deg,rgba(10,10,10,.92),rgba(10,10,10,.64) 38%,rgba(10,10,10,.10) 82%),linear-gradient(0deg,rgba(10,10,10,.76),transparent 66%); }
.hero-title { color:#fff; text-shadow:0 5px 24px rgba(0,0,0,.45); }
.hero .eyebrow, .eyebrow { color:var(--accent); }
.hero .eyebrow { border-color:rgba(var(--accent-rgb),.28); background:rgba(0,0,0,.55); }
.btn { border-radius:8px; border-color:rgba(255,255,255,.19); background:#252525; }
.btn:hover { background:#303030; border-color:rgba(255,255,255,.38); }
.btn.primary, .btn.big.primary { color:var(--accent-ink); background:var(--accent); border-color:transparent; box-shadow:none; }
.btn.primary:hover, .btn.big.primary:hover { color:var(--accent-ink); background:var(--accent); filter:brightness(1.08); box-shadow:0 0 0 3px rgba(var(--accent-rgb),.18); }
.surprise-btn { color:#f2f2f2; background:#242424; border-color:#454545; }
.surprise-btn:hover { color:#fff; background:#303030; border-color:var(--accent); }
.card, .stat, .sec, .empty, .widget { border-color:rgba(255,255,255,.09); background:#1b1b1b; box-shadow:0 10px 28px rgba(0,0,0,.18); backdrop-filter:none; }
.card, .sec { border-radius:14px; }
.home-side .card:hover { border-color:rgba(255,255,255,.18); background:#202020; }
.row-head { border-bottom-color:rgba(255,255,255,.12); }
.row-head .h { color:#f5f5f5; }
.tile-art { border-radius:10px; border-color:rgba(255,255,255,.12); background:#202020; box-shadow:0 10px 25px rgba(0,0,0,.22); }
.tile:hover .tile-art, .tile:focus-visible .tile-art { border-color:var(--accent); box-shadow:0 0 0 1px var(--accent),0 14px 32px rgba(0,0,0,.34); }
.tile-name { color:#f5f5f5; }
.tile-sub { color:#aaa; }
.badge { border-radius:6px; background:rgba(0,0,0,.72); border-color:rgba(255,255,255,.18); }
.badge.new { color:#111; background:var(--accent); }
.play { color:#111; background:var(--accent); box-shadow:none; }
.fav.on { color:#ff667e; }
.chip, .seg, .seg button, .size, select.sel, input.txt, textarea, .opt, .sugg { border-color:rgba(255,255,255,.13); }
.chip { color:#ccc; background:#202020; border-radius:8px; }
.chip:hover, .chip.on { color:#101010; background:var(--accent); border-color:transparent; }
.seg { background:#1c1c1c; border-radius:9px; }
.seg button.on { color:#111; background:var(--accent); box-shadow:none; }
.lib-bar { background:rgba(17,17,17,.96); border-bottom-color:rgba(255,255,255,.08); }
input, textarea, select { accent-color:var(--accent); }
input.txt, textarea, select.sel { color:#f5f5f5; border-radius:8px; background:#242424; border-color:#444; }
input.txt:focus, textarea:focus, select.sel:focus { border-color:var(--accent); box-shadow:0 0 0 3px rgba(var(--accent-rgb),.12); }
.opt, .sugg { background:#202020; border-radius:10px; }
.opt:hover, .sugg:hover { border-color:var(--accent); background:#292929; }
#drawer { background:transparent !important; }
#drawer .panel { background:#171717; border-left-color:#333; box-shadow:-26px 0 70px rgba(0,0,0,.5); }
#drawer .scrim, #modal { background:rgba(0,0,0,.68); }
#modal .dlg, .dlg { background:#1b1b1b; border-color:#3a3a3a; box-shadow:0 24px 72px rgba(0,0,0,.55); backdrop-filter:blur(18px); }
#ctx { background:#202020; border-color:#3a3a3a; box-shadow:0 18px 50px rgba(0,0,0,.45); }
#ctx button:hover { background:#303030; }
.toast { background:#202020; border-color:#3a3a3a; }
.chart .bar, .chart .fill { filter:drop-shadow(0 0 6px rgba(var(--accent-rgb),.25)); }
.ring .rf { filter:drop-shadow(0 0 5px rgba(var(--accent-rgb),.35)); }
:focus-visible { outline-color:var(--accent); }
::-webkit-scrollbar-thumb { background:rgba(255,255,255,.22); border-radius:8px; }
::-webkit-scrollbar-thumb:hover { background:rgba(255,255,255,.36); }

.art.fallback { isolation:isolate; background:radial-gradient(circle at 80% 18%,rgba(155,240,11,.2),transparent 32%),linear-gradient(135deg,#26351b,#171c16 52%,#101010) !important; }
.art.fallback::before { content:""; position:absolute; z-index:0; inset:0; opacity:.55; background:linear-gradient(135deg,transparent 48%,rgba(155,240,11,.1) 48.2%,transparent 49%),linear-gradient(45deg,transparent 62%,rgba(255,255,255,.07) 62.2%,transparent 63%); }
.art.fallback .ini { color:#eaffca; font-size:clamp(42px,7vw,88px); text-shadow:0 6px 25px rgba(0,0,0,.7); }
.fallback-name { position:absolute; z-index:1; left:15px; right:15px; bottom:14px; color:#f4f4f4; font:700 11px/1.25 var(--body); letter-spacing:.12em; text-transform:uppercase; text-shadow:0 2px 8px rgba(0,0,0,.9); overflow:hidden; display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; }
.art:not(.fallback) .fallback-name, .art.loaded .fallback-name, .art.has-icon .fallback-name, .hero .art.fallback .fallback-name { display:none; }
.art.has-icon .icon { width:88px; height:88px; padding:10px; border-radius:13px; border:1px solid rgba(255,255,255,.24); background:#202020; box-shadow:0 10px 28px rgba(0,0,0,.44),0 0 0 4px rgba(155,240,11,.08); }
.art.has-icon::before { background:radial-gradient(circle,rgba(155,240,11,.24),transparent 68%); }
.nav-count { background:var(--accent); color:#111; }
.queue-toggle { border-radius:8px; color:#fff; background:rgba(20,20,20,.86); border-color:rgba(255,255,255,.2); }
.queue-toggle.on { color:#111; background:var(--accent); border-color:transparent; }
.queue-page { max-width:1500px; }
.queue-heading { border-radius:14px; border-color:rgba(255,255,255,.10); background:radial-gradient(circle at 90% 15%,rgba(155,240,11,.10),transparent 32%),linear-gradient(145deg,#1d1d1d,#171717); box-shadow:0 10px 28px rgba(0,0,0,.18); }
.queue-heading .eyebrow { color:var(--accent); }
.queue-heading h1 { margin:7px 0 5px; font:800 clamp(25px,3vw,38px)/1.08 var(--display); letter-spacing:-.035em; }
.queue-heading p { margin:0; max-width:62ch; color:var(--text2); }
.queue-heading-actions { display:flex; align-items:center; gap:10px; flex:none; }
.queue-count { min-width:88px; padding:11px 15px; border:1px solid #3b3b3b; border-radius:8px; background:#242424; text-align:center; font-size:12px; font-weight:700; }
.queue-empty { max-width:720px; margin:48px auto; padding:44px; text-align:center; background:#1b1b1b; }
.queue-empty-mark { width:64px; height:64px; margin:0 auto 18px; display:grid; place-items:center; color:#111; border:0; border-radius:12px; background:var(--accent); }
.queue-empty h2 { margin:0 0 8px; font:800 24px/1.1 var(--display); }
.queue-empty p { margin:0 auto 20px; max-width:46ch; color:var(--text2); }
.queue-grid { padding-top:6px; }

/* Settings as an Xbox personalization panel. */
.set-layout { grid-template-columns:200px minmax(0,920px); gap:24px; justify-content:center; padding-top:8px; }
.set-nav { gap:5px; padding:8px; border:1px solid rgba(255,255,255,.08); border-radius:12px; background:#171717; }
.set-nav button { padding:12px 14px; border-radius:8px; color:#aaa; }
.set-nav button:hover { color:#fff; background:#242424; }
.set-nav button.on { color:#111; background:var(--accent); border-color:transparent; }
.set-body { min-width:0; }
.sec { scroll-margin-top:18px; margin-bottom:24px; }
.sec > .h { margin:0 0 12px; color:#fff; font-size:18px; text-transform:uppercase; letter-spacing:.045em; }
.sec > .card { padding:8px 22px; border-radius:12px; }
.setrow { min-height:66px; gap:24px; border-bottom:1px solid rgba(255,255,255,.08); }
.setrow:last-child { border-bottom:0; }
.setrow .t { color:#f1f1f1; font-weight:700; }
.setrow .d { color:#a9a9a9; line-height:1.45; }
.sw { border-color:#4a4a4a; background:#333; }
.sw::after { background:#ddd; }
.sw.on { background:var(--accent); border-color:var(--accent); }
.sw.on::after { background:#111; }
.themes { gap:8px; }
.swatch { border:1px solid rgba(255,255,255,.18); border-radius:8px; }
.swatch.on { outline:2px solid var(--accent); outline-offset:2px; }
.kbd-list { gap:0 18px; }
.kbd-list > * { padding:11px 0; border-bottom:1px solid rgba(255,255,255,.07); }
.kbd-list b { color:var(--accent); }
.frow { background:#222; border:1px solid #353535; border-radius:8px; }
@media (max-width:980px) {
  .set-layout { grid-template-columns:minmax(0,1fr); gap:14px; }
  .set-nav { position:sticky; top:4px; z-index:7; display:flex; flex-direction:row; overflow-x:auto; }
  .set-nav button { flex:0 0 auto; white-space:nowrap; }
}
@media (max-width:640px) {
  :root { --rail:60px; }
  #rail { background:#111; }
  .brand { border-radius:10px; }
  .rail-btn { border-radius:7px; }
  .hero { border-radius:13px; }
  .card, .sec { border-radius:11px; }
  .set-body .sec > .card { padding:4px 14px; }
  .setrow { align-items:flex-start; padding:13px 0; gap:14px; }
  .setrow > :last-child { flex:none; }
  .src-grid { gap:0 18px; }
  .queue-heading { align-items:flex-start; flex-direction:column; padding:20px; gap:16px; }
  .queue-heading-actions { width:100%; justify-content:space-between; }
  .queue-empty { margin:24px auto; padding:28px 20px; }
  .queue-toggle { top:48px; right:8px; width:32px; height:32px; }
}
"""

STYLE_XBOX_PC_LAYOUT = r"""

/* Xbox PC layout: broad navigation, recent games, compact feature band. */
:root { --rail: 236px; --r: 10px; --r-sm: 7px; }
body { background:#0e0e0e; }
#bg { opacity:.24; }
#bgart { filter:blur(42px) brightness(.22) saturate(.82); }
#bg .smoke { opacity:.24; }
#app { grid-template-columns:var(--rail) minmax(0,1fr); }
#rail {
  align-items:stretch; gap:8px; padding:12px 10px 12px; overflow:hidden;
  background:#101010; border-right:1px solid rgba(255,255,255,.075); box-shadow:8px 0 26px rgba(0,0,0,.16); backdrop-filter:none;
}
.brand {
  display:flex; align-items:center; justify-content:flex-start; gap:11px; width:100%; height:44px; flex:none;
  margin:0 0 8px; padding:5px 11px; color:#f3f3f3; border:0; border-radius:7px; background:transparent; box-shadow:none;
}
.brand::after { content:"GAME HUB"; color:#f4f4f4; font:700 13px/1 var(--body); letter-spacing:.13em; }
.brand svg { width:30px; height:30px; flex:none; color:var(--accent); }
#nav { flex:0 0 auto; align-items:stretch; gap:2px; }
.rail-btn {
  display:flex; flex-direction:row; align-items:center; justify-content:flex-start; gap:13px; width:100%; min-height:38px; height:38px;
  padding:0 11px; color:#b5b5b5; border:1px solid transparent; border-radius:6px; font:600 13px/1 var(--body); letter-spacing:0; text-transform:none;
  transition:background .16s ease,color .16s ease,border-color .16s ease;
}
.rail-btn svg { width:20px; height:20px; flex:none; color:#a8a8a8; }
.rail-btn:hover, .rail-btn:focus-visible { transform:none; color:#fff; background:#202020; }
.rail-btn.on, .rail-btn.active { color:#fff; background:#242424; border-color:rgba(255,255,255,.055); box-shadow:inset 3px 0 var(--accent); }
.rail-btn.on svg, .rail-btn.active svg { color:var(--accent); }
.nav-count { margin-left:auto; min-width:20px; padding:3px 6px; border-radius:10px; background:var(--accent); color:#111; text-align:center; font-size:10px; }
#rail-recents { min-height:0; flex:1; display:flex; flex-direction:column; gap:3px; margin-top:5px; padding:10px 0 8px; overflow:auto; border-top:1px solid rgba(255,255,255,.08); }
.rail-label { padding:0 11px 8px; color:#919191; font:600 10px/1.2 var(--body); letter-spacing:.10em; text-transform:uppercase; }
.rail-recent { display:flex; align-items:center; gap:10px; min-width:0; padding:6px 8px; border:0; border-radius:6px; background:transparent; color:#e6e6e6; text-align:left; transition:background .14s ease; }
.rail-recent:hover, .rail-recent:focus-visible { background:#222; }
.rail-recent-thumb { position:relative; display:block; width:36px; height:36px; flex:none; overflow:hidden; border-radius:5px; background:#252525; }
.rail-recent-thumb .art { position:absolute; inset:0; width:100%; height:100%; aspect-ratio:1; border:0; border-radius:0; box-shadow:none; }
.rail-recent-thumb .art .icon { width:100%; height:100%; padding:2px; border:0; border-radius:0; object-fit:cover; box-shadow:none; }
.rail-recent-thumb .art .ini { font-size:12px !important; }
.rail-recent-thumb .fallback-name, .rail-recent-thumb .badge { display:none !important; }
.rail-recent-copy { display:flex; flex-direction:column; min-width:0; gap:4px; }
.rail-recent-copy b { overflow:hidden; color:#ededed; font:600 12px/1.2 var(--body); text-overflow:ellipsis; white-space:nowrap; }
.rail-recent-copy small { color:#929292; font:400 10px/1.2 var(--body); }
.rail-recent-empty { padding:4px 11px; color:#8c8c8c; font:400 11px/1.45 var(--body); }
.rail-foot { width:100%; align-items:stretch; gap:4px; }
#nav2 .rail-btn { margin:0; }
.rail-btn.small { min-height:36px; height:36px; margin:0; }
.rail-btn.small::after { content:"Fullscreen"; color:inherit; font:600 12px/1 var(--body); letter-spacing:0; text-transform:none; }
#main { min-width:0; background:transparent; }
#top {
  display:flex; min-height:58px; gap:22px; padding:9px 22px; border-bottom:1px solid rgba(255,255,255,.07);
  background:#101010; backdrop-filter:none;
}
.crumbs { min-width:95px; gap:0; }
#hubname, .crumbs .sep { display:none; }
.crumbs #ptitle { color:#f0f0f0; font:600 14px/1.2 var(--body); letter-spacing:0; text-transform:none; }
.search { width:min(470px,48vw); max-width:470px; height:38px; margin-inline:auto; border-radius:7px; background:#1b1b1b; box-shadow:none; }
.search:focus-within { background:#202020; }
.top-right { min-width:158px; gap:9px; }
.pill-btn { height:36px; min-height:36px; border-radius:6px; }
#clock { min-width:70px; padding:8px 10px; border-radius:6px; font-size:11px; }
#view { padding:17px clamp(16px,2.1vw,28px) 46px; }
.home-grid {
  grid-template-columns:minmax(0,1fr) 270px; grid-template-areas:"hero side" "rows rows" "info info";
  gap:0 20px; align-items:start;
}
.home-side { gap:12px; padding-top:0; }
.home-info { grid-area:info; display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:14px; margin-top:22px; }
.home-info .card { min-width:0; }
.hero { min-height:clamp(220px,29vh,290px); margin:0; border-radius:9px; border-color:rgba(255,255,255,.12); background:#171717; box-shadow:0 12px 28px rgba(0,0,0,.25); }
.hero-shade { background:linear-gradient(90deg,rgba(8,8,8,.87),rgba(8,8,8,.53) 43%,rgba(8,8,8,.07) 100%),linear-gradient(0deg,rgba(8,8,8,.74),transparent 68%); }
.hero-body { left:24px; right:24px; bottom:22px; max-width:520px; }
.hero .eyebrow { display:inline-flex; padding:0; border:0; background:transparent; color:#ddd; font:600 12px/1.2 var(--body); letter-spacing:0; text-transform:none; }
.hero-title { max-width:18ch; margin:8px 0 9px; font:700 clamp(23px,2.4vw,34px)/1.08 var(--display); letter-spacing:-.02em; text-transform:none; }
.meta { gap:7px 15px; font-size:11px; }
.hero-actions { gap:8px; margin-top:11px; }
.btn, .btn.big, .btn.primary { border-radius:6px; }
.btn.big.primary { min-height:38px; height:38px; padding-inline:16px; }
.btn.big { min-height:38px; height:38px; padding-inline:15px; }
.card, .stat, .sec, .empty, .widget { border-radius:8px; background:#191919; border-color:rgba(255,255,255,.085); box-shadow:none; }
.card { padding:14px; }
.card h3 { margin-bottom:10px; font-size:14px; }
.home-side .card { padding:13px; }
.xbox-recent { display:flex; flex-direction:column; gap:3px; }
.xbox-recent h3, .home-side .card h3 { display:flex; align-items:center; justify-content:space-between; margin-bottom:5px; color:#f0f0f0; font:600 14px/1.2 var(--body); letter-spacing:0; text-transform:none; }
.xbox-recent-item { display:flex; align-items:center; gap:10px; min-width:0; padding:6px; border:0; border-radius:6px; background:transparent; color:#eee; text-align:left; }
.xbox-recent-item:hover, .xbox-recent-item:focus-visible { background:#252525; }
.xbox-recent-thumb { position:relative; display:block; width:42px; height:42px; flex:none; overflow:hidden; border-radius:5px; background:#262626; }
.xbox-recent-thumb .art { position:absolute; inset:0; width:100%; height:100%; aspect-ratio:1; border:0; border-radius:0; box-shadow:none; }
.xbox-recent-thumb .art .icon { width:100%; height:100%; padding:2px; border:0; border-radius:0; object-fit:cover; box-shadow:none; }
.xbox-recent-thumb .art .ini { font-size:13px !important; }
.xbox-recent-thumb .fallback-name, .xbox-recent-thumb .badge { display:none !important; }
.xbox-recent-copy { display:flex; flex-direction:column; min-width:0; gap:4px; }
.xbox-recent-copy b { overflow:hidden; color:#eee; font:600 11px/1.2 var(--body); text-overflow:ellipsis; white-space:nowrap; }
.xbox-recent-copy small { color:#929292; font:400 9px/1.2 var(--body); }
.row-head { margin-bottom:8px; border-bottom-color:rgba(255,255,255,.08); }
.row-head .h, .sec > .h { color:#f2f2f2; font:600 17px/1.2 var(--body); letter-spacing:0; text-transform:none; }
.home-rows .row:first-child { margin-top:20px; }
.scroller { gap:12px; padding:12px 4px 19px; }
.scroller .tile { flex-basis:clamp(200px,19vw,280px); }
.scroller .tile.port { flex-basis:clamp(138px,12vw,180px); }
.tile-art { border-radius:6px; box-shadow:0 8px 18px rgba(0,0,0,.2); }
.tile:hover, .tile:focus-visible { transform:translateY(-3px); }
.tile:hover .tile-art, .tile:focus-visible .tile-art { border-color:#f3f3f3; box-shadow:0 0 0 1px #f3f3f3,0 9px 22px rgba(0,0,0,.25); }
.tile:focus-visible .tile-art { border-color:var(--accent); box-shadow:0 0 0 2px var(--accent); }
.tile-name { margin-top:8px; font:600 12px/1.3 var(--body); }
.tile-sub { font:400 10px/1.25 var(--body); }
.lib-bar { border-radius:8px; }
.chip, .seg, .seg button, .size, select.sel { border-radius:6px; }
.set-layout { grid-template-columns:190px minmax(0,1fr); max-width:1120px; gap:18px; }
.set-nav { border-radius:8px; }
.set-nav button { border-radius:6px; }
.sec { border-radius:8px; }
.sec > .card { border-radius:8px; }
.queue-heading, .queue-empty { border-radius:8px; }
:focus-visible { outline-color:#fff; outline-offset:2px; }
@media (max-width:1100px) {
  .home-grid { grid-template-columns:minmax(0,1fr); grid-template-areas:"hero" "side" "rows" "info"; }
  .home-side { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr)); margin-top:14px; }
  .home-info { grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); }
}
@media (max-width:1000px) {
  #top { gap:12px; padding-inline:14px; }
  .crumbs { min-width:70px; }
  .search { width:min(260px,33vw); max-width:260px; }
  .top-right { min-width:150px; gap:8px; }
  #scan-txt { display:none; }
  .pill-btn { width:36px; padding:0; justify-content:center; }
}
@media (max-width:680px) {
  :root { --rail:70px; }
  #rail { align-items:center; padding:10px 7px; }
  .brand { width:48px; justify-content:center; padding:4px; }
  .brand::after, #rail-recents { display:none; }
  #nav { width:100%; align-items:center; }
  .rail-btn { width:52px; height:48px; min-height:48px; flex-direction:column; justify-content:center; gap:3px; padding:4px 1px; font-size:8px; }
  .rail-btn svg { width:19px; height:19px; }
  .nav-count { min-width:15px; padding:2px 4px; }
  .rail-foot { align-items:center; }
  #nav2 .rail-btn, .rail-btn.small { width:52px; }
  .rail-btn.small::after { display:none; }
  #top { gap:12px; padding-inline:14px; }
  #view { padding-inline:14px; }
  .home-side { grid-template-columns:repeat(2,minmax(0,1fr)); }
  .home-info { grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); }
}
@media (max-width:560px) {
  :root { --rail:58px; }
  #rail { padding-inline:4px; }
  .brand { width:42px; height:42px; }
  .rail-btn, #nav2 .rail-btn, .rail-btn.small { width:46px; }
  #top { display:grid; grid-template-columns:minmax(0,1fr) auto; grid-template-areas:"crumbs actions" "search search"; gap:8px; }
  .crumbs { grid-area:crumbs; }
  .search { grid-area:search; width:100%; max-width:none; margin:0; }
  .top-right { grid-area:actions; min-width:0; }
  .home-side { grid-template-columns:minmax(0,1fr); }
  .home-info { grid-template-columns:minmax(0,1fr); }
  .hero { min-height:240px; }
  .hero-body { left:16px; right:16px; bottom:16px; }
  .meta { font-size:10px; }
}

/* Home dashboard polish: hierarchy, responsive shelves, and keyboard focus. */
body.xbox-home .xbox-dashboard-content { gap:clamp(18px,2.8vh,32px); }
body.xbox-home .xbox-game-shelf { align-items:stretch; gap:clamp(14px,1.6vw,24px); }
body.xbox-home .xbox-selected-wrap { flex-basis:clamp(190px,18vw,300px); height:clamp(230px,31vh,330px); }
body.xbox-home .xbox-selected-game { border-radius:14px; box-shadow:0 0 0 1px rgba(155,240,11,.55),0 18px 52px rgba(0,0,0,.48),0 0 38px rgba(155,240,11,.14); }
body.xbox-home .xbox-selected-game:hover { transform:translateY(-3px); }
body.xbox-home .xbox-selected-name { max-width:12ch; font-size:clamp(22px,2.2vw,32px); line-height:1.04; text-wrap:balance; }
body.xbox-home .xbox-selected-play { border-radius:8px; box-shadow:0 8px 24px rgba(0,0,0,.35); }
body.xbox-home .xbox-game-strip { grid-template-columns:repeat(3,minmax(92px,1fr)); align-content:stretch; gap:10px; }
body.xbox-home .xbox-game-card { min-height:0; aspect-ratio:1.14; border-radius:10px; box-shadow:0 10px 28px rgba(0,0,0,.28); transition:transform .18s ease,border-color .18s ease,box-shadow .18s ease; }
body.xbox-home .xbox-game-card:hover { transform:translateY(-4px); border-color:rgba(255,255,255,.58); box-shadow:0 16px 32px rgba(0,0,0,.38); }
body.xbox-home .xbox-game-card-name { padding:24px 10px 10px; font-size:11px; line-height:1.2; }
body.xbox-home .xbox-promo-grid { grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; }
body.xbox-home .xbox-promo { min-height:clamp(118px,16vh,172px); border-radius:10px; box-shadow:0 10px 28px rgba(0,0,0,.24); transition:transform .18s ease,border-color .18s ease,box-shadow .18s ease; }
body.xbox-home .xbox-promo:hover { transform:translateY(-3px); border-color:rgba(255,255,255,.40); box-shadow:0 16px 34px rgba(0,0,0,.36); }
body.xbox-home .xbox-promo-label { padding:12px; }
body.xbox-home .xbox-promo-label small { color:rgba(255,255,255,.76); font-size:9px; letter-spacing:.11em; }
body.xbox-home .xbox-promo-label b { font-size:clamp(12px,1.1vw,15px); line-height:1.2; text-wrap:balance; }
body.xbox-home .xbox-promo-overlay { background:linear-gradient(180deg,transparent 18%,rgba(0,0,0,.78)); }
body.xbox-home .xbox-selected-game:focus-visible,
body.xbox-home .xbox-selected-play:focus-visible,
body.xbox-home .xbox-game-card:focus-visible,
body.xbox-home .xbox-promo:focus-visible,
body.xbox-home .xbox-nav-button:focus-visible,
body.xbox-home .xbox-profile-summary:focus-visible { outline:3px solid #caff8c; outline-offset:4px; }
@media (max-width:900px) {
  body.xbox-home .xbox-dashboard { justify-content:flex-start; padding-top:10px; }
  body.xbox-home .xbox-game-strip { grid-template-columns:repeat(3,minmax(0,1fr)); }
  body.xbox-home .xbox-promo-grid { grid-template-columns:repeat(2,minmax(0,1fr)); }
}
@media (max-width:600px) {
  body.xbox-home #top { min-height:104px; }
  body.xbox-home .xbox-dashboard { min-height:calc(100vh - 104px); padding:8px 14px 24px; }
  body.xbox-home .xbox-dashboard-content { gap:18px; }
  body.xbox-home .xbox-game-shelf { flex-direction:column; align-items:stretch; }
  body.xbox-home .xbox-selected-wrap { flex:none; width:min(100%,340px); height:clamp(210px,34vh,280px); margin-inline:auto; }
  body.xbox-home .xbox-game-strip { grid-template-columns:repeat(3,minmax(0,1fr)); gap:8px; }
  body.xbox-home .xbox-game-card { aspect-ratio:1.25; }
  body.xbox-home .xbox-promo-grid { gap:8px; }
  body.xbox-home .xbox-promo { min-height:112px; }
  body.xbox-home .xbox-promo-label { padding:9px; }
  body.xbox-home .xbox-promo-label small { font-size:8px; }
}
@media (prefers-reduced-motion:reduce) {
  body.xbox-home .xbox-selected-game, body.xbox-home .xbox-game-card, body.xbox-home .xbox-promo { transition:none; }
  body.xbox-home .xbox-selected-game:hover, body.xbox-home .xbox-game-card:hover, body.xbox-home .xbox-promo:hover { transform:none; }
}
"""


def apply_xbox_pc_layout(gamehub, patch_js_once) -> None:
    """Sidebar/recents markup plus the merged Xbox PC stylesheet."""
    del patch_js_once  # only CSS here; kept in the signature for uniform call sites
    gamehub.STYLE_CSS += STYLE_XBOX_SHELL
    gamehub.STYLE_CSS += STYLE_XBOX_PC_LAYOUT
    gamehub.STYLE_CSS += r"""

/* Interface refinement: stronger hierarchy, quieter chrome, and consistent controls. */
:root {
  --gh-ease:cubic-bezier(.2,.7,.2,1);
  --gh-surface:rgba(24,27,24,.96);
  --gh-surface-raised:rgba(32,36,32,.98);
  --gh-line:rgba(255,255,255,.105);
  --gh-text-muted:#a7aea2;
}
html, body { text-rendering:optimizeLegibility; -webkit-font-smoothing:antialiased; }
body { letter-spacing:.01em; }
button, input, select, textarea { font-family:var(--body); }
button { -webkit-tap-highlight-color:transparent; }
button:not(:disabled), [role="button"]:not(:disabled) { cursor:pointer; }
#rail {
  border-right:1px solid rgba(255,255,255,.055);
  background:linear-gradient(180deg,rgba(18,20,17,.98),rgba(12,14,12,.98));
  box-shadow:10px 0 32px rgba(0,0,0,.16);
}
#top {
  border-bottom-color:rgba(255,255,255,.075);
  background:rgba(16,18,16,.82);
  backdrop-filter:blur(18px) saturate(1.15);
  -webkit-backdrop-filter:blur(18px) saturate(1.15);
}
#view { scrollbar-gutter:stable; }
.page { max-width:1500px; margin-inline:auto; }
.page-head h1, .sec-title, .lib-title {
  letter-spacing:-.025em;
  text-wrap:balance;
}
.rail-btn {
  border:1px solid transparent;
  border-radius:8px;
  transition:transform .16s var(--gh-ease),background .16s ease,border-color .16s ease,color .16s ease;
}
.rail-btn:hover { transform:translateX(2px); border-color:rgba(255,255,255,.075); background:rgba(255,255,255,.07); }
.rail-btn.on { border-color:rgba(var(--accent-rgb),.20); background:linear-gradient(90deg,rgba(var(--accent-rgb),.14),rgba(var(--accent-rgb),.05)); }
.rail-btn.on::before { width:3px; border-radius:3px; background:var(--accent); box-shadow:0 0 12px rgba(var(--accent-rgb),.55); }
.search {
  min-height:38px;
  border:1px solid rgba(255,255,255,.095);
  border-radius:8px;
  background:rgba(255,255,255,.045);
}
.search:focus-within { border-color:rgba(var(--accent-rgb),.55); background:rgba(255,255,255,.065); box-shadow:0 0 0 3px rgba(var(--accent-rgb),.10); }
.search input::placeholder { color:#858d82; }
.btn, .pill-btn, .link {
  border-radius:7px;
  font-weight:700;
  transition:transform .16s var(--gh-ease),background .16s ease,border-color .16s ease,box-shadow .16s ease;
}
.btn.primary, .pill-btn.primary { box-shadow:0 8px 22px rgba(var(--accent-rgb),.12); }
.btn:not(:disabled):active, .pill-btn:not(:disabled):active, .link:not(:disabled):active { transform:translateY(1px) scale(.985); }
.card, .sec, .tile-art, .lib-row, .set-nav, .setrow {
  border-color:var(--gh-line);
}
.card, .sec, .set-nav {
  background:linear-gradient(145deg,var(--gh-surface-raised),var(--gh-surface));
  box-shadow:0 12px 34px rgba(0,0,0,.14);
}
.card { border-radius:10px; }
.tile { transform:translateZ(0); }
.tile-art {
  border-radius:9px;
  background:#222720;
  box-shadow:0 8px 20px rgba(0,0,0,.18);
  transition:transform .18s var(--gh-ease),border-color .18s ease,box-shadow .18s ease;
}
.tile:hover .tile-art, .tile:focus-within .tile-art {
  transform:translateY(-4px);
  border-color:rgba(255,255,255,.34);
  box-shadow:0 14px 28px rgba(0,0,0,.34),0 0 0 1px rgba(var(--accent-rgb),.10);
}
.tile-name { color:#edf1e9; font-size:12px; }
.tile-sub { color:var(--gh-text-muted); }
.hero {
  border:1px solid rgba(255,255,255,.11);
  border-radius:12px;
  box-shadow:0 22px 48px rgba(0,0,0,.28);
}
.hero::after { background:linear-gradient(180deg,rgba(0,0,0,.02) 20%,rgba(9,11,9,.78) 100%),linear-gradient(90deg,rgba(9,11,9,.76),transparent 74%); }
.hero-body { text-shadow:0 2px 18px rgba(0,0,0,.72); }
.hero-title { max-width:20ch; font-size:clamp(30px,4.3vw,54px); text-wrap:balance; }
.chip, .seg, .seg button, select.sel, .lib-bar {
  border-radius:7px;
  border-color:rgba(255,255,255,.09);
}
.set-nav button {
  min-height:43px;
  border-radius:7px;
}
.set-nav button.on {
  background:linear-gradient(90deg,rgba(var(--accent-rgb),.15),rgba(var(--accent-rgb),.055));
  box-shadow:inset 3px 0 0 var(--accent);
}
.setrow {
  border-bottom:1px solid rgba(255,255,255,.07);
}
::-webkit-scrollbar { width:10px; height:10px; }
::-webkit-scrollbar-track { background:rgba(0,0,0,.10); }
::-webkit-scrollbar-thumb { border:3px solid transparent; border-radius:10px; background:rgba(210,220,205,.22); background-clip:padding-box; }
::-webkit-scrollbar-thumb:hover { background:rgba(210,220,205,.34); background-clip:padding-box; }
:focus-visible { outline:2px solid #dfffbd; outline-offset:3px; }
@media (max-width:680px) {
  #top { padding-inline:12px; }
  #view { padding-inline:12px; }
  .page { max-width:none; }
  .hero { min-height:270px; }
  .hero-title { font-size:clamp(28px,9vw,42px); }
  .rail-btn:hover { transform:none; }
}
@media (prefers-reduced-motion:reduce) {
  .rail-btn, .btn, .pill-btn, .link, .tile-art { transition:none; }
  .rail-btn:hover, .tile:hover .tile-art, .tile:focus-within .tile-art { transform:none; }
}
"""



def apply_theme_row_removal(gamehub, patch_js_once) -> None:
    """EXE-only: drop the theme swatch row from the settings page."""
    patch_js_once("""      <div class="setrow"><div><div class="t">Theme</div><div class="d">Accent colour for buttons, glow and highlights.</div></div>
        <div class="themes">${THEMES.map(([k, n, c]) => `<button class="swatch ${st.theme === k ? 'on' : ''}" data-act="theme" data-v="${k}" title="${n}" style="background:linear-gradient(145deg,${c},#0b0b0b 140%)"><span>${n}</span></button>`).join('')}</div></div>
""", "", "remove theme setting")


# --------------------------------------------------------------------------
# Shared markup for the boot and sign-in screens.
# --------------------------------------------------------------------------

BOOT_MARKUP_CORE = r"""<div id="xbox-loading">
  <div class="gh-aurora" aria-hidden="true"><i></i><i></i><i></i></div>
  <div class="gh-cards" aria-hidden="true"><b></b><b></b><b></b></div>
  <div class="xb-splash">
    <div class="gh-orb">
"""

BOOT_CORE_CSS = r"""

/* Boot screen v3 core */
@property --gh-pct { syntax:'<integer>'; initial-value:0; inherits:true; }
#xbox-loading { background:#030403; overflow:hidden; }
#xbox-loading { --gh-pct:0; }
#xbox-loading .gh-sr-only { position:absolute; width:1px; height:1px; padding:0; margin:-1px; overflow:hidden; clip:rect(0,0,0,0); white-space:nowrap; border:0; }
#xbox-loading .gh-aurora { position:absolute; inset:-20%; filter:blur(72px) saturate(1.25); animation:gh-fade 1.4s ease both; }
#xbox-loading .gh-aurora i { position:absolute; border-radius:50%; }
#xbox-loading .gh-aurora i:nth-child(1) { width:58vmax; height:58vmax; left:-8%; top:-28%; background:radial-gradient(circle,rgba(155,240,11,.30),transparent 62%); animation:gh-drift1 12s ease-in-out infinite alternate; }
#xbox-loading .gh-aurora i:nth-child(2) { width:52vmax; height:52vmax; right:-10%; bottom:-34%; background:radial-gradient(circle,rgba(16,150,40,.46),transparent 62%); animation:gh-drift2 14s ease-in-out infinite alternate; }
#xbox-loading .gh-aurora i:nth-child(3) { width:30vmax; height:30vmax; left:36%; top:30%; background:radial-gradient(circle,rgba(110,255,190,.13),transparent 65%); animation:gh-drift1 9s ease-in-out infinite alternate-reverse; }
#xbox-loading .gh-cards { position:absolute; inset:0; display:flex; flex-direction:column; justify-content:center; gap:30px; transform:rotate(-6deg) scale(1.25); opacity:.55; -webkit-mask-image:radial-gradient(ellipse 60% 55% at 50% 50%,transparent 25%,#000 95%); mask-image:radial-gradient(ellipse 60% 55% at 50% 50%,transparent 25%,#000 95%); animation:gh-fade 1.6s ease .2s both; pointer-events:none; }
#xbox-loading .gh-cards b { display:block; height:168px; background:linear-gradient(180deg,rgba(255,255,255,.085),rgba(255,255,255,.014)); filter:blur(1.5px); -webkit-mask-image:repeating-linear-gradient(90deg,#000 0 118px,transparent 118px 140px); mask-image:repeating-linear-gradient(90deg,#000 0 118px,transparent 118px 140px); animation:gh-row 46s linear infinite; }
#xbox-loading .gh-cards b:nth-child(2) { animation-duration:58s; animation-direction:reverse; margin-left:-60px; }
#xbox-loading .gh-cards b:nth-child(3) { animation-duration:70s; }
#xbox-loading .xb-splash { position:relative; z-index:1; gap:0; align-items:center; animation:none; }
#xbox-loading .gh-orb { position:relative; display:grid; place-items:center; width:184px; height:184px; margin-bottom:26px; border-radius:50%; background:radial-gradient(circle at 50% 38%,rgba(155,240,11,.14),rgba(255,255,255,.025) 58%,transparent 70%); box-shadow:0 0 90px rgba(155,240,11,.16),inset 0 0 40px rgba(155,240,11,.05); animation:gh-pop .9s cubic-bezier(.2,.8,.2,1) both; }
#xbox-loading .gh-orb::before { content:""; position:absolute; inset:0; border-radius:50%; background:conic-gradient(from 0deg,var(--accent,#9bf00b) 0,rgba(155,240,11,.0) 34%,rgba(155,240,11,.0) 100%); -webkit-mask:radial-gradient(farthest-side,transparent calc(100% - 3px),#000 calc(100% - 2px)); mask:radial-gradient(farthest-side,transparent calc(100% - 3px),#000 calc(100% - 2px)); filter:drop-shadow(0 0 8px rgba(155,240,11,.8)); animation:gh-spin 1.7s linear infinite; }
#xbox-loading .gh-orb::after { content:""; position:absolute; inset:15px; border-radius:50%; background:repeating-conic-gradient(rgba(155,240,11,.55) 0 .7deg,transparent .7deg 7.5deg); -webkit-mask:radial-gradient(farthest-side,transparent calc(100% - 7px),#000 calc(100% - 6px)); mask:radial-gradient(farthest-side,transparent calc(100% - 7px),#000 calc(100% - 6px)); opacity:.6; animation:gh-spin 30s linear infinite reverse; }
#xbox-loading .xb-mark { position:relative; z-index:1; width:92px; height:92px; stroke:var(--accent,#9bf00b); stroke-width:2; stroke-dasharray:1; stroke-dashoffset:1; filter:drop-shadow(0 0 16px rgba(155,240,11,.6)); animation:gh-draw 1.5s cubic-bezier(.65,0,.25,1) .15s forwards, gh-pulse 2.4s ease-in-out 1.7s infinite; }
#xbox-loading .xb-wordmark { margin:0; padding-left:.46em; color:#f7f9f3; font:800 32px/1 var(--body); letter-spacing:.46em; text-shadow:0 0 30px rgba(155,240,11,.35); animation:gh-word 1.3s cubic-bezier(.2,.7,.2,1) .55s both; }
#xbox-loading .gh-tag { margin-top:14px; padding-left:.34em; color:#868c80; font:500 11.5px/1 var(--body); letter-spacing:.34em; text-transform:uppercase; animation:gh-fade .9s ease 1.2s both; }
#xbox-loading .xb-loader { position:relative; width:320px; height:4px; margin:40px 0 0; overflow:visible; border-radius:2px; background:rgba(255,255,255,.09); animation:gh-fade .6s ease .9s both; }
#xbox-loading .xb-loader i::after { content:""; position:absolute; right:-3px; top:50%; width:8px; height:8px; margin-top:-4px; border-radius:50%; background:#eaffb8; box-shadow:0 0 12px 3px rgba(190,255,70,.9); }
#xbox-loading .gh-meta { display:flex; align-items:center; justify-content:space-between; width:320px; margin-top:12px; animation:gh-fade .6s ease 1s both; }
#xbox-loading .xb-status { position:relative; flex:1; min-width:0; height:16px; margin:0; animation:none; text-align:left; }
#xbox-loading .xb-status span { position:absolute; left:0; top:0; right:0; color:#a2a99a; font:600 11px/16px var(--body); letter-spacing:.14em; text-transform:uppercase; opacity:0; animation-duration:2.4s; animation-delay:.9s; animation-fill-mode:both; }
#xbox-loading .xb-status span:nth-child(1) { animation-name:gh-s1; }
#xbox-loading .xb-status span:nth-child(2) { animation-name:gh-s2; }
#xbox-loading .xb-status span:nth-child(3) { animation-name:gh-s3; }
#xbox-loading .xb-pct { height:16px; margin:0; color:#e6eadf; font:700 12px/16px var(--body); letter-spacing:.1em; font-variant-numeric:tabular-nums; animation:none; }
#xbox-loading .xb-boot-foot { position:absolute; left:0; right:0; bottom:30px; z-index:1; color:#666b62; font:500 10.5px/1 var(--body); letter-spacing:.18em; text-align:center; text-transform:uppercase; animation:gh-fade 1s ease 1.8s both; }
#xbox-loading .xb-boot-foot kbd { margin:0 3px; padding:3px 7px; border:1px solid rgba(255,255,255,.16); border-radius:4px; background:rgba(255,255,255,.05); color:#a3a99b; font:600 10px/1 var(--body); }
@keyframes gh-fade { from { opacity:0; } to { opacity:1; } }
@keyframes gh-pop { from { opacity:0; transform:scale(.88); } to { opacity:1; transform:none; } }
@keyframes gh-draw { to { stroke-dashoffset:0; } }
@keyframes gh-pulse { 0%,100% { filter:drop-shadow(0 0 12px rgba(155,240,11,.45)); } 50% { filter:drop-shadow(0 0 28px rgba(155,240,11,.9)); } }
@keyframes gh-spin { to { transform:rotate(360deg); } }
@keyframes gh-word { from { opacity:0; letter-spacing:.8em; filter:blur(8px); } to { opacity:1; letter-spacing:.46em; filter:blur(0); } }
@keyframes gh-row { to { -webkit-mask-position:-1400px 0; mask-position:-1400px 0; } }
@keyframes gh-drift1 { to { transform:translate(12vmax,8vmax) scale(1.18); } }
@keyframes gh-drift2 { to { transform:translate(-11vmax,-9vmax) scale(1.12); } }
@keyframes gh-s1 { 0% { opacity:0; transform:translateY(6px); } 10%,28% { opacity:1; transform:none; } 38%,100% { opacity:0; transform:translateY(-6px); } }
@keyframes gh-s2 { 0%,36% { opacity:0; transform:translateY(6px); } 46%,62% { opacity:1; transform:none; } 72%,100% { opacity:0; transform:translateY(-6px); } }
@keyframes gh-s3 { 0%,70% { opacity:0; transform:translateY(6px); } 80%,100% { opacity:1; transform:none; } }
@media (prefers-reduced-motion:reduce) {
  #xbox-loading *, #xbox-signin * { animation-duration:.01ms !important; animation-delay:0ms !important; animation-iteration-count:1 !important; scroll-behavior:auto !important; }
  #xbox-loading .xb-loader i { transition:none; }
}
"""


def apply_boot_screen(gamehub, patch_js_once, windows_profile=True) -> None:
    """Insert the Xbox boot + sign-in markup, its CSS and the startup JS."""
    if windows_profile:
        boot_markup = BOOT_MARKUP_CORE + r"""      <svg class="xb-mark" viewBox="0 0 40 40" aria-hidden="true"><path d="M20 4 33 11.5v17L20 36 7 28.5v-17Z" pathLength="1"/><path d="M12.5 13v14M27.5 13v14M12.5 20h15" pathLength="1"/><circle cx="20" cy="20" r="2.5" fill="currentColor" stroke="none"/></svg>
    </div>
    <div class="xb-wordmark">GAME HUB</div>
    <div class="gh-tag">Your games. One place.</div>
    <div class="xb-loader" role="progressbar" aria-label="Loading Game Hub" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><i></i></div>
    <div class="gh-meta">
      <p class="xb-status" aria-hidden="true"><span>Starting Game Hub</span><span>Loading your collection</span><span>Preparing your dashboard</span></p>
      <p id="gh-status-live" class="gh-sr-only" aria-live="polite">Starting Game Hub</p>
      <div class="xb-pct" aria-hidden="true"></div>
    </div>
  </div>
  <div class="xb-boot-foot">Press <kbd>any key</kbd> to skip</div>
</div>
<div id="xbox-signin" hidden aria-hidden="true">
  <div class="xb-login-panel">
    <svg class="xb-mark" viewBox="0 0 40 40" aria-hidden="true"><path d="M20 4 33 11.5v17L20 36 7 28.5v-17Z"/><path d="M12.5 13v14M27.5 13v14M12.5 20h15"/><circle cx="20" cy="20" r="2.5" fill="currentColor" stroke="none"/></svg>
    <div class="xb-login-overline">GAME HUB ACCOUNT</div>
    <h1>Welcome back</h1>
    <p class="xb-login-desc">Your Windows profile is ready. Continue to your game library.</p>
    <div class="xb-profile-card">
      <span id="xb-login-avatar" class="xb-avatar">GH</span>
      <span class="xb-profile-copy"><b id="xb-login-name">Windows user</b><small id="xb-login-provider">Windows profile · This PC</small></span>
      <span class="xb-profile-check" aria-hidden="true">✓</span>
    </div>
    <div class="gh-profile-picture-actions">
      <button type="button" class="xb-account-mode" data-act="changeProfilePicture">Choose profile picture</button>
      <button type="button" class="xb-account-mode gh-remove-profile-picture" data-act="removeProfilePicture" hidden>Remove picture</button>
    </div>
    <p id="gh-profile-picture-feedback" class="gh-profile-picture-feedback" role="status" aria-live="polite"></p>
    <div id="xb-account-active" class="xb-account-active">
      <p id="xb-account-welcome">Your Windows profile is ready on this PC.</p>
      <button class="btn primary xb-continue" data-act="localSignIn">Continue to Game Hub</button>
    </div>
    <p id="xb-login-note" class="xb-login-note">Uses the Windows profile already signed in on this PC. No separate password or online account is required.</p>
  </div>
</div>
<input id="gh-avatar-file" type="file" accept="image/png,image/jpeg,image/webp,image/gif" hidden>
<div id="gh-controller-status" class="gh-controller-status" role="status" aria-live="polite" hidden>
  <span class="gh-controller-dot" aria-hidden="true"></span>
  <span><b>Controller connected</b><small>D-pad / stick Navigate · A Select · B Back · LB/RB Change page · Menu Guide</small></span>
  <button type="button" class="gh-controller-dismiss" aria-label="Dismiss controller notification" title="Dismiss">×</button>
</div>
"""
        boot_js = r"""

function showXboxStartup() {
  const boot = $('#xbox-loading'), login = $('#xbox-signin'), app = $('#app');
  if (!boot || !login || !app) return;
  applyWindowsAccount(GAMEHUB_WINDOWS_ACCOUNT);
  app.classList.add('xbox-app-locked');
  const t0 = performance.now();
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const duration = reducedMotion ? 900 : 3400;
  const loader = boot.querySelector('.xb-loader');
  const liveStatus = $('#gh-status-live');
  let done = false;
  let timer = 0, progressFrame = 0;
  const cleanup = () => {
    window.removeEventListener('keydown', skip);
    boot.removeEventListener('pointerdown', skip);
    window.clearTimeout(timer);
    window.cancelAnimationFrame(progressFrame);
  };
  const finish = () => {
    if (done) return;
    done = true;
    cleanup();
    boot.style.setProperty('--gh-pct', '100');
    if (loader) loader.setAttribute('aria-valuenow', '100');
    if (liveStatus) liveStatus.textContent = 'Game Hub is ready';
    boot.classList.add('closing');
    window.setTimeout(() => {
      boot.hidden = true;
      login.hidden = false;
      login.setAttribute('aria-hidden', 'false');
      requestAnimationFrame(() => login.classList.add('on'));
      const button = login.querySelector('[data-act="localSignIn"]');
      if (button) button.focus({ preventScroll: true });
    }, 380);
  };
  const updateProgress = now => {
    if (done) return;
    const ratio = Math.min(1, (now - t0) / duration);
    const value = Math.round(100 * (1 - Math.pow(1 - ratio, 2)));
    boot.style.setProperty('--gh-pct', String(value));
    if (loader) loader.setAttribute('aria-valuenow', String(value));
    if (liveStatus) {
      liveStatus.textContent = ratio < .3 ? 'Starting Game Hub' :
        ratio < .72 ? 'Loading your collection' : 'Preparing your dashboard';
    }
    if (ratio < 1) progressFrame = window.requestAnimationFrame(updateProgress);
  };
  const skip = () => { if (performance.now() - t0 > (reducedMotion ? 200 : 700)) finish(); };
  timer = window.setTimeout(finish, duration);
  window.addEventListener('keydown', skip);
  boot.addEventListener('pointerdown', skip);
  progressFrame = window.requestAnimationFrame(updateProgress);
}
"""
    else:
        boot_markup = BOOT_MARKUP_CORE + r"""      <svg class="xb-mark" viewBox="0 0 40 40" aria-hidden="true"><circle cx="20" cy="20" r="17"/><path d="M10.8 10.2c3.2-.7 6.2 1 9.2 3.3 3-2.3 6-4 9.2-3.3M11 28c2.6-4.1 5.7-7.3 9-10 3.3 2.7 6.4 5.9 9 10"/></svg>
    </div>
    <div class="xb-wordmark">GAME HUB</div>
    <div class="gh-tag">Your games. One place.</div>
    <div class="xb-loader" aria-hidden="true"><i></i></div>
    <div class="gh-meta">
      <p class="xb-status"><span>Starting up</span><span>Finding your games</span><span>Almost ready</span></p>
      <div class="xb-pct" aria-hidden="true"></div>
    </div>
  </div>
  <div class="xb-boot-foot">Press <kbd>any key</kbd> to skip</div>
</div>
<div id="xbox-signin" hidden aria-hidden="true">
  <div class="xb-login-panel">
    <svg class="xb-mark" viewBox="0 0 40 40" aria-hidden="true"><circle cx="20" cy="20" r="17"/><path d="M10.8 10.2c3.2-.7 6.2 1 9.2 3.3 3-2.3 6-4 9.2-3.3M11 28c2.6-4.1 5.7-7.3 9-10 3.3 2.7 6.4 5.9 9 10"/></svg>
    <div class="xb-login-overline">GAME HUB ACCOUNT</div>
    <h1>Welcome back</h1>
    <p class="xb-login-desc">Create your local account or sign in to continue.</p>
    <div class="xb-profile-card">
      <span id="xb-login-avatar" class="xb-avatar">GH</span>
      <span class="xb-profile-copy"><b id="xb-login-name">Game Hub player</b><small id="xb-login-provider">Local account · This PC</small></span>
      <span class="xb-profile-check" aria-hidden="true">✓</span>
    </div>
    <div id="xb-account-form" class="xb-account-form">
      <label for="xb-account-username">Username</label>
      <input id="xb-account-username" type="text" maxlength="32" autocomplete="username" spellcheck="false" placeholder="Choose a username">
      <label for="xb-account-password">Password</label>
      <input id="xb-account-password" type="password" maxlength="128" autocomplete="current-password" placeholder="At least 8 characters">
      <div id="xb-account-confirm-wrap" hidden>
        <label for="xb-account-confirm">Confirm password</label>
        <input id="xb-account-confirm" type="password" maxlength="128" autocomplete="new-password" placeholder="Enter it again">
      </div>
      <button id="xb-account-submit" class="btn primary xb-continue" data-act="accountSubmit">Create Game Hub account</button>
      <button id="xb-account-mode" class="xb-account-mode" data-act="accountMode">Already have an account? Sign in</button>
      <p id="xb-account-error" class="xb-account-error" role="status" aria-live="polite"></p>
    </div>
    <div id="xb-account-active" class="xb-account-active" hidden>
      <p id="xb-account-welcome">Signed in to this PC.</p>
      <button class="btn primary xb-continue" data-act="localSignIn">Continue to Game Hub</button>
      <button class="xb-account-mode" data-act="accountLogout">Sign out</button>
    </div>
    <p id="xb-login-note" class="xb-login-note">One account, stored on this PC. It does not connect to Xbox Live.</p>
  </div>
</div>
"""
        boot_js = r"""

function showXboxStartup() {
  const boot = $('#xbox-loading'), login = $('#xbox-signin'), app = $('#app');
  if (!boot || !login || !app) return;
  app.classList.add('xbox-app-locked');
  const t0 = performance.now();
  let done = false;
  const finish = () => {
    if (done) return;
    done = true;
    boot.classList.add('closing');
    window.setTimeout(() => {
      boot.hidden = true;
      login.hidden = false;
      login.setAttribute('aria-hidden', 'false');
      requestAnimationFrame(() => login.classList.add('on'));
      const button = login.querySelector('[data-act="localSignIn"]');
      if (button) button.focus({ preventScroll: true });
    }, 380);
  };
  window.setTimeout(finish, 3400);
  const skip = () => { if (performance.now() - t0 > 700) finish(); };
  window.addEventListener('keydown', skip);
  boot.addEventListener('pointerdown', skip);
}
"""

    # Skip loading screen - don't add boot markup to INDEX_HTML
    # gamehub.INDEX_HTML += boot_markup
    # gamehub.STYLE_CSS += BOOT_CORE_CSS
    # if windows_profile:
    #     gamehub.STYLE_CSS += r"""
    # 
    # /* EXE boot loader bar (driven from JS --gh-pct) */
    # #xbox-loading .xb-loader i { position:absolute; inset:0 auto 0 0; width:calc(var(--gh-pct) * 1%); border-radius:2px; background:linear-gradient(90deg,#3f9a0a,var(--accent,#9bf00b)); box-shadow:0 0 14px rgba(155,240,11,.7); transition:width .08s linear; }
    # #xbox-loading .xb-pct::after { content:counter(gh-pct) "%"; counter-reset:gh-pct var(--gh-pct); }
    # """
    # else:
    #     gamehub.STYLE_CSS += r"""
    # 
    # /* Desktop boot loader bar (pure CSS fill) */
    # #xbox-loading .xb-loader i { position:absolute; inset:0 auto 0 0; width:0; border-radius:2px; background:linear-gradient(90deg,#3f9a0a,var(--accent,#9bf00b)); box-shadow:0 0 14px rgba(155,240,11,.7); animation:gh-fill 2.4s cubic-bezier(.35,.55,.25,1) .9s forwards; }
    # #xbox-loading .xb-pct::after { content:counter(gh-pct) "%"; counter-reset:gh-pct var(--gh-pct); animation:gh-count 2.4s cubic-bezier(.35,.55,.25,1) .9s forwards; }
    # @keyframes gh-fill { to { width:100%; } }
    # @keyframes gh-count { to { --gh-pct:100; } }
    # """
    # Add a minimal startup that shows the app immediately (no loading screen elements in HTML)
    gamehub.APP_JS += r"""

function showXboxStartup() {
  const app = $('#app');
  if (app) {
    app.classList.remove('xbox-app-locked');
  }
  // Loading screen elements (#xbox-loading, #xbox-signin) don't exist in HTML,
  // so we just ensure the app is visible and unlocked.
}
function continueXboxProfile() {
  const login = $('#xbox-signin'), app = $('#app');
  if (!login || !app) return;
  login.classList.remove('on');
  login.setAttribute('aria-hidden', 'true');
  window.setTimeout(() => {
    login.hidden = true;
    app.classList.remove('xbox-app-locked');
  }, 260);
}
function showXboxProfile() {
  const login = $('#xbox-signin'), app = $('#app');
  if (!login || !app) return;
  app.classList.add('xbox-app-locked');
  login.hidden = false;
  login.setAttribute('aria-hidden', 'false');
  requestAnimationFrame(() => login.classList.add('on'));
  const button = login.querySelector('[data-act="localSignIn"]');
  if (button) button.focus({ preventScroll: true });
}
"""
    # Sign-in CSS (shared by both variants) and the shared action wiring.
    gamehub.STYLE_CSS += r"""

/* Startup and single-profile welcome screens. */
#xbox-loading, #xbox-signin { position:fixed; inset:0; z-index:10000; display:grid; place-items:center; color:#f5f5f5; }
#xbox-loading[hidden], #xbox-signin[hidden] { display:none !important; }
#xbox-loading { background:radial-gradient(ellipse at 50% 45%,rgba(16,124,16,.16),transparent 44%),#060706; opacity:1; transition:opacity .38s ease; }
#xbox-loading.closing { opacity:0; pointer-events:none; }
.xb-splash { display:flex; flex-direction:column; align-items:center; gap:16px; animation:xb-enter .45s ease both; }
.xb-mark { width:64px; height:64px; fill:none; stroke:#f4f4f4; stroke-width:2.3; stroke-linecap:round; stroke-linejoin:round; filter:drop-shadow(0 0 24px rgba(16,124,16,.42)); }
.xb-wordmark { margin-top:2px; color:#f5f5f5; font:700 20px/1 var(--body); letter-spacing:.2em; }
.xb-loader { position:relative; width:172px; height:3px; margin-top:13px; overflow:hidden; border-radius:2px; background:#262626; }
.xb-loader i { position:absolute; inset:0 auto 0 -45%; width:44%; border-radius:2px; background:#107c10; animation:xb-load 1.1s ease-in-out infinite; }
.xb-splash p { margin:0; color:#999; font:400 12px/1.4 var(--body); letter-spacing:.02em; }
#xbox-signin { opacity:0; background:radial-gradient(ellipse at 50% 24%,rgba(16,124,16,.17),transparent 40%),rgba(5,6,5,.97); transition:opacity .28s ease; }
#xbox-signin.on { opacity:1; }
.xb-login-panel { width:min(420px,calc(100vw - 36px)); padding:38px 36px 30px; border:1px solid rgba(255,255,255,.10); border-radius:10px; background:#151615; box-shadow:0 28px 90px rgba(0,0,0,.52); text-align:center; animation:xb-enter .32s ease both; }
.xb-login-panel .xb-mark { width:44px; height:44px; margin-bottom:16px; stroke:var(--accent); }
.xb-login-overline { color:var(--accent); font:700 10px/1.2 var(--body); letter-spacing:.16em; }
.xb-login-panel h1 { margin:9px 0 6px; color:#f4f4f4; font:600 27px/1.15 var(--body); letter-spacing:-.025em; }
.xb-login-desc { margin:0 0 22px; color:#aaa; font:400 13px/1.45 var(--body); }
.xb-profile-card { display:flex; align-items:center; gap:12px; padding:13px; border:1px solid rgba(255,255,255,.13); border-radius:7px; background:#202120; text-align:left; }
.xb-avatar { display:grid; width:42px; height:42px; flex:none; place-items:center; border-radius:50%; color:#111; background:var(--accent); font:700 13px/1 var(--body); }
.xb-profile-copy { display:flex; flex:1; flex-direction:column; min-width:0; gap:5px; }
.xb-profile-copy b { color:#f1f1f1; font:600 13px/1.2 var(--body); }
.xb-profile-copy small { color:#999; font:400 11px/1.2 var(--body); }
.xb-profile-check { color:var(--accent); font:700 18px/1 var(--body); }
.xb-continue { width:100%; height:42px; margin-top:14px; border-radius:6px; font:600 13px/1 var(--body); }
.xb-login-note { margin:16px 0 0; color:#858585; font:400 10px/1.4 var(--body); }
.xbox-app-locked { filter:blur(2px) brightness(.38); pointer-events:none; user-select:none; transform:scale(.995); }
@keyframes xb-load { 0%{left:-45%} 100%{left:102%} }
@keyframes xb-enter { from{opacity:0;transform:translateY(8px)} to{opacity:1;transform:translateY(0)} }
@media (prefers-reduced-motion:reduce) { .xb-loader i { animation-duration:2.2s; } #xbox-loading, #xbox-signin { transition:none; } }
"""

    # Profile button next to the clock.
    profile_marker = '<div id="clock"></div>'
    profile_button = '<div id="clock"></div><button id="xbox-profile-btn" class="xbox-profile-button" data-act="showProfile" title="Player 1 profile" aria-label="Open Player 1 local profile"><span class="xb-avatar-mini">P1</span><i class="xb-online-dot" aria-hidden="true"></i></button>'
    if gamehub.INDEX_HTML.count(profile_marker) != 1:
        raise RuntimeError("Could not locate the profile button slot")
    gamehub.INDEX_HTML = gamehub.INDEX_HTML.replace(profile_marker, profile_button, 1)



def apply_dashboard(gamehub, patch_js_once) -> None:
    """Immersive Xbox home dashboard: markup hooks, JS, and its stylesheet."""
    patch_js_once("ACT.surprise = () => surprisePick();", "ACT.surprise = () => surprisePick();\nACT.localSignIn = () => continueXboxProfile();", "local Xbox profile action")
    patch_js_once("ACT.localSignIn = () => continueXboxProfile();", "ACT.localSignIn = () => continueXboxProfile();\nACT.showProfile = () => showXboxProfile();", "Windows profile actions")
    patch_js_once("function init() {\n  $('#search-ic').innerHTML = I('search', 18);", "function init() {\n  showXboxStartup();\n  $('#search-ic').innerHTML = I('search', 18);", "Xbox startup screen")
    patch_js_once("function init() {\n  showXboxStartup();", "function init() {\n  showXboxStartup();\n  setupXboxDashboard();", "immersive dashboard setup")
    patch_js_once("  $('#ptitle').textContent = TITLES[U.page];", "  $('#ptitle').textContent = TITLES[U.page];\n  renderXboxSidebar();", "live recent games sidebar")
    patch_js_once("  $('#ptitle').textContent = TITLES[U.page];\n  renderXboxSidebar();", "  $('#ptitle').textContent = TITLES[U.page];\n  updateXboxDashboardNav();\n  renderXboxSidebar();", "dashboard nav state")
    gamehub.APP_JS += r"""

/* Immersive Xbox-style home dashboard. */
function setupXboxDashboard() {
  const top = $('#top');
  if (!top) return;
  if (!$('#xbox-profile-summary')) {
    const profile = document.createElement('button');
    profile.id = 'xbox-profile-summary'; profile.className = 'xbox-profile-summary'; profile.type = 'button';
    profile.dataset.act = 'showProfile'; profile.setAttribute('aria-label', 'Open Player 1 local profile');
    profile.innerHTML = '<span class="xbox-profile-avatar">P1</span><span class="xbox-profile-copy"><b>Player 1</b><small>LOCAL PROFILE</small></span>';
    top.appendChild(profile);
  }
  if (!$('#xbox-topnav')) {
    const nav = document.createElement('nav');
    nav.id = 'xbox-topnav'; nav.className = 'xbox-topnav'; nav.setAttribute('aria-label', 'Game Hub navigation');
    const pages = [['home','home','Home'],['library','grid','Library'],['queue','queue','Play Queue'],['apps','apps','Apps'],['system','pulse','System'],['settings','sliders','Settings']];
    nav.innerHTML = pages.map(([page, icon, label]) => '<button class="xbox-nav-button" type="button" data-act="nav" data-v="' + page + '" title="' + label + '" aria-label="' + label + '">' + I(icon, 21) + '</button>').join('') +
      '<button class="xbox-nav-button xbox-search-button" type="button" data-act="homeSearch" title="Search games" aria-label="Search games">' + I('search', 21) + '</button>';
    top.appendChild(nav);
  }
  updateXboxDashboardNav();
}
function updateXboxDashboardNav() {
  const isHome = U.page === 'home';
  document.body.classList.add('xbox-shell');
  document.body.classList.toggle('xbox-home', isHome);
  $$('#xbox-topnav .xbox-nav-button[data-v]').forEach(button => {
    const active = button.dataset.v === U.page;
    button.classList.toggle('active', active);
    if (active) button.setAttribute('aria-current', 'page'); else button.removeAttribute('aria-current');
  });
  if (!isHome && $('#top')) $('#top').classList.remove('xbox-search-open');
}
ACT.homeSearch = () => {
  const top = $('#top'); if (!top) return;
  top.classList.toggle('xbox-search-open');
  if (top.classList.contains('xbox-search-open')) $('#q').focus({ preventScroll: true }); else $('#q').blur();
};
document.addEventListener('keydown', e => {
  if (e.key === 'Escape' && $('#top')?.classList.contains('xbox-search-open')) { $('#top').classList.remove('xbox-search-open'); $('#q').blur(); }
});
function pageHome() {
  const gs = shown();
  if (!gs.length) return '<div class="page xbox-dashboard xbox-dashboard-empty">' + emptyState() + '</div>';
  const [f, label] = featured(gs);
  const live = S.playing && S.playing.id === f.id;
  const ordered = [f, ...gs.filter(g => g.id !== f.id).sort((a,b) => b.last - a.last || b.added - a.added)];
  const backdrop = ordered.find(g => g.art && Array.isArray(g.art.hero) && g.art.hero.length) || f;
  const slot = (g, kind = 'cover', coll = 'game', hero = false) =>
    '<span class="art-slot" data-id="' + esc(g.id) + '" data-slot="' + kind + '"' + (coll === 'app' ? ' data-coll="app"' : '') + (hero ? ' data-hero="1"' : '') + '></span>';
  const strip = ordered.slice(1, 10).map(g =>
    '<button class="xbox-game-card" type="button" data-act="open" data-id="' + esc(g.id) + '" data-ctx="game" aria-label="Open ' + esc(g.name) + '">' +
      slot(g) + '<span class="xbox-game-card-shade"></span><span class="xbox-game-card-name">' + esc(g.name) + '</span></button>'
  ).join('');
  const mosaic = ordered.slice(0, 4).map(g => '<span class="xbox-mosaic-cell">' + slot(g) + '</span>').join('');
  const firstApp = S.apps.find(a => !a.hidden);
  const appArt = firstApp ? slot(firstApp, 'cover', 'app') : '<span class="xbox-app-promo-icon">' + I('apps', 48) + '</span>';
  return '<div class="page xbox-dashboard">' +
    '<div class="xbox-dashboard-backdrop-seed" aria-hidden="true">' + slot(backdrop, 'hero', 'game', true) + '</div>' +
    '<div class="xbox-dashboard-content">' +
      '<section class="xbox-game-shelf" aria-label="Your games">' +
        '<div class="xbox-selected-wrap"><button class="xbox-selected-game" type="button" data-act="open" data-id="' + esc(f.id) + '" data-ctx="game" aria-label="Open ' + esc(f.name) + '">' +
          slot(f) + '<span class="xbox-selected-shade"></span><span class="xbox-selected-tag">' + esc(label) + '</span><span class="xbox-selected-name">' + esc(f.name) + '</span></button>' +
          '<button class="xbox-selected-play" type="button" data-act="play" data-id="' + esc(f.id) + '" aria-label="Play ' + esc(f.name) + '">' + I('play', 19) + '<span>Play</span></button></div>' +
        '<div class="xbox-game-strip">' + (strip || '<div class="xbox-no-more-games">Your other games will appear here.</div>') + '</div>' +
      '</section>' +
      '<section class="xbox-promo-grid" aria-label="Discover Game Hub">' +
        '<button class="xbox-promo xbox-promo-library" type="button" data-act="nav" data-v="library" aria-label="Browse your games"><span class="xbox-promo-mosaic">' + mosaic + '</span><span class="xbox-promo-overlay"></span><span class="xbox-promo-label"><small>' + gs.length + ' GAMES IN YOUR LIBRARY</small><b>Browse your games</b></span></button>' +
        '<button class="xbox-promo xbox-promo-settings" type="button" data-act="nav" data-v="settings" aria-label="Customize your Home in Settings"><span class="xbox-customize-scene"><i></i><i></i><i></i><span>' + I('sliders', 40) + '</span></span><span class="xbox-promo-overlay"></span><span class="xbox-promo-label"><small>MAKE IT YOURS</small><b>Customize your Home</b></span></button>' +
        '<button class="xbox-promo xbox-promo-featured" type="button" data-act="play" data-id="' + esc(f.id) + '" aria-label="Play ' + esc(f.name) + '"><span class="xbox-promo-art">' + slot(f, 'hero') + '</span><span class="xbox-promo-overlay"></span><span class="xbox-promo-label"><small>' + (live ? 'NOW PLAYING' : 'CONTINUE PLAYING') + '</small><b>' + esc(f.name) + '</b></span></button>' +
        '<button class="xbox-promo xbox-promo-apps" type="button" data-act="nav" data-v="apps" aria-label="Open your apps and launchers"><span class="xbox-app-promo-art">' + appArt + '</span><span class="xbox-promo-overlay"></span><span class="xbox-promo-label"><small>READY TO LAUNCH</small><b>Apps &amp; launchers</b></span></button>' +
      '</section>' +
    '</div>' +
  '</div>';
}
"""

    gamehub.STYLE_CSS += r"""

/* Profile shortcut and focused home widgets. */
.xbox-profile-button { display:grid; width:32px; height:32px; flex:none; place-items:center; padding:0; border:1px solid rgba(255,255,255,.12); border-radius:50%; background:#252525; color:#f5f5f5; }
.xbox-profile-button:hover, .xbox-profile-button:focus-visible { border-color:var(--accent); background:#303030; }
.xb-avatar-mini { display:grid; width:25px; height:25px; place-items:center; border-radius:50%; color:#111; background:var(--accent); font:700 9px/1 var(--body); }
.home-side .qgrid { grid-template-columns:repeat(4,minmax(0,1fr)); gap:9px 6px; }
.home-side .qt { gap:5px; }
.home-side .qt-art { width:44px; height:44px; border-radius:7px; }
.home-side .qt-name { max-width:100%; color:#cfcfcf; font:500 10px/1.2 var(--body); }
.xbox-queue-card { display:flex; min-height:146px; flex-direction:column; gap:5px; }
.xbox-queue-card h3 { display:flex; align-items:center; justify-content:space-between; margin:0 0 4px; color:#f0f0f0; font:600 14px/1.2 var(--body); letter-spacing:0; text-transform:none; }
.xbox-queue-empty { display:flex; flex:1; align-items:center; justify-content:space-between; gap:10px; padding:5px 2px; }
.xbox-queue-empty p { margin:0; color:#aaa; font:400 11px/1.35 var(--body); }
.xbox-queue-item { display:flex; align-items:center; gap:10px; min-width:0; padding:5px; border:0; border-radius:6px; background:transparent; color:#eee; text-align:left; }
.xbox-queue-item:hover, .xbox-queue-item:focus-visible { background:#252525; }
.xbox-queue-thumb { position:relative; width:36px; height:36px; flex:none; overflow:hidden; border-radius:5px; background:#252525; }
.xbox-queue-thumb .art { position:absolute; inset:0; width:100%; height:100%; aspect-ratio:1; border:0; border-radius:0; box-shadow:none; }
.xbox-queue-thumb .art .icon { width:100%; height:100%; padding:1px; border:0; border-radius:0; object-fit:cover; box-shadow:none; }
.xbox-queue-thumb .fallback-name, .xbox-queue-thumb .badge { display:none !important; }
.xbox-queue-copy { display:flex; flex-direction:column; min-width:0; gap:3px; }
.xbox-queue-copy b { overflow:hidden; color:#eee; font:600 11px/1.2 var(--body); text-overflow:ellipsis; white-space:nowrap; }
.xbox-queue-copy small { color:#929292; font:400 9px/1.2 var(--body); }
.xbox-queue-foot { margin-top:auto; padding-top:7px; border-top:1px solid rgba(255,255,255,.07); color:#888; font:400 9px/1.2 var(--body); }
@media (max-width:1100px) { .xbox-queue-card { min-height:116px; } }

/* Final home polish. */
.xbox-profile-button { position:relative; display:grid; width:34px; height:34px; flex:none; place-items:center; padding:0; border:1px solid rgba(255,255,255,.16); border-radius:50%; background:#242424; color:#f5f5f5; cursor:pointer; transition:transform .16s ease,border-color .16s ease,background .16s ease; }
.xbox-profile-button:hover, .xbox-profile-button:focus-visible { transform:translateY(-1px); border-color:var(--accent); background:#303030; }
.xb-online-dot { position:absolute; right:-1px; bottom:-1px; width:9px; height:9px; border:2px solid #101010; border-radius:50%; background:var(--accent); }
.search { border:1px solid rgba(255,255,255,.10); transition:border-color .16s ease,box-shadow .16s ease,background .16s ease; }
.search:focus-within { border-color:rgba(var(--accent-rgb),.62); box-shadow:0 0 0 2px rgba(var(--accent-rgb),.16); }
.btn, .pill-btn, .link, .rail-btn { transition:transform .16s ease,background .16s ease,border-color .16s ease,color .16s ease,box-shadow .16s ease; }
.xbox-queue-card { position:relative; min-height:164px; overflow:hidden; gap:7px; border-radius:10px; background:radial-gradient(ellipse at 100% 0%,rgba(var(--accent-rgb),.075),transparent 43%),linear-gradient(145deg,#1c1c1c,#171717); }
.xbox-queue-card::before { position:absolute; top:0; left:14px; right:14px; height:1px; content:""; background:linear-gradient(90deg,rgba(var(--accent-rgb),.6),transparent 78%); }
.xbox-queue-card h3 { position:relative; }
.xbox-queue-empty { display:grid; flex:1; grid-template-columns:32px minmax(0,1fr) auto; align-content:center; align-items:center; gap:7px 9px; padding:8px 2px; }
.xbox-queue-empty-icon { display:grid; width:32px; height:32px; grid-row:1 / span 2; place-items:center; border:1px solid rgba(var(--accent-rgb),.22); border-radius:8px; background:rgba(var(--accent-rgb),.10); color:var(--accent); }
.xbox-queue-empty-copy { display:flex; min-width:0; flex-direction:column; gap:4px; }
.xbox-queue-empty-copy b { color:#f2f2f2; font:600 11px/1.2 var(--body); }
.xbox-queue-empty-copy p { margin:0; color:#a3a3a3; font:400 10px/1.35 var(--body); }
.xbox-queue-browse { grid-column:3; grid-row:1 / span 2; min-height:31px; height:31px; padding:0 10px; border:1px solid rgba(255,255,255,.13); border-radius:6px; background:#242424; color:#eee; font-size:10px; white-space:nowrap; }
.xbox-queue-browse:hover { border-color:var(--accent); background:#2a2a2a; color:#fff; }
.xbox-queue-item { min-height:48px; }
.home-side .card, .home-info .card { transition:transform .18s ease,border-color .18s ease,background .18s ease; }
.home-side .card:hover, .home-info .card:hover { transform:translateY(-2px); border-color:rgba(255,255,255,.14); }
@media (max-width:560px) {
  .xbox-queue-empty { grid-template-columns:32px minmax(0,1fr); }
  .xbox-queue-empty-icon { grid-row:1 / span 1; }
  .xbox-queue-browse { grid-column:2; grid-row:2; justify-self:start; }
}
@media (prefers-reduced-motion:reduce) {
  .xbox-profile-button, .search, .btn, .pill-btn, .link, .rail-btn, .home-side .card, .home-info .card { transition:none; }
}
"""

    patch_js_once("if (U.page !== 'home') setBg(null);", "/* Keep the Xbox artwork backdrop on every page. */", "shared page backdrop")
    patch_js_once("ic.onload = () => { wrap.appendChild(ic); wrap.classList.add('has-icon'); };", "ic.onload = () => { wrap.appendChild(ic); wrap.classList.add('has-icon'); wrap.dispatchEvent(new CustomEvent('art', { detail: ic.src })); };", "cover artwork backdrop fallback")

    gamehub.STYLE_CSS += r"""

/* Reference-matched immersive dashboard: full-bleed art, centered icon nav, game shelf and feature cards. */
:root { --xbox-green:#9bf00b; }
body.xbox-home { --accent:#9bf00b; --accent-rgb:155,240,11; --accent-ink:#101800; background:#03070a; overflow:hidden; }
body.xbox-home #bg { opacity:1; }
body.xbox-home #bgart { inset:-1%; filter:brightness(.44) saturate(.88) contrast(1.05); transform:scale(1.015); }
body.xbox-home #bg .smoke { opacity:.035; }
body.xbox-home #bg::after { position:absolute; inset:0; z-index:1; content:""; pointer-events:none; background:linear-gradient(180deg,rgba(2,5,8,.56),rgba(2,5,8,.08) 30%,rgba(2,5,8,.20) 56%,rgba(2,5,8,.84)),linear-gradient(90deg,rgba(2,5,8,.38),transparent 48%,rgba(2,5,8,.12)); }
body.xbox-home #app { grid-template-columns:minmax(0,1fr); background:transparent; }
body.xbox-home #rail { display:none; }
body.xbox-home #main { height:100vh; min-width:0; background:transparent; }
body.xbox-home #top { position:relative; z-index:3; display:grid; flex:none; grid-template-columns:minmax(220px,1fr) auto minmax(220px,1fr); grid-template-areas:"profile nav status"; align-items:center; gap:20px; min-height:86px; padding:12px clamp(24px,5.4vw,104px) 8px; border:0; background:linear-gradient(180deg,rgba(2,5,8,.46),rgba(2,5,8,0)); backdrop-filter:none; }
body.xbox-home #top .crumbs, body.xbox-home #top .search { display:none; }
body.xbox-home #xbox-profile-summary { grid-area:profile; justify-self:start; }
body.xbox-home #xbox-topnav { grid-area:nav; justify-self:center; }
body.xbox-home #top .top-right { grid-area:status; min-width:0; justify-self:end; gap:12px; }
body.xbox-home #top #xbox-profile-btn { display:none; }
.xbox-profile-summary, .xbox-topnav { display:none; }
body.xbox-home #xbox-profile-summary, body.xbox-home #xbox-topnav { display:flex; }
.xbox-profile-summary { align-items:center; gap:12px; padding:4px; border:0; border-radius:999px; background:transparent; color:#fff; text-align:left; cursor:pointer; }
.xbox-profile-summary:hover .xbox-profile-avatar, .xbox-profile-summary:focus-visible .xbox-profile-avatar { border-color:var(--xbox-green); box-shadow:0 0 0 3px rgba(155,240,11,.20); }
.xbox-profile-avatar { display:grid; width:50px; height:50px; flex:none; place-items:center; border:2px solid rgba(255,255,255,.25); border-radius:50%; background:linear-gradient(145deg,#73d830,#298d26); color:#0a1607; font:800 13px/1 var(--body); box-shadow:0 3px 18px rgba(0,0,0,.28); transition:border-color .16s ease,box-shadow .16s ease; }
.xbox-profile-copy { display:flex; flex-direction:column; gap:4px; }
.xbox-profile-copy b { color:#fff; font:600 15px/1.1 var(--body); letter-spacing:.01em; }
.xbox-profile-copy small { color:rgba(255,255,255,.72); font:500 10px/1.1 var(--body); letter-spacing:.12em; }
.xbox-topnav { align-items:center; gap:clamp(7px,1.3vw,18px); }
.xbox-nav-button { position:relative; display:grid; width:46px; height:46px; flex:none; place-items:center; padding:0; border:1px solid transparent; border-radius:50%; background:rgba(0,0,0,.25); color:rgba(255,255,255,.92); cursor:pointer; transition:background .16s ease,border-color .16s ease,transform .16s ease,color .16s ease; }
.xbox-nav-button svg { width:22px; height:22px; }
.xbox-nav-button:hover, .xbox-nav-button:focus-visible { transform:translateY(-1px); border-color:rgba(255,255,255,.26); background:rgba(0,0,0,.58); color:#fff; }
.xbox-nav-button.active { border-color:rgba(155,240,11,.38); background:rgba(155,240,11,.12); color:var(--xbox-green); box-shadow:0 0 24px rgba(155,240,11,.10); }
.xbox-nav-button.active::after { position:absolute; right:7px; top:7px; width:6px; height:6px; border-radius:50%; background:var(--xbox-green); content:""; }
.xbox-search-button { margin-left:2px; }
body.xbox-home #top .top-right .pill-btn { width:42px; height:42px; min-height:42px; padding:0; border:1px solid rgba(255,255,255,.11); border-radius:50%; background:rgba(0,0,0,.24); color:#fff; }
body.xbox-home #top .top-right .pill-btn:hover { border-color:rgba(155,240,11,.45); background:rgba(0,0,0,.54); }
body.xbox-home #scan-txt { display:none; }
body.xbox-home #clock { min-width:auto; padding:7px 0 7px 4px; border:0; background:transparent; color:#fff; font:500 15px/1 var(--body); letter-spacing:.02em; }
"""



def apply_guide(gamehub, patch_js_once) -> None:
    """Xbox Guide overlay: keyboard wiring, panel markup and styles."""
    patch_js_once("function back() {\n  if ($('#modal').classList.contains('open')) closeModal();", "function back() {\n  if ($('#xbox-guide') && !$('#xbox-guide').hidden) { closeXboxGuide(); return; }\n  if ($('#modal').classList.contains('open')) closeModal();", "Escape closes Guide first")
    patch_js_once("const P = {", """const P = {
  users: '<path d=\"M16 21v-1.5a4.5 4.5 0 0 0-4.5-4.5h-3A4.5 4.5 0 0 0 4 19.5V21\"/><circle cx=\"10\" cy=\"7.5\" r=\"4\"/><path d=\"M16 11a4 4 0 1 0 0-7M18 15h1a4 4 0 0 1 4 4v2\"/>' ,""", "friends icon")
    patch_js_once("const TITLES = { home: 'Home', library: 'Library', queue: 'Play Queue', apps: 'Apps', system: 'System', settings: 'Settings' };", "const TITLES = { home: 'Home', library: 'Library', queue: 'Play Queue', friends: 'Friends & Accounts', apps: 'Apps', system: 'System', settings: 'Settings' };", "friends page title")
    patch_js_once("const NAV = [['home', 'home'], ['library', 'grid'], ['queue', 'queue'], ['apps', 'apps'], ['system', 'pulse'], ['settings', 'sliders']];", "const NAV = [['home', 'home'], ['library', 'grid'], ['queue', 'queue'], ['friends', 'users'], ['apps', 'apps'], ['system', 'pulse'], ['settings', 'sliders']];", "friends navigation")
    patch_js_once("const PAGES = { home: pageHome, library: pageLibrary, queue: pageQueue, apps: pageApps, system: pageSystem, settings: pageSettings };", "const PAGES = { home: pageHome, library: pageLibrary, queue: pageQueue, friends: pageFriendsAccounts, apps: pageApps, system: pageSystem, settings: pageSettings };", "friends page routing")
    patch_js_once("if (e.altKey && /^[1-6]$/.test(e.key)) { go(NAV[+e.key - 1][0]); return; }", "if (e.altKey && /^[1-7]$/.test(e.key)) { go(NAV[+e.key - 1][0]); return; }", "friends keyboard shortcut")
    patch_js_once("  if (!isHome && $('#top')) $('#top').classList.remove('xbox-search-open');", "  $('#xbox-guide-button')?.classList.toggle('active', U.page === 'friends');\n  if (!isHome && $('#top')) $('#top').classList.remove('xbox-search-open');", "friends active state")
    patch_js_once("  setupXboxDashboard();", "  setupXboxDashboard();\n  setupXboxGuide();", "Xbox Guide setup")
    gamehub.APP_JS += r"""

function setupXboxGuide() {
  const nav = $('#xbox-topnav');
  if (nav && !$('#xbox-guide-button')) {
    const button = document.createElement('button');
    button.id = 'xbox-guide-button';
    button.className = 'xbox-nav-button xbox-guide-button';
    button.type = 'button';
    button.title = 'Xbox Guide (G)';
    button.setAttribute('aria-label', 'Open Xbox Guide');
    button.setAttribute('aria-expanded', 'false');
    button.innerHTML = '<svg viewBox="0 0 40 40" aria-hidden="true"><circle cx="20" cy="20" r="16.5"/><path d="M10.8 10.5c3.2-.6 6.2 1.1 9.2 3.5 3-2.4 6-4.1 9.2-3.5M11 28.5c2.6-4.1 5.7-7.4 9-10.2 3.3 2.8 6.4 6.1 9 10.2"/></svg>';
    nav.insertBefore(button, nav.firstChild);
    button.addEventListener('click', event => {
      event.preventDefault();
      if ($('#xbox-guide')?.hidden) openXboxGuide(); else closeXboxGuide();
    });
  }
  if (!$('#xbox-guide')) {
    const guide = document.createElement('div');
    guide.id = 'xbox-guide';
    guide.className = 'xbox-guide';
    guide.hidden = true;
    guide.setAttribute('aria-hidden', 'true');
    guide.innerHTML = `
      <button class="xbox-guide-scrim" type="button" data-act="closeGuide" aria-label="Close Xbox Guide"></button>
      <section class="xbox-guide-panel" role="dialog" aria-modal="true" aria-label="Xbox Guide">
        <header class="xbox-guide-header">
          <div class="xbox-guide-brand"><span class="xbox-guide-mark"><svg viewBox="0 0 40 40" aria-hidden="true"><circle cx="20" cy="20" r="16.5"/><path d="M10.8 10.5c3.2-.6 6.2 1.1 9.2 3.5 3-2.4 6-4.1 9.2-3.5M11 28.5c2.6-4.1 5.7-7.4 9-10.2 3.3 2.8 6.4 6.1 9 10.2"/></svg></span><span><b>Game Hub Guide</b><small>QUICK ACCESS</small></span></div>
          <button id="xbox-guide-close" class="xbox-guide-close" type="button" data-act="closeGuide" aria-label="Close Guide">×</button>
        </header>
        <div class="xbox-guide-profile"><span class="xbox-guide-avatar">P1</span><span><b>Player 1</b><small>Local profile · This PC</small></span><i>READY</i></div>
        <section class="xbox-guide-session" aria-live="polite"><small>SESSION STATUS</small><div id="xbox-guide-current"></div></section>
        <div class="xbox-guide-queue"><span class="xbox-guide-queue-icon">${I('queue', 17)}</span><span><b>Play Queue</b><small id="xbox-guide-queue-copy">Your saved games</small></span><button class="xbox-guide-queue-link" type="button" data-act="nav" data-v="queue" aria-label="Open Play Queue">${I('arrow', 16)}</button></div>
        <nav class="xbox-guide-shortcuts" aria-label="Quick navigation">
          <button type="button" data-act="nav" data-v="home">${I('home', 18)}<span>Home</span></button>
          <button type="button" data-act="nav" data-v="library">${I('grid', 18)}<span>Library</span></button>
          <button type="button" data-act="nav" data-v="apps">${I('apps', 18)}<span>Apps</span></button>
          <button type="button" data-act="nav" data-v="settings">${I('sliders', 18)}<span>Settings</span></button>
        </nav>
        <section class="xbox-guide-recents"><div class="xbox-guide-section-title"><b>Jump back in</b><button type="button" data-act="nav" data-v="library">See all</button></div><div id="xbox-guide-recent"></div></section>
        <footer class="xbox-guide-footer"><span><kbd>G</kbd> OPEN GUIDE</span><span><kbd>ESC</kbd> CLOSE</span></footer>
      </section>`;
    document.body.appendChild(guide);
    guide.addEventListener('click', event => {
      const action = event.target.closest('[data-act]');
      if (action && !['closeGuide', 'openGuide'].includes(action.dataset.act)) closeXboxGuide();
    }, true);
  }
}

function renderXboxGuide() {
  const guide = $('#xbox-guide');
  if (!guide) return;
  const current = S.playing ? (byId(S.playing.id) || S.playing) : null;
  const currentName = current && (current.name || current.title);
  $('#xbox-guide-current').innerHTML = currentName
    ? '<div class="xbox-guide-game-state"><span class="xbox-guide-live-dot"></span><span><b>' + esc(currentName) + '</b><small>Game session is active</small></span></div>'
    : '<div class="xbox-guide-game-state"><span class="xbox-guide-idle-icon">' + I('play', 16) + '</span><span><b>Nothing playing right now</b><small>Pick up where you left off below.</small></span></div>';
  const queued = Array.isArray(PLAY_QUEUE) ? PLAY_QUEUE.length : 0;
  $('#xbox-guide-queue-copy').textContent = queued ? queued + (queued === 1 ? ' game saved for later' : ' games saved for later') : 'Add games from your Library';
  let recent = S.games.filter(g => !g.hidden && !g.missing && g.last).sort((a, b) => b.last - a.last).slice(0, 4);
  if (!recent.length) recent = S.games.filter(g => !g.hidden && !g.missing).sort((a, b) => b.added - a.added).slice(0, 4);
  $('#xbox-guide-recent').innerHTML = recent.length ? recent.map(g =>
    '<button class="xbox-guide-recent-item" type="button" data-act="open" data-id="' + esc(g.id) + '" data-ctx="game"><span class="xbox-guide-recent-art"><span class="art-slot" data-id="' + esc(g.id) + '" data-slot="cover"></span></span><span><b>' + esc(g.name) + '</b><small>' + (g.last ? 'Played ' + esc(ago(g.last)) : 'Recently added') + '</small></span><span class="xbox-guide-recent-arrow">' + I('chevron', 15) + '</span></button>'
  ).join('') : '<p class="xbox-guide-no-games">Scan your PC to find games for your Library.</p>';
  hydrate($('#xbox-guide-recent'));
}

function openXboxGuide() {
  const guide = $('#xbox-guide');
  if (!guide) return;
  renderXboxGuide();
  guide.hidden = false;
  guide.setAttribute('aria-hidden', 'false');
  $('#xbox-guide-button')?.setAttribute('aria-expanded', 'true');
  requestAnimationFrame(() => {
    guide.classList.add('open');
    $('#xbox-guide-close')?.focus({ preventScroll: true });
  });
}

function closeXboxGuide() {
  const guide = $('#xbox-guide');
  if (!guide || guide.hidden) return;
  guide.classList.remove('open');
  guide.setAttribute('aria-hidden', 'true');
  $('#xbox-guide-button')?.setAttribute('aria-expanded', 'false');
  window.setTimeout(() => { if (!guide.classList.contains('open')) guide.hidden = true; }, 210);
  $('#xbox-guide-button')?.focus({ preventScroll: true });
}

ACT.openGuide = () => openXboxGuide();
ACT.closeGuide = () => closeXboxGuide();
document.addEventListener('keydown', event => {
  const guide = $('#xbox-guide');
  if (event.key === 'Escape' && guide && !guide.hidden) { event.preventDefault(); closeXboxGuide(); return; }
  const target = event.target;
  const editing = target && (target.isContentEditable || target.matches?.('input, textarea, select'));
  if (event.key.toLowerCase() === 'g' && !editing && !event.ctrlKey && !event.metaKey && !event.altKey && $('#xbox-signin')?.hidden) {
    event.preventDefault();
    if (guide && !guide.hidden) closeXboxGuide(); else openXboxGuide();
  }
});
"""
    patch_js_once("""          <button type=\"button\" data-act=\"nav\" data-v=\"settings\">${I('sliders', 18)}<span>Settings</span></button>""", """          <button type=\"button\" data-act=\"nav\" data-v=\"friends\">${I('users', 18)}<span>Friends</span></button>
          <button type=\"button\" data-act=\"nav\" data-v=\"settings\">${I('sliders', 18)}<span>Settings</span></button>""", "friends guide shortcut")

    gamehub.APP_JS += r"""

function tintXboxFallback(wrap) {
  if (!wrap || !wrap.classList.contains('fallback')) return;
  const game = byId(wrap.dataset.id);
  const label = String(game && game.name || wrap.dataset.id || 'Game').toLowerCase();
  let hash = 0;
  for (let i = 0; i < label.length; i++) hash = (hash * 31 + label.charCodeAt(i)) | 0;
  wrap.style.setProperty('--xbox-art-hue', String(Math.abs(hash) % 360));
}
function tintExistingXboxFallbacks() {
  $$('.art.fallback').forEach(tintXboxFallback);
}
const xboxFallbackObserver = new MutationObserver(records => {
  records.forEach(record => {
    if (record.type === 'attributes') tintXboxFallback(record.target);
    else record.addedNodes.forEach(node => {
      if (node.nodeType !== 1) return;
      if (node.matches?.('.art.fallback')) tintXboxFallback(node);
      node.querySelectorAll?.('.art.fallback').forEach(tintXboxFallback);
    });
  });
});
xboxFallbackObserver.observe(document.documentElement, { subtree:true, childList:true, attributes:true, attributeFilter:['class'] });
tintExistingXboxFallbacks();
"""

    gamehub.STYLE_CSS += r"""

/* Xbox Guide panel and quick actions. */
.xbox-guide-button { color:#fff; background:rgba(155,240,11,.10); border-color:rgba(155,240,11,.20); }
.xbox-guide-button svg { width:22px; height:22px; fill:none; stroke:currentColor; stroke-width:2; stroke-linecap:round; stroke-linejoin:round; }
.xbox-guide-button:hover, .xbox-guide-button[aria-expanded="true"] { color:var(--xbox-green); background:rgba(155,240,11,.18); border-color:rgba(155,240,11,.52); }
#xbox-guide { position:fixed; inset:0; z-index:10001; display:flex; color:#f5f7f5; }
#xbox-guide[hidden] { display:none !important; }
.xbox-guide-scrim { position:absolute; inset:0; width:100%; height:100%; border:0; background:rgba(0,0,0,.62); backdrop-filter:blur(5px); cursor:default; }
.xbox-guide-panel { position:relative; z-index:1; display:flex; width:min(390px,92vw); height:100%; flex-direction:column; gap:18px; padding:22px 20px 16px; overflow-x:hidden; overflow-y:auto; border-right:1px solid rgba(255,255,255,.14); background:linear-gradient(155deg,rgba(17,24,23,.99),rgba(7,12,14,.99)); box-shadow:24px 0 70px rgba(0,0,0,.42); transform:translateX(-102%); transition:transform .2s cubic-bezier(.2,.8,.2,1); }
#xbox-guide.open .xbox-guide-panel { transform:translateX(0); }
.xbox-guide-header, .xbox-guide-brand, .xbox-guide-profile, .xbox-guide-queue, .xbox-guide-game-state, .xbox-guide-section-title, .xbox-guide-recent-item { display:flex; align-items:center; }
.xbox-guide-header { justify-content:space-between; padding-bottom:2px; }
.xbox-guide-brand { gap:11px; }
.xbox-guide-mark { display:grid; width:38px; height:38px; place-items:center; border-radius:50%; background:var(--xbox-green); color:#102000; }
.xbox-guide-mark svg { width:28px; height:28px; fill:none; stroke:currentColor; stroke-width:2; stroke-linecap:round; stroke-linejoin:round; }
.xbox-guide-brand > span:last-child { display:flex; flex-direction:column; gap:4px; }
.xbox-guide-brand b { font:650 16px/1.1 var(--body); }
.xbox-guide-brand small, .xbox-guide-session > small { color:rgba(239,247,242,.55); font:700 9px/1 var(--body); letter-spacing:.15em; }
.xbox-guide-close { display:grid; width:34px; height:34px; place-items:center; border:1px solid rgba(255,255,255,.12); border-radius:50%; background:rgba(255,255,255,.04); color:#fff; font:400 22px/1 var(--body); cursor:pointer; }
.xbox-guide-close:hover { border-color:var(--xbox-green); color:var(--xbox-green); }
.xbox-guide-profile { gap:10px; padding:12px; border:1px solid rgba(255,255,255,.10); border-radius:11px; background:rgba(255,255,255,.045); }
.xbox-guide-avatar { display:grid; width:38px; height:38px; place-items:center; border-radius:50%; background:var(--xbox-green); color:#102000; font:800 11px/1 var(--body); }
.xbox-guide-profile > span:nth-child(2), .xbox-guide-queue > span:nth-child(2), .xbox-guide-game-state > span:last-child, .xbox-guide-recent-item > span:nth-child(2) { display:flex; min-width:0; flex:1; flex-direction:column; gap:4px; }
.xbox-guide-profile b, .xbox-guide-queue b, .xbox-guide-game-state b, .xbox-guide-recent-item b { overflow:hidden; color:#f5f7f5; font:600 12px/1.15 var(--body); text-overflow:ellipsis; white-space:nowrap; }
.xbox-guide-profile small, .xbox-guide-queue small, .xbox-guide-game-state small, .xbox-guide-recent-item small { color:rgba(235,243,239,.60); font:400 10px/1.2 var(--body); }
.xbox-guide-profile i { color:var(--xbox-green); font:700 8px/1 var(--body); font-style:normal; letter-spacing:.1em; }
.xbox-guide-session { display:flex; flex-direction:column; gap:9px; }
.xbox-guide-game-state { min-height:58px; gap:10px; padding:11px; border:1px solid rgba(155,240,11,.16); border-radius:10px; background:linear-gradient(110deg,rgba(155,240,11,.09),rgba(255,255,255,.035)); }
.xbox-guide-live-dot { width:9px; height:9px; flex:none; border-radius:50%; background:var(--xbox-green); box-shadow:0 0 12px rgba(155,240,11,.64); }
.xbox-guide-idle-icon { display:grid; width:31px; height:31px; flex:none; place-items:center; border-radius:8px; background:rgba(255,255,255,.08); color:#fff; }
.xbox-guide-queue { gap:10px; padding:10px 12px; border:1px solid rgba(255,255,255,.09); border-radius:10px; background:rgba(255,255,255,.035); }
.xbox-guide-queue-icon { display:grid; width:32px; height:32px; flex:none; place-items:center; border-radius:8px; background:rgba(155,240,11,.11); color:var(--xbox-green); }
.xbox-guide-queue-link { display:grid; width:30px; height:30px; place-items:center; border:0; border-radius:7px; background:transparent; color:#fff; cursor:pointer; }
.xbox-guide-queue-link:hover { background:rgba(255,255,255,.09); }
.xbox-guide-shortcuts { display:grid; grid-template-columns:repeat(5,minmax(0,1fr)); gap:8px; }
.xbox-guide-shortcuts button { display:flex; min-height:70px; flex-direction:column; align-items:center; justify-content:center; gap:8px; border:1px solid rgba(255,255,255,.09); border-radius:10px; background:rgba(255,255,255,.035); color:#e9efeb; font:500 9px/1 var(--body); cursor:pointer; }
.xbox-guide-shortcuts button:hover, .xbox-guide-shortcuts button:focus-visible { border-color:rgba(155,240,11,.48); background:rgba(155,240,11,.10); color:#fff; }
.xbox-guide-shortcuts svg { width:18px; height:18px; }
.xbox-guide-recents { display:flex; min-height:0; flex:1; flex-direction:column; gap:8px; }
.xbox-guide-section-title { justify-content:space-between; padding:1px 1px 3px; }
.xbox-guide-section-title b { color:#fff; font:600 12px/1.1 var(--body); }
.xbox-guide-section-title button { padding:4px; border:0; background:transparent; color:var(--xbox-green); font:600 10px/1 var(--body); cursor:pointer; }
#xbox-guide-recent { display:flex; flex-direction:column; gap:6px; }
.xbox-guide-recent-item { width:100%; gap:9px; padding:6px; border:1px solid transparent; border-radius:9px; background:rgba(255,255,255,.035); color:#fff; text-align:left; cursor:pointer; }
.xbox-guide-recent-item:hover { border-color:rgba(155,240,11,.38); background:rgba(255,255,255,.075); }
.xbox-guide-recent-art { position:relative; width:42px; height:42px; flex:none; overflow:hidden; border-radius:6px; background:#1b2929; }
.xbox-guide-recent-art .art, .xbox-guide-recent-art .art .icon { position:absolute; inset:0; width:100%; height:100%; border:0; border-radius:0; object-fit:cover; }
.xbox-guide-recent-arrow { color:rgba(255,255,255,.58); }
.xbox-guide-no-games { margin:0; padding:12px; border:1px dashed rgba(255,255,255,.16); border-radius:9px; color:rgba(235,243,239,.62); font:400 11px/1.4 var(--body); }
.xbox-guide-footer { display:flex; justify-content:space-between; padding-top:10px; border-top:1px solid rgba(255,255,255,.09); color:rgba(235,243,239,.50); font:600 8px/1 var(--body); letter-spacing:.08em; }
.xbox-guide-footer span { display:flex; align-items:center; gap:6px; }
.xbox-guide-footer kbd { padding:3px 5px; border:1px solid rgba(255,255,255,.14); border-radius:4px; color:#fff; font:600 8px/1 var(--body); }
@media (max-height:620px) { .xbox-guide-panel { gap:11px; padding-block:14px; } .xbox-guide-shortcuts button { min-height:56px; } }
@media (prefers-reduced-motion:reduce) { .xbox-guide-panel { transition:none; } }

/* Final dashboard readability and compact Guide scrolling. */
.art.fallback { background:radial-gradient(circle at 80% 18%,hsla(var(--xbox-art-hue,82),78%,56%,.27),transparent 35%),linear-gradient(135deg,hsla(var(--xbox-art-hue,82),38%,21%,1),hsla(var(--xbox-art-hue,82),24%,14%,1) 58%,#101010) !important; }
.art.fallback::before { opacity:.60; background:linear-gradient(135deg,transparent 47%,hsla(var(--xbox-art-hue,82),80%,64%,.18) 47.2%,transparent 48%),linear-gradient(45deg,transparent 62%,rgba(255,255,255,.08) 62.2%,transparent 63%); }
.xbox-guide-recents { overflow:hidden; }
#xbox-guide-recent { min-height:0; flex:1; overflow-y:auto; padding-right:2px; scrollbar-color:rgba(255,255,255,.20) transparent; }
.xbox-guide-footer { flex:none; margin-top:auto; }
@media (max-height:620px) {
  .xbox-guide-panel { gap:9px; padding-block:12px; }
  .xbox-guide-shortcuts button { min-height:52px; gap:5px; }
  .xbox-guide-recent-art { width:36px; height:36px; }
  .xbox-guide-recent-item { padding:4px; }
}
"""



def apply_collections(gamehub, patch_js_once) -> None:
    """Friends & Accounts page plus local Collections/tags organization."""
    gamehub.APP_JS += r"""

const XBOX_FRIENDS_KEY = 'gamehub_local_friends';
let XBOX_FRIENDS = [];
try {
  const saved = document.cookie.split(';').map(x => x.trim()).find(x => x.startsWith(XBOX_FRIENDS_KEY + '='));
  const parsed = saved ? JSON.parse(decodeURIComponent(saved.slice(XBOX_FRIENDS_KEY.length + 1))) : [];
  if (Array.isArray(parsed)) XBOX_FRIENDS = parsed.filter(f => f && typeof f.id === 'string' && typeof f.name === 'string').slice(0, 50);
} catch (e) {}

function persistXboxFriends() {
  try { document.cookie = XBOX_FRIENDS_KEY + '=' + encodeURIComponent(JSON.stringify(XBOX_FRIENDS)) + '; Path=/; Max-Age=31536000; SameSite=Lax'; }
  catch (e) { toast('Could not save friends on this PC', true); }
}
function addXboxFriend() {
  const field = $('#xbox-friend-name');
  const name = (field && field.value || '').trim().slice(0, 36);
  if (!name) { toast('Enter a name first', true); field?.focus(); return; }
  if (XBOX_FRIENDS.some(friend => friend.name.toLowerCase() === name.toLowerCase())) { toast('That friend is already saved', true); field.select(); return; }
  XBOX_FRIENDS.unshift({ id: 'friend-' + Date.now().toString(36), name });
  XBOX_FRIENDS = XBOX_FRIENDS.slice(0, 50);
  persistXboxFriends();
  render();
  toast('Friend saved on this PC');
}
function removeXboxFriend(id) {
  const friend = XBOX_FRIENDS.find(item => item.id === id);
  if (!friend || !window.confirm('Remove ' + friend.name + ' from this local friends list?')) return;
  XBOX_FRIENDS = XBOX_FRIENDS.filter(item => item.id !== id);
  persistXboxFriends();
  render();
  toast('Friend removed');
}
function xboxFriendHue(name) {
  let hash = 0;
  for (let i = 0; i < name.length; i++) hash = (hash * 31 + name.charCodeAt(i)) | 0;
  return Math.abs(hash) % 360;
}
function pageFriendsAccounts() {
  const friends = XBOX_FRIENDS.map(friend =>
    '<div class="xbox-friend-row"><span class="xbox-friend-avatar" style="--friend-hue:' + xboxFriendHue(friend.name) + '">' + esc(initials(friend.name)) + '</span><span class="xbox-friend-copy"><b>' + esc(friend.name) + '</b><small>Saved locally · presence unavailable</small></span><button class="xbox-friend-remove" type="button" data-act="friendRemove" data-id="' + esc(friend.id) + '" aria-label="Remove ' + esc(friend.name) + '">×</button></div>'
  ).join('');
  const stores = [
    { name: 'Steam', match: /steam/i },
    { name: 'Epic Games', match: /epic/i },
    { name: 'Xbox app', match: /xbox/i },
    { name: 'Battle.net', match: /battle[ .-]?net/i }
  ];
  const launchers = stores.map(store => {
    const app = S.apps.find(item => store.match.test(String(item.name || item.title || '')));
    const games = S.games.filter(game => store.match.test(String(game.source || game.platform || game.launcher || ''))).length;
    const label = app ? esc(app.name || app.title || store.name) : store.name;
    const detail = games ? games + (games === 1 ? ' library game' : ' library games') : (app ? 'Launcher shortcut available' : 'Add the launcher in Apps');
    const action = app
      ? '<button type="button" class="xbox-account-action" data-act="open" data-id="' + esc(app.id) + '" data-ctx="app">Open</button>'
      : '<button type="button" class="xbox-account-action" data-act="nav" data-v="apps">Browse Apps</button>';
    return '<div class="xbox-launcher-row"><span class="xbox-launcher-mark">' + esc(store.name.slice(0, 1)) + '</span><span class="xbox-launcher-copy"><b>' + label + '</b><small>' + detail + '</small></span>' + action + '</div>';
  }).join('');
  const friendContent = friends || '<div class="xbox-friends-empty"><span>' + I('users', 24) + '</span><b>Your list starts here</b><small>Add names of the people you play with. This list stays on this PC and does not sync to Xbox.</small></div>';
  return '<div class="page xbox-friends-page"><header class="xbox-friends-hero"><div><div class="eyebrow">YOUR COMMUNITY</div><h1>Friends &amp; Accounts</h1><p>Keep your local profile, launcher shortcuts, and the people you play with in one place.</p></div><span class="xbox-local-badge">' + I('lock', 14) + ' LOCAL TO THIS PC</span></header>' +
    '<div class="xbox-friends-layout"><section class="card xbox-friends-card"><div class="xbox-friends-card-head"><div><h2>Friends</h2><p>' + XBOX_FRIENDS.length + (XBOX_FRIENDS.length === 1 ? ' saved name' : ' saved names') + '</p></div><span class="xbox-friends-head-icon">' + I('users', 20) + '</span></div>' +
    '<div class="xbox-friend-add"><label for="xbox-friend-name">Add someone you play with</label><div><input id="xbox-friend-name" type="text" maxlength="36" placeholder="Enter a name" autocomplete="off"><button type="button" class="btn primary" data-act="friendAdd">' + I('plus', 16) + ' Add</button></div></div>' +
    '<div class="xbox-friend-list">' + friendContent + '</div></section>' +
    '<section class="card xbox-accounts-card"><div class="xbox-friends-card-head"><div><h2>Accounts</h2><p>One Game Hub profile, plus your launchers.</p></div><span class="xbox-friends-head-icon">' + I('profile', 20) + '</span></div>' +
    windowsAccountCard() +
    '<div class="xbox-launcher-heading"><b>Launcher access</b><small>Sign in through each launcher. Game Hub never stores those passwords.</small></div>' + launchers +
    '<button type="button" class="xbox-manage-launchers" data-act="nav" data-v="apps">' + I('apps', 16) + ' Manage apps &amp; launchers</button></section></div></div>';
}
ACT.friendAdd = () => addXboxFriend();
ACT.friendRemove = el => removeXboxFriend(el.dataset.id);
document.addEventListener('keydown', event => {
  if (event.key === 'Enter' && event.target && event.target.id === 'xbox-friend-name') { event.preventDefault(); addXboxFriend(); }
});
"""

    gamehub.APP_JS += r"""
const GAMEHUB_COLLECTIONS_KEY = 'gamehub_collections_v1';
let GAMEHUB_COLLECTIONS = [];
let GAMEHUB_GAME_TAGS = {};
try {
  const saved = JSON.parse(localStorage.getItem(GAMEHUB_COLLECTIONS_KEY) || '{}');
  if (saved && Array.isArray(saved.collections) && saved.tags && typeof saved.tags === 'object') {
    GAMEHUB_COLLECTIONS = saved.collections
      .filter(item => item && typeof item.id === 'string' && typeof item.name === 'string' && Array.isArray(item.games))
      .slice(0, 100)
      .map(item => ({ id:item.id.slice(0, 80), name:item.name.slice(0, 32), games:[...new Set(item.games.filter(id => typeof id === 'string'))].slice(0, 500) }));
    Object.entries(saved.tags).slice(0, 1000).forEach(([id, tags]) => {
      if (typeof id === 'string' && Array.isArray(tags)) GAMEHUB_GAME_TAGS[id] = [...new Set(tags.filter(tag => typeof tag === 'string').map(tag => tag.trim().slice(0, 24)).filter(Boolean))].slice(0, 12);
    });
  }
} catch (error) {
  console.error('Could not load local collections and tags', error);
}
function persistGameHubCollections() {
  try {
    localStorage.setItem(GAMEHUB_COLLECTIONS_KEY, JSON.stringify({ collections:GAMEHUB_COLLECTIONS, tags:GAMEHUB_GAME_TAGS }));
    return true;
  } catch (error) {
    console.error('Could not save local collections and tags', error);
    toast("Could not save collections. Check this app's local storage.", true);
    return false;
  }
}
function gameHubTags(id) {
  return GAMEHUB_GAME_TAGS[id] || [];
}
function saveGameHubTags() {
  const game = U.drawer && byId(U.drawer.id);
  const field = $('#gh-game-tags');
  if (!game || !field) return;
  const tags = [...new Set(field.value.split(',').map(tag => tag.trim().replace(/\s+/g, ' ').slice(0, 24)).filter(Boolean))].slice(0, 12);
  if (tags.length) GAMEHUB_GAME_TAGS[game.id] = tags;
  else delete GAMEHUB_GAME_TAGS[game.id];
  if (!persistGameHubCollections()) return;
  U.collectionTag = '';
  renderDrawer();
  toast(tags.length ? 'Game tags saved' : 'Game tags cleared');
}
function createGameHubCollection() {
  const field = $('#gh-new-collection');
  const name = String(field && field.value || '').trim().replace(/\s+/g, ' ');
  if (!name || name.length > 32 || /[\u0000-\u001f\u007f]/.test(name)) {
    toast('Collection names must be 1-32 characters.', true);
    field?.focus();
    return;
  }
  if (GAMEHUB_COLLECTIONS.some(item => item.name.toLowerCase() === name.toLowerCase())) {
    toast('A collection with that name already exists.', true);
    field?.select();
    return;
  }
  if (GAMEHUB_COLLECTIONS.length >= 100) {
    toast('You can create up to 100 collections.', true);
    return;
  }
  const id = 'collection-' + Date.now().toString(36) + '-' + Math.random().toString(36).slice(2, 8);
  GAMEHUB_COLLECTIONS.push({ id, name, games:[] });
  if (!persistGameHubCollections()) {
    GAMEHUB_COLLECTIONS.pop();
    return;
  }
  render();
  toast('Collection created');
}
function toggleGameHubCollection(collectionId) {
  const game = U.drawer && byId(U.drawer.id);
  const collection = GAMEHUB_COLLECTIONS.find(item => item.id === collectionId);
  if (!game || !collection) return;
  const index = collection.games.indexOf(game.id);
  if (index >= 0) collection.games.splice(index, 1);
  else collection.games.push(game.id);
  if (!persistGameHubCollections()) {
    if (index >= 0) collection.games.splice(index, 0, game.id);
    else collection.games.pop();
    return;
  }
  renderDrawer();
  toast(index >= 0 ? 'Removed from ' + collection.name : 'Added to ' + collection.name);
}
function removeGameFromCollection(collectionId, gameId) {
  const collection = GAMEHUB_COLLECTIONS.find(item => item.id === collectionId);
  if (!collection) return;
  const previous = collection.games.slice();
  collection.games = collection.games.filter(id => id !== gameId);
  if (!persistGameHubCollections()) { collection.games = previous; return; }
  render();
  toast('Game removed from ' + collection.name);
}
function deleteGameHubCollection(collectionId) {
  const collection = GAMEHUB_COLLECTIONS.find(item => item.id === collectionId);
  if (!collection || !window.confirm('Delete the "' + collection.name + '" collection? Games in your library will not be removed.')) return;
  const previous = GAMEHUB_COLLECTIONS;
  GAMEHUB_COLLECTIONS = previous.filter(item => item.id !== collectionId);
  if (!persistGameHubCollections()) { GAMEHUB_COLLECTIONS = previous; return; }
  render();
  toast('Collection deleted');
}
function pageCollections() {
  const tagNames = [...new Set(Object.values(GAMEHUB_GAME_TAGS).flat())].sort((a, b) => a.localeCompare(b));
  const tagButtons = tagNames.map(tag =>
    '<button class="gh-collection-tag' + (U.collectionTag === tag ? ' on' : '') + '" type="button" data-act="collectionTagFilter" data-v="' + esc(tag) + '">' + esc(tag) + '</button>'
  ).join('');
  const collections = GAMEHUB_COLLECTIONS.map(collection => {
    const games = collection.games.map(id => byId(id)).filter(game => game && !game.hidden && !game.missing);
    const cards = games.length ? '<div class="gh-collection-games">' + games.map(game =>
      '<div class="gh-collection-game">' + tile(game, '') + '<button class="gh-collection-remove" type="button" data-act="collectionRemoveGame" data-id="' + esc(collection.id) + '" data-v="' + esc(game.id) + '">Remove</button></div>'
    ).join('') + '</div>' : '<p class="gh-collection-empty">No games yet. Open a game\'s details and add it here.</p>';
    return '<section class="card gh-collection-card"><header><div><h2>' + esc(collection.name) + '</h2><small>' + games.length + (games.length === 1 ? ' game' : ' games') + '</small></div><button class="btn sm danger" type="button" data-act="collectionDelete" data-id="' + esc(collection.id) + '">Delete</button></header>' + cards + '</section>';
  }).join('');
  const taggedGames = U.collectionTag
    ? S.games.filter(game => !game.hidden && !game.missing && gameHubTags(game.id).includes(U.collectionTag))
    : [];
  const tagResults = U.collectionTag
    ? '<section class="gh-tag-results"><h2>Games tagged "' + esc(U.collectionTag) + '"</h2>' + (taggedGames.length
      ? '<div class="grid">' + taggedGames.map(game => tile(game, '')).join('') + '</div>'
      : '<p class="gh-collection-empty">No visible games use this tag.</p>') + '</section>'
    : '';
  return '<div class="page gh-collections-page"><header class="gh-collections-heading"><div><div class="eyebrow">MAKE IT YOURS</div><h1>Collections &amp; tags</h1><p>Group games for your next session and add searchable labels. Saved on this PC.</p></div></header>' +
    '<section class="card gh-collection-create"><label for="gh-new-collection">Create a collection</label><div><input id="gh-new-collection" class="txt" type="text" maxlength="32" placeholder="e.g. Co-op night"><button class="btn primary" type="button" data-act="collectionCreate">Create</button></div></section>' +
    (tagNames.length ? '<section class="gh-tags-section"><h2>Browse by tag</h2><div class="gh-collection-tags">' + tagButtons + '</div></section>' : '') +
    tagResults + (collections || '<section class="card gh-collection-empty"><h2>No collections yet</h2><p>Create one here, then open a game\'s details to add it.</p></section>') + '</div>';
}
const gameHubOriginalRenderDrawer = renderDrawer;
renderDrawer = function renderDrawerWithOrganization() {
  gameHubOriginalRenderDrawer();
  const body = $('#drawer .panel-body');
  const game = U.drawer && byId(U.drawer.id);
  if (!body || !game) return;
  const assigned = new Set(GAMEHUB_COLLECTIONS.filter(item => item.games.includes(game.id)).map(item => item.id));
  const collectionButtons = GAMEHUB_COLLECTIONS.length
    ? GAMEHUB_COLLECTIONS.map(item => '<button class="gh-drawer-collection' + (assigned.has(item.id) ? ' on' : '') + '" type="button" data-act="collectionToggle" data-id="' + esc(item.id) + '" aria-pressed="' + assigned.has(item.id) + '">' + (assigned.has(item.id) ? '✓ ' : '+ ') + esc(item.name) + '</button>').join('')
    : '<p class="gh-collection-empty">Create a collection on the Collections page first.</p>';
  const tags = gameHubTags(game.id).join(', ');
  body.insertAdjacentHTML('beforeend', '<section class="gh-drawer-organize"><h3>Organize game</h3><div class="gh-drawer-collection-list">' + collectionButtons + '</div><label for="gh-game-tags">Tags <small>Separate with commas</small></label><div class="gh-drawer-tag-row"><input id="gh-game-tags" class="txt" type="text" maxlength="320" value="' + esc(tags) + '" placeholder="e.g. co-op, cozy, favorites"><button class="btn sm primary" type="button" data-act="saveGameTags">Save</button></div></section>');
};
ACT.collectionCreate = () => createGameHubCollection();
ACT.collectionDelete = element => deleteGameHubCollection(element.dataset.id);
ACT.collectionToggle = element => toggleGameHubCollection(element.dataset.id);
ACT.collectionRemoveGame = element => removeGameFromCollection(element.dataset.id, element.dataset.v);
ACT.saveGameTags = () => saveGameHubTags();
ACT.collectionTagFilter = element => { U.collectionTag = U.collectionTag === element.dataset.v ? '' : element.dataset.v; render(); };
document.addEventListener('keydown', event => {
  if (event.key === 'Enter' && event.target && event.target.id === 'gh-new-collection') { event.preventDefault(); createGameHubCollection(); }
  if (event.key === 'Enter' && event.target && event.target.id === 'gh-game-tags') { event.preventDefault(); saveGameHubTags(); }
});
"""

    gamehub.STYLE_CSS += r"""
.gh-collections-page { display:flex; flex-direction:column; gap:16px; max-width:1500px; margin-inline:auto; }
.gh-collections-heading h1 { margin:7px 0 5px; font-size:clamp(24px,3vw,36px); }
.gh-collections-heading p { margin:0; color:var(--text3); }
.gh-collection-create { display:flex; align-items:center; justify-content:space-between; gap:18px; }
.gh-collection-create label, .gh-drawer-organize label { color:var(--text2); font-weight:650; }
.gh-collection-create > div, .gh-drawer-tag-row { display:flex; min-width:0; gap:8px; }
.gh-collection-create input, .gh-drawer-tag-row input { min-width:0; width:min(340px,50vw); }
.gh-collection-card { padding:18px; }
.gh-collection-card > header { display:flex; align-items:center; justify-content:space-between; gap:12px; margin-bottom:12px; }
.gh-collection-card h2, .gh-tags-section h2, .gh-tag-results h2 { margin:0; font-size:16px; }
.gh-collection-card header small { color:var(--text3); }
.gh-collection-games { display:grid; grid-template-columns:repeat(auto-fill,minmax(140px,1fr)); gap:14px; }
.gh-collection-game { display:flex; min-width:0; flex-direction:column; gap:7px; }
.gh-collection-game .tile { min-width:0; }
.gh-collection-remove { align-self:flex-start; color:var(--text3); font-size:11px; }
.gh-collection-remove:hover { color:#ff9b9b; }
.gh-collection-empty { margin:0; color:var(--text3); font-size:12px; }
.gh-collection-create + .gh-collection-empty { padding:22px; }
.gh-collection-create > div .btn { flex:none; }
.gh-tags-section { display:flex; flex-direction:column; gap:9px; }
.gh-collection-tags, .gh-drawer-collection-list { display:flex; flex-wrap:wrap; gap:7px; }
.gh-collection-tag, .gh-drawer-collection { padding:7px 11px; border:1px solid var(--line2); border-radius:999px; background:rgba(255,255,255,.04); color:var(--text2); font-size:11px; }
.gh-collection-tag.on, .gh-drawer-collection.on { border-color:var(--accent); background:rgba(var(--accent-rgb),.14); color:var(--text); }
.gh-tag-results { display:flex; flex-direction:column; gap:12px; padding:16px; border:1px solid var(--line); border-radius:var(--r-sm); background:rgba(255,255,255,.025); }
.gh-drawer-organize { display:flex; flex-direction:column; gap:10px; margin-top:20px; padding-top:16px; border-top:1px solid var(--line); }
.gh-drawer-organize h3 { margin:0; font-size:14px; }
.gh-drawer-organize label { display:flex; align-items:center; gap:8px; margin-top:3px; font-size:12px; }
.gh-drawer-organize label small { color:var(--text3); font-size:10px; font-weight:400; }
.gh-drawer-tag-row input { flex:1; width:auto; }
@media (max-width:640px) {
  .gh-collection-create { align-items:stretch; flex-direction:column; gap:9px; }
  .gh-collection-create input { width:100%; }
}

.xbox-friends-page { display:flex; flex-direction:column; gap:18px; }
.xbox-friends-hero { display:flex; align-items:flex-end; justify-content:space-between; gap:20px; padding:4px 2px 2px; }
.xbox-friends-hero .eyebrow { color:var(--xbox-green); font:700 9px/1 var(--body); letter-spacing:.16em; }
.xbox-friends-hero h1 { margin:8px 0 6px; color:#fff; font:750 clamp(24px,3vw,36px)/1.05 var(--display); letter-spacing:-.035em; }
.xbox-friends-hero p { margin:0; max-width:64ch; color:rgba(235,243,239,.68); font:400 12px/1.5 var(--body); }
.xbox-local-badge { display:flex; flex:none; align-items:center; gap:6px; padding:8px 10px; border:1px solid rgba(155,240,11,.19); border-radius:999px; background:rgba(155,240,11,.07); color:#dfffb2; font:700 8px/1 var(--body); letter-spacing:.10em; }
.xbox-local-badge svg { width:14px; height:14px; }
.xbox-friends-layout { display:grid; grid-template-columns:minmax(0,1.05fr) minmax(310px,.95fr); align-items:start; gap:16px; }
.xbox-friends-card, .xbox-accounts-card { min-width:0; padding:18px; }
.xbox-friends-card-head { display:flex; align-items:center; justify-content:space-between; gap:12px; margin-bottom:14px; }
.xbox-friends-card-head h2 { margin:0; color:#fff; font:650 17px/1.1 var(--body); }
.xbox-friends-card-head p { margin:5px 0 0; color:rgba(235,243,239,.55); font:400 10px/1.2 var(--body); }
.xbox-friends-head-icon { display:grid; width:36px; height:36px; place-items:center; border:1px solid rgba(155,240,11,.17); border-radius:10px; background:rgba(155,240,11,.08); color:var(--xbox-green); }
.xbox-friend-add { display:flex; flex-direction:column; gap:7px; padding:12px; border:1px solid rgba(255,255,255,.08); border-radius:10px; background:rgba(0,0,0,.16); }
.xbox-friend-add label { color:rgba(235,243,239,.70); font:600 10px/1.2 var(--body); }
.xbox-friend-add > div { display:flex; gap:8px; }
.xbox-friend-add input { min-width:0; flex:1; height:38px; padding:0 11px; border:1px solid rgba(255,255,255,.13); border-radius:7px; outline:none; background:rgba(0,0,0,.26); color:#fff; font:500 12px/1 var(--body); }
.xbox-friend-add input:focus { border-color:rgba(155,240,11,.56); box-shadow:0 0 0 2px rgba(155,240,11,.12); }
.xbox-friend-add input::placeholder { color:rgba(235,243,239,.40); }
.xbox-friend-add .btn { min-height:38px; height:38px; padding-inline:12px; border-radius:7px; white-space:nowrap; }
.xbox-friend-list { display:flex; flex-direction:column; gap:6px; margin-top:12px; }
.xbox-friends-empty { display:flex; min-height:150px; flex-direction:column; align-items:center; justify-content:center; gap:8px; padding:16px; border:1px dashed rgba(255,255,255,.14); border-radius:10px; text-align:center; }
.xbox-friends-empty > span { display:grid; width:40px; height:40px; place-items:center; border-radius:11px; background:rgba(155,240,11,.11); color:var(--xbox-green); }
.xbox-friends-empty b { color:#fff; font:600 12px/1.2 var(--body); }
.xbox-friends-empty small { max-width:34ch; color:rgba(235,243,239,.56); font:400 10px/1.45 var(--body); }
.xbox-friend-row, .xbox-local-account, .xbox-launcher-row { display:flex; min-width:0; align-items:center; gap:10px; padding:9px; border:1px solid rgba(255,255,255,.07); border-radius:9px; background:rgba(255,255,255,.035); }
.xbox-friend-avatar { display:grid; width:36px; height:36px; flex:none; place-items:center; border:1px solid hsla(var(--friend-hue),70%,72%,.34); border-radius:50%; background:linear-gradient(145deg,hsla(var(--friend-hue),65%,50%,.85),hsla(var(--friend-hue),45%,26%,.95)); color:#fff; font:700 10px/1 var(--body); }
.xbox-friend-copy, .xbox-launcher-copy { display:flex; min-width:0; flex:1; flex-direction:column; gap:4px; }
.xbox-friend-copy b, .xbox-launcher-copy b { overflow:hidden; color:#f5f7f5; font:600 11px/1.15 var(--body); text-overflow:ellipsis; white-space:nowrap; }
.xbox-friend-copy small, .xbox-launcher-copy small { color:rgba(235,243,239,.55); font:400 9px/1.2 var(--body); }
.xbox-friend-remove { display:grid; width:28px; height:28px; flex:none; place-items:center; border:1px solid transparent; border-radius:7px; background:transparent; color:rgba(235,243,239,.55); font:400 18px/1 var(--body); cursor:pointer; }
.xbox-friend-remove:hover { border-color:rgba(255,120,120,.24); background:rgba(255,120,120,.09); color:#ff9f9f; }
.xbox-local-account { margin-bottom:16px; border-color:rgba(155,240,11,.17); background:linear-gradient(115deg,rgba(155,240,11,.07),rgba(255,255,255,.035)); }
.xbox-account-source { color:#d9ffaf; border-color:rgba(155,240,11,.20); background:rgba(155,240,11,.08); }
.xbox-windows-note { margin:-8px 0 14px; color:rgba(235,243,239,.56); font:400 9px/1.45 var(--body); }
.xbox-account-avatar { display:grid; width:36px; height:36px; flex:none; place-items:center; border-radius:50%; background:var(--xbox-green); color:#142300; font:800 10px/1 var(--body); }
.xbox-account-action { min-height:29px; padding:0 9px; border:1px solid rgba(255,255,255,.13); border-radius:6px; background:rgba(0,0,0,.16); color:#fff; font:600 9px/1 var(--body); cursor:pointer; }
.xbox-account-action:hover { border-color:rgba(155,240,11,.42); background:rgba(155,240,11,.09); }
.xbox-launcher-heading { display:flex; flex-direction:column; gap:5px; margin-bottom:8px; }
.xbox-launcher-heading b { color:#fff; font:600 11px/1.1 var(--body); }
.xbox-launcher-heading small { color:rgba(235,243,239,.50); font:400 9px/1.35 var(--body); }
.xbox-launcher-row { min-height:48px; margin-top:6px; }
.xbox-launcher-mark { display:grid; width:30px; height:30px; flex:none; place-items:center; border-radius:8px; background:rgba(255,255,255,.08); color:var(--xbox-green); font:700 12px/1 var(--body); }
.xbox-manage-launchers { display:flex; width:100%; align-items:center; justify-content:center; gap:7px; min-height:36px; margin-top:12px; border:1px solid rgba(155,240,11,.20); border-radius:7px; background:rgba(155,240,11,.08); color:#e7ffc7; font:600 10px/1 var(--body); cursor:pointer; }
.xbox-manage-launchers:hover { border-color:rgba(155,240,11,.52); background:rgba(155,240,11,.14); }
.xbox-manage-launchers svg { width:15px; height:15px; }
@media (max-width:900px) { .xbox-friends-layout { grid-template-columns:1fr; } }
@media (max-width:560px) { .xbox-friends-hero { align-items:flex-start; flex-direction:column; gap:10px; } .xbox-friends-layout { gap:12px; } .xbox-friends-card, .xbox-accounts-card { padding:13px; } }
"""



def apply_profile_and_controller(gamehub, patch_js_once) -> None:
    """Profile name/picture editor and gamepad navigation support."""
    gamehub.APP_JS += r"""
const GAMEHUB_PROFILE_PICTURE_KEY = 'gamehub_profile_picture_v1';
const GAMEHUB_PROFILE_NAME_KEY = 'gamehub_profile_name_v1';
let GAMEHUB_PROFILE_PICTURE = '';
let GAMEHUB_PROFILE_NAME = '';
function currentProfileName() {
  return GAMEHUB_PROFILE_NAME || GAMEHUB_WINDOWS_ACCOUNT && GAMEHUB_WINDOWS_ACCOUNT.display_name || 'Windows user';
}
function saveProfileName() {
  const field = $('#gh-profile-name');
  const name = String(field && field.value || '').trim().replace(/\s+/g, ' ');
  if (!name || name.length > 32 || /[\u0000-\u001f\u007f]/.test(name)) {
    toast('Choose a display name between 1 and 32 characters.', true);
    field?.focus();
    return;
  }
  try {
    localStorage.setItem(GAMEHUB_PROFILE_NAME_KEY, name);
    GAMEHUB_PROFILE_NAME = name;
    applyWindowsAccount(GAMEHUB_WINDOWS_ACCOUNT);
    toast('Profile name saved on this PC');
  } catch (error) {
    console.error('Could not save the profile name', error);
    toast("Could not save the profile name. Check this app's local storage.", true);
  }
}
function resetProfileName() {
  try {
    localStorage.removeItem(GAMEHUB_PROFILE_NAME_KEY);
    GAMEHUB_PROFILE_NAME = '';
    applyWindowsAccount(GAMEHUB_WINDOWS_ACCOUNT);
    toast('Using your Windows account name again');
  } catch (error) {
    console.error('Could not reset the profile name', error);
    toast('Could not reset the profile name.', true);
  }
}
function savedProfilePicture() {
  try {
    const value = localStorage.getItem(GAMEHUB_PROFILE_PICTURE_KEY) || '';
    return /^data:image\/jpeg;base64,[A-Za-z0-9+/]+=*$/.test(value) ? value : '';
  } catch (error) {
    console.error('Could not read the saved profile picture', error);
    return '';
  }
}
function applyProfilePicture() {
  const picture = GAMEHUB_PROFILE_PICTURE;
  const name = GAMEHUB_WINDOWS_ACCOUNT && GAMEHUB_WINDOWS_ACCOUNT.display_name || 'Windows user';
  const avatars = [
    $('#xb-login-avatar'),
    $('#xbox-profile-btn .xb-avatar-mini'),
    $('#xbox-profile-summary .xbox-profile-avatar'),
    $('.xbox-guide-profile .xbox-guide-avatar'),
    ...$$('.xbox-account-avatar[data-profile-avatar]')
  ].filter(Boolean);
  avatars.forEach(avatar => {
    avatar.textContent = initials(name);
    avatar.classList.toggle('has-profile-picture', Boolean(picture));
    avatar.style.backgroundImage = picture ? 'url("' + picture + '")' : '';
  });
  const remove = $('.gh-remove-profile-picture');
  if (remove) remove.hidden = !picture;
  $$('.gh-remove-profile-picture-card').forEach(button => { button.hidden = !picture; });
}
function openProfilePicturePicker() {
  const input = $('#gh-avatar-file');
  if (!input) {
    console.error('Profile picture input is missing');
    return;
  }
  input.click();
}
function profilePictureFeedback(message, isError = false) {
  const feedback = U.page === 'friends'
    ? $('#gh-account-picture-feedback') || $('#gh-profile-picture-feedback')
    : $('#gh-profile-picture-feedback');
  if (!feedback) return;
  feedback.textContent = message;
  feedback.classList.toggle('is-error', isError);
}
function handleProfilePictureFile(file) {
  if (!file) return;
  if (!['image/png', 'image/jpeg', 'image/webp', 'image/gif'].includes(file.type)) {
    profilePictureFeedback('Choose a PNG, JPEG, WebP, or GIF image.', true);
    return;
  }
  if (file.size > 10 * 1024 * 1024) {
    profilePictureFeedback('Choose an image smaller than 10 MB.', true);
    return;
  }
  const reader = new FileReader();
  reader.onerror = () => profilePictureFeedback('Could not read that image. Please try another file.', true);
  reader.onload = () => {
    const image = new Image();
    image.onerror = () => profilePictureFeedback('That image could not be opened. Please choose another.', true);
    image.onload = () => {
      const canvas = document.createElement('canvas');
      const scale = Math.min(1, 512 / Math.max(image.naturalWidth, image.naturalHeight));
      canvas.width = Math.max(1, Math.round(image.naturalWidth * scale));
      canvas.height = Math.max(1, Math.round(image.naturalHeight * scale));
      const context = canvas.getContext('2d');
      if (!context) {
        profilePictureFeedback('Could not prepare that image in this window.', true);
        return;
      }
      context.fillStyle = '#10140e';
      context.fillRect(0, 0, canvas.width, canvas.height);
      context.drawImage(image, 0, 0, canvas.width, canvas.height);
      const picture = canvas.toDataURL('image/jpeg', .88);
      try {
        localStorage.setItem(GAMEHUB_PROFILE_PICTURE_KEY, picture);
        GAMEHUB_PROFILE_PICTURE = picture;
        if (U.page === 'friends') render();
        applyProfilePicture();
        profilePictureFeedback('Profile picture updated on this PC.');
      } catch (error) {
        console.error('Could not save the profile picture', error);
        profilePictureFeedback('Could not save that picture. Try a smaller image or remove older site data.', true);
      }
    };
    image.src = String(reader.result || '');
  };
  reader.readAsDataURL(file);
}
function removeProfilePicture() {
  try {
    localStorage.removeItem(GAMEHUB_PROFILE_PICTURE_KEY);
    GAMEHUB_PROFILE_PICTURE = '';
    if (U.page === 'friends') render();
    applyProfilePicture();
    profilePictureFeedback('Profile picture removed.');
  } catch (error) {
    console.error('Could not remove the profile picture', error);
    profilePictureFeedback('Could not remove the saved picture.', true);
  }
}
function initProfilePicturePicker() {
  try {
    const savedName = localStorage.getItem(GAMEHUB_PROFILE_NAME_KEY) || '';
    GAMEHUB_PROFILE_NAME = savedName.length <= 32 && !/[\u0000-\u001f\u007f]/.test(savedName)
      ? savedName.trim()
      : '';
  } catch (error) {
    console.error('Could not read the saved profile name', error);
    GAMEHUB_PROFILE_NAME = '';
  }
  GAMEHUB_PROFILE_PICTURE = savedProfilePicture();
  applyWindowsAccount(GAMEHUB_WINDOWS_ACCOUNT);
  applyProfilePicture();
  const input = $('#gh-avatar-file');
  if (!input || input.dataset.bound) return;
  input.dataset.bound = '1';
  input.addEventListener('change', () => {
    handleProfilePictureFile(input.files && input.files[0]);
    input.value = '';
  });
}
function applyWindowsAccount(profile) {
  GAMEHUB_WINDOWS_ACCOUNT = profile && profile.signed_in ? profile : null;
  const account = GAMEHUB_WINDOWS_ACCOUNT;
  const name = currentProfileName();
  const loginName = $('#xb-login-name'), provider = $('#xb-login-provider');
  if (loginName) loginName.textContent = name;
  if (provider) provider.textContent = 'Windows account · This PC';
  const avatar = $('#xbox-signin .xb-avatar'), mini = $('#xbox-profile-btn .xb-avatar-mini');
  if (avatar) avatar.textContent = initials(name);
  if (mini) mini.textContent = initials(name);
  const button = $('#xbox-signin [data-act=\"localSignIn\"]');
  if (button) button.textContent = 'Continue as ' + name;
  const summary = $('#xbox-profile-summary');
  if (summary) {
    const title = summary.querySelector('.xbox-profile-copy b');
    const subtitle = summary.querySelector('.xbox-profile-copy small');
    const avatar = summary.querySelector('.xbox-profile-avatar');
    if (title) title.textContent = name;
    if (subtitle) subtitle.textContent = 'WINDOWS ACCOUNT';
    if (avatar) avatar.textContent = initials(name);
  }
  const guide = $('.xbox-guide-profile');
  if (guide) {
    const title = guide.querySelector('b'), subtitle = guide.querySelector('small'), avatar = guide.querySelector('.xbox-guide-avatar');
    if (title) title.textContent = name;
    if (subtitle) subtitle.textContent = 'Windows account · This PC';
    if (avatar) avatar.textContent = initials(name);
  }
  if (U.page === 'friends') render();
  applyProfilePicture();
}
function windowsAccountCard() {
  const a = GAMEHUB_WINDOWS_ACCOUNT;
  const name = currentProfileName();
  const email = a && a.email;
  const pictureClass = GAMEHUB_PROFILE_PICTURE ? ' has-profile-picture' : '';
  const pictureStyle = GAMEHUB_PROFILE_PICTURE ? ' style="background-image:url(&quot;' + esc(GAMEHUB_PROFILE_PICTURE) + '&quot;)"' : '';
  return '<div class="xbox-local-account"><span class="xbox-account-avatar' + pictureClass + '" data-profile-avatar' + pictureStyle + '>' + esc(initials(name)) + '</span><span class="xbox-launcher-copy"><b>' + esc(name) + '</b><small>' + esc(email || 'Signed in to Windows on this PC') + '</small></span><span class="xbox-account-action xbox-account-source">WINDOWS</span></div>' +
    '<div class="gh-profile-name-editor"><label for="gh-profile-name">Game Hub display name</label><div class="gh-profile-name-controls"><input id="gh-profile-name" type="text" maxlength="32" autocomplete="nickname" value="' + esc(GAMEHUB_PROFILE_NAME || (a && a.display_name) || '') + '" placeholder="Use your Windows name"><button type="button" class="btn primary" data-act="saveProfileName">Save</button></div><button type="button" class="gh-profile-reset" data-act="resetProfileName">Use Windows account name</button></div>' +
    '<div class="gh-account-picture-actions"><button type="button" class="xbox-manage-launchers" data-act="changeProfilePicture">Change profile picture</button><button type="button" class="xbox-manage-launchers gh-remove-profile-picture-card" data-act="removeProfilePicture" hidden>Remove picture</button></div>' +
    '<p id="gh-account-picture-feedback" class="gh-profile-picture-feedback" role="status" aria-live="polite"></p>' +
    '<p class="xbox-windows-note">Your Windows account is the local profile. The display name and picture are saved only on this PC. Launcher access opens installed apps; it does not connect online accounts.</p>';
}
function setupControllerSupport() {
  const badge = $('#gh-controller-status');
  if (!badge || typeof navigator.getGamepads !== 'function') return;
  const previous = new Map();
  let axisDirection = '';
  let nextAxisMove = 0;
  let connected = false;
  let dismissed = false;
  let dismissTimer = 0;
  const keyFor = (index, button) => index + ':' + button;
  const setGamepadFocus = target => {
    if (!target) return;
    document.querySelectorAll('.gh-gamepad-focus').forEach(element => element.classList.remove('gh-gamepad-focus'));
    target.classList.add('gh-gamepad-focus');
    target.focus({ preventScroll: true });
    target.scrollIntoView({ block: 'nearest', inline: 'nearest' });
  };
  const showConnection = () => {
    connected = true;
    dismissed = false;
    window.clearTimeout(dismissTimer);
    badge.hidden = false;
    const items = focusables();
    if (!items.includes(document.activeElement)) {
      setGamepadFocus(items.find(element => element.matches('#xbox-topnav .xbox-nav-button[data-v="' + U.page + '"]')) || items[0]);
    }
    dismissTimer = window.setTimeout(() => {
      dismissed = true;
      badge.hidden = true;
      dismissTimer = 0;
    }, 5000);
  };
  const hideConnectionIfIdle = () => {
    const pads = Array.from(navigator.getGamepads() || []).filter(pad => pad && pad.connected);
    connected = pads.length > 0;
    if (!connected) window.clearTimeout(dismissTimer);
    badge.hidden = !connected || dismissed;
  };
  const dismissButton = badge.querySelector('.gh-controller-dismiss');
  if (dismissButton) dismissButton.addEventListener('click', () => {
    dismissed = true;
    window.clearTimeout(dismissTimer);
    badge.hidden = true;
  });
  const isVisible = element => {
    if (!element || element.disabled || element.getAttribute('aria-disabled') === 'true') return false;
    if (!element.getClientRects().length) return false;
    const style = window.getComputedStyle(element);
    return style.visibility !== 'hidden' && style.display !== 'none';
  };
  const activeScope = () => {
    const guide = $('#xbox-guide.open');
    if (guide) return guide;
    const login = $('#xbox-signin:not([hidden])');
    if (login) return login;
    return $('#app');
  };
  const focusables = () => {
    const scope = activeScope();
    if (!scope) return [];
    return Array.from(scope.querySelectorAll('button:not([tabindex="-1"]), a[href], input:not([type="file"]), select, textarea, [tabindex]:not([tabindex="-1"])'))
      .filter(isVisible);
  };
  const moveFocus = direction => {
    const items = focusables();
    if (!items.length) return;
    const current = items.indexOf(document.activeElement);
    let target = current >= 0 ? items[current] : null;
    if (!target) {
      target = items.find(element => element.matches('#xbox-topnav .xbox-nav-button[data-v="' + U.page + '"]'))
        || items.find(element => element.matches('#xbox-topnav .xbox-nav-button'))
        || items[0];
    } else {
      const rect = target.getBoundingClientRect();
      const originX = rect.left + rect.width / 2;
      const originY = rect.top + rect.height / 2;
      const horizontal = direction === 'left' || direction === 'right';
      let bestScore = Infinity;
      let nearest = null;
      items.forEach(candidate => {
        if (candidate === target) return;
        const bounds = candidate.getBoundingClientRect();
        const deltaX = bounds.left + bounds.width / 2 - originX;
        const deltaY = bounds.top + bounds.height / 2 - originY;
        const forward = horizontal ? deltaX : deltaY;
        if ((direction === 'right' || direction === 'down') ? forward <= 1 : forward >= -1) return;
        const primary = Math.abs(forward);
        const secondary = Math.abs(horizontal ? deltaY : deltaX);
        const score = primary + secondary * 1.5;
        if (score < bestScore) {
          bestScore = score;
          nearest = candidate;
        }
      });
      if (nearest) target = nearest;
    }
    if (!target) return;
    setGamepadFocus(target);
  };
  const activateFocused = () => {
    const target = document.activeElement;
    if (target && target !== document.body && typeof target.click === 'function') target.click();
    else moveFocus('right');
  };
  const back = () => {
    const guide = $('#xbox-guide.open');
    if (guide) {
      const close = guide.querySelector('[data-act="closeGuide"]');
      if (close) close.click();
      return;
    }
    if ($('#xbox-signin:not([hidden])')) {
      continueXboxProfile();
      return;
    }
    const target = document.activeElement || document;
    target.dispatchEvent(new KeyboardEvent('keydown', { key:'Escape', code:'Escape', bubbles:true }));
  };
  const openGuide = () => {
    const button = $('#xbox-guide-button');
    if (button) button.click();
  };
  const changePage = direction => {
    const pages = $$('#xbox-topnav .xbox-nav-button[data-v]');
    if (!pages.length) return;
    const current = pages.findIndex(button => button.dataset.v === U.page);
    const next = Math.max(0, Math.min(pages.length - 1, (current < 0 ? 0 : current) + direction));
    if (pages[next]) {
      pages[next].click();
      setGamepadFocus(pages[next]);
    }
  };
  const press = (pad, index) => {
    const key = keyFor(pad.index, index);
    const button = pad.buttons && pad.buttons[index];
    const down = Boolean(button && (button.pressed || button.value > .6));
    const wasDown = previous.get(key) || false;
    previous.set(key, down);
    if (!down || wasDown) return;
    if (index === 0) activateFocused();
    else if (index === 1) back();
    else if (index === 2) {
      const search = $('#xbox-topnav .xbox-search-button');
      if (search) search.click();
    } else if (index === 4) changePage(-1);
    else if (index === 5) changePage(1);
    else if (index === 9) openGuide();
    else if (index === 12) moveFocus('up');
    else if (index === 13) moveFocus('down');
    else if (index === 14) moveFocus('left');
    else if (index === 15) moveFocus('right');
  };
  const poll = now => {
    const pads = Array.from(navigator.getGamepads() || []).filter(pad => pad && pad.connected);
    if (pads.length && !connected) showConnection();
    else if (connected) hideConnectionIfIdle();
    pads.forEach(pad => {
      for (let index = 0; index < (pad.buttons || []).length; index++) press(pad, index);
      const axes = pad.axes || [];
      const x = axes[0] || 0, y = axes[1] || 0;
      let direction = '';
      if (Math.abs(x) > .62 || Math.abs(y) > .62) {
        direction = Math.abs(x) > Math.abs(y)
          ? (x < 0 ? 'left' : 'right')
          : (y < 0 ? 'up' : 'down');
      }
      if (!direction) {
        axisDirection = '';
        nextAxisMove = 0;
      } else if (direction !== axisDirection || now >= nextAxisMove) {
        moveFocus(direction);
        axisDirection = direction;
        nextAxisMove = now + 210;
      }
    });
    window.requestAnimationFrame(poll);
  };
  window.addEventListener('gamepadconnected', showConnection);
  window.addEventListener('gamepaddisconnected', hideConnectionIfIdle);
  document.addEventListener('pointerdown', () => {
    document.querySelectorAll('.gh-gamepad-focus').forEach(element => element.classList.remove('gh-gamepad-focus'));
  }, { passive:true });
  window.requestAnimationFrame(poll);
}
"""
    patch_js_once("function init() {\n  showXboxStartup();\n  setupXboxDashboard();", "function init() {\n  showXboxStartup();\n  setupXboxDashboard();\n  initProfilePicturePicker();\n  setupControllerSupport();", "controller and profile setup")
    patch_js_once("ACT.showProfile = () => showXboxProfile();", "ACT.showProfile = () => showXboxProfile();\nACT.changeProfilePicture = () => openProfilePicturePicker();\nACT.removeProfilePicture = () => removeProfilePicture();", "profile picture actions")
    patch_js_once("ACT.removeProfilePicture = () => removeProfilePicture();", "ACT.removeProfilePicture = () => removeProfilePicture();\nACT.saveProfileName = () => saveProfileName();\nACT.resetProfileName = () => resetProfileName();", "local profile name actions")
    patch_js_once("if (event.key === 'Enter' && event.target && event.target.id === 'xbox-friend-name') { event.preventDefault(); addXboxFriend(); }", "if (event.key === 'Enter' && event.target && event.target.id === 'xbox-friend-name') { event.preventDefault(); addXboxFriend(); }\n  if (event.key === 'Enter' && event.target && event.target.id === 'gh-profile-name') { event.preventDefault(); saveProfileName(); }", "profile name enter key")

    gamehub.STYLE_CSS += r"""

/* Local profile pictures and gamepad affordances. */
.xb-avatar, .xb-avatar-mini, .xbox-profile-avatar, .xbox-guide-avatar, .xbox-account-avatar {
  background-position:center; background-repeat:no-repeat; background-size:cover;
}
.has-profile-picture { color:transparent !important; }
.gh-profile-picture-actions { display:flex; justify-content:center; gap:14px; margin-top:5px; }
.gh-profile-picture-actions .xb-account-mode { margin:0; }
.gh-profile-picture-feedback { min-height:16px; margin:4px 0 0; color:#b8e889; font:500 11px/1.4 var(--body); text-align:center; }
.gh-profile-picture-feedback:empty { display:none; }
.gh-profile-picture-feedback.is-error { color:#ff9999; }
.gh-account-picture-actions { display:flex; gap:8px; }
.gh-account-picture-actions .xbox-manage-launchers { flex:1; margin:0 0 12px; }
.xbox-account-avatar { overflow:hidden; }
.gh-gamepad-focus, .gh-gamepad-focus:focus-visible {
  outline:3px solid #d5ff78 !important;
  outline-offset:3px !important;
  box-shadow:0 0 0 6px rgba(155,240,11,.24),0 0 26px rgba(155,240,11,.25) !important;
}
.gh-controller-status {
  position:fixed; right:22px; bottom:20px; z-index:9998; display:flex; align-items:center; gap:11px;
  max-width:min(440px,calc(100vw - 32px)); padding:12px 42px 12px 16px; border:1px solid rgba(155,240,11,.35);
  border-radius:14px; background:rgba(9,16,10,.94); color:#f2f7ed;
  box-shadow:0 12px 36px rgba(0,0,0,.4); -webkit-backdrop-filter:blur(16px); backdrop-filter:blur(16px);
}
.gh-controller-status[hidden] { display:none !important; }
.gh-controller-dismiss {
  position:absolute; top:5px; right:6px; display:grid; width:28px; height:28px; place-items:center;
  border:1px solid transparent; border-radius:8px; color:rgba(239,247,232,.72); font:400 22px/1 var(--body);
}
.gh-controller-dismiss:hover, .gh-controller-dismiss:focus-visible {
  border-color:rgba(255,255,255,.16); background:rgba(255,255,255,.10); color:#fff;
}
.gh-controller-dot { width:10px; height:10px; flex:none; border-radius:50%; background:#9bf00b; box-shadow:0 0 12px rgba(155,240,11,.75); }
.gh-controller-status > span:last-child { display:flex; flex-direction:column; gap:4px; }
.gh-controller-status b { font:650 12px/1.2 var(--body); }
.gh-controller-status small { color:rgba(239,247,232,.68); font:400 10px/1.3 var(--body); }
@media (max-width:560px) {
  .gh-controller-status { right:10px; bottom:10px; left:10px; max-width:none; padding:10px 42px 10px 12px; }
  .gh-controller-status small { font-size:9px; }
}

/* GameHub profile name editor (EXE variant). */
.gh-profile-name-editor {
  display:flex;
  flex-direction:column;
  gap:8px;
  margin:0 0 14px;
  padding:14px;
  border:1px solid rgba(202,230,215,.10);
  border-radius:13px;
  background:rgba(255,255,255,.025);
}
.gh-profile-name-editor label { color:#dce8df; font:650 11px/1.2 var(--body); }
.gh-profile-name-controls { display:flex; gap:8px; }
.gh-profile-name-controls input {
  min-width:0;
  flex:1;
  height:40px;
  padding:0 12px;
  border:1px solid rgba(202,230,215,.16);
  background:rgba(0,0,0,.22);
  color:#f5faf6;
}
.gh-profile-name-controls .btn { min-height:40px; height:40px; margin:0; padding:0 16px; }
.gh-profile-reset {
  align-self:flex-start;
  padding:4px 0;
  border:0;
  background:transparent;
  color:#b9da9e;
  font:550 10px/1.3 var(--body);
  cursor:pointer;
}
.gh-profile-reset:hover { color:#e1ffd0; text-decoration:underline; }

/* GameHub account form (shared). */
.xb-account-active { display:flex; flex-direction:column; align-items:stretch; gap:6px; margin-top:14px; text-align:left; }
.xb-account-active .xb-continue { width:100%; margin-top:14px; }
.xb-account-mode { align-self:center; margin-top:6px; padding:6px 10px; border:0; background:transparent; color:#bdbdbd; font:500 12.5px/1.3 var(--body); cursor:pointer; border-radius:6px; }
.xb-account-mode:hover { color:var(--accent); text-decoration:underline; }
.xb-account-active p { margin:0; text-align:center; color:#bdbdbd; font:400 13px/1.4 var(--body); }
"""



def apply_window_controls(gamehub) -> None:
    """Custom minimize/restore/close caption bar + forced window title."""
    import threading  # noqa: F401  (kept local: only needed inside _api_window)

    _orig_api_window = gamehub.API.api_window

    def _find_window():
        try:
            import webview as _w
            wins = getattr(_w, "windows", None)
            return wins[0] if wins else None
        except Exception:
            return None

    def _api_window(hub, body):
        action = str((body or {}).get("action", ""))
        if action in ("minimize", "maximize", "close"):
            win = _find_window()
            if win is None:
                raise RuntimeError("no window control")
            if action == "minimize":
                win.minimize()
            elif action == "maximize":
                win.maximize()
            else:
                def _quit():
                    import time
                    time.sleep(0.15)
                    try:
                        win.destroy()
                    except Exception:
                        pass
                    time.sleep(2.5)
                    os._exit(0)
                threading.Thread(target=_quit, daemon=True).start()
            return {"ok": True}
        return _orig_api_window(hub, body)

    gamehub.API.api_window = staticmethod(_api_window)

    _GH_CAPTION_HTML = r"""
<div id="gh-caption" role="toolbar" aria-label="Window controls">
  <button type="button" tabindex="-1" data-win="minimize" title="Minimize" aria-label="Minimize"><svg viewBox="0 0 12 12" aria-hidden="true"><path d="M2 6h8"/></svg></button>
  <button type="button" tabindex="-1" data-win="restore" title="Exit full screen" aria-label="Exit full screen"><svg viewBox="0 0 12 12" aria-hidden="true"><path d="M4.2 2.6h5.2v5.2"/><rect x="2.4" y="4.4" width="5.2" height="5.2" rx=".6"/></svg></button>
  <button type="button" tabindex="-1" data-win="close" class="close" title="Close" aria-label="Close"><svg viewBox="0 0 12 12" aria-hidden="true"><path d="M2.5 2.5l7 7M9.5 2.5l-7 7"/></svg></button>
</div>
"""
    if "</body>" in gamehub.INDEX_HTML:
        gamehub.INDEX_HTML = gamehub.INDEX_HTML.replace("</body>", _GH_CAPTION_HTML + "</body>", 1)
    else:
        gamehub.INDEX_HTML += _GH_CAPTION_HTML

    gamehub.STYLE_CSS += r"""

/* Window controls (full screen only) */
#gh-caption { position:fixed; top:0; right:0; z-index:100000; display:flex; height:34px; overflow:hidden; border:1px solid rgba(255,255,255,.09); border-top:0; border-right:0; border-radius:0 0 0 10px; background:rgba(10,12,10,.66); -webkit-backdrop-filter:blur(14px); backdrop-filter:blur(14px); opacity:.4; transition:opacity .25s ease; }
#gh-caption.show, #gh-caption:hover, #gh-caption:focus-within { opacity:1; }
html:not(.gh-fs) #gh-caption { display:none; }
#gh-caption button { display:grid; width:46px; height:34px; place-items:center; padding:0; border:0; background:transparent; color:#e8ece4; cursor:default; transition:background .12s ease; }
#gh-caption button svg { width:12px; height:12px; fill:none; stroke:currentColor; stroke-width:1.1; stroke-linecap:round; stroke-linejoin:round; }
#gh-caption button:hover { background:rgba(255,255,255,.13); }
#gh-caption button.close:hover { background:#e81123; color:#fff; }
"""

    _GH_WIN_JS = r"""
/* Game Hub window controls */
async function ghWin(action) {
  try { await api('window', { action: action }); return true; } catch (e) { return false; }
}
async function ghClose() {
  if (!(await ghWin('close'))) { try { window.close(); } catch (e) {} }
}
function logoutGameHubAccount() { ghClose(); }
(function () {
  const setup = () => {
    const bar = document.getElementById('gh-caption');
    if (!bar) return;
    const root = document.documentElement;
    let timer = null;
    const wake = () => {
      bar.classList.add('show');
      clearTimeout(timer);
      timer = setTimeout(() => bar.classList.remove('show'), 2600);
    };
    const sync = () => {
      const fs = Math.abs(window.innerWidth - screen.width) <= 2 && Math.abs(window.innerHeight - screen.height) <= 2;
      const was = root.classList.contains('gh-fs');
      root.classList.toggle('gh-fs', fs);
      if (fs && !was) wake();
    };
    window.addEventListener('resize', sync);
    window.addEventListener('mousemove', e => {
      if (e.clientY <= 48 && e.clientX >= window.innerWidth - 360) wake();
    }, { passive: true });
    bar.addEventListener('click', async e => {
      const b = e.target.closest('button[data-win]');
      if (!b) return;
      const a = b.dataset.win;
      if (a === 'close') { ghClose(); return; }
      if (a === 'restore') {
        if (!(await ghWin('fullscreen')) && document.fullscreenElement) document.exitFullscreen();
        return;
      }
      ghWin('minimize');
    });
    sync();
    setInterval(sync, 1000);
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', setup); else setup();
})();
"""
    anchor = "ACT.showProfile = () => showXboxProfile();"
    if anchor in gamehub.APP_JS:
        gamehub.APP_JS = gamehub.APP_JS.replace(anchor, anchor + "\n" + _GH_WIN_JS, 1)
    else:
        gamehub.APP_JS += "\n" + _GH_WIN_JS

    # The wrapper starts its own hidden child when needed. Prevent the bundled
    # module from detaching again into its unpatched bytecode entry point.
    gamehub.maybe_detach = lambda argv: None


def apply_hub_rename(gamehub) -> None:
    """Show "Game Hub" instead of "Hub"/"HUB" in titles and settings."""
    for _old, _new in [
        ("<title>Hub</title>", "<title>Game Hub</title>"),
        ('title="Hub"', 'title="Game Hub"'),
    ]:
        gamehub.INDEX_HTML = gamehub.INDEX_HTML.replace(_old, _new)
    _js = gamehub.APP_JS
    _js = _js.replace("'use strict';", "'use strict';\nconst HUBLABEL = n => (!n || /^\\s*hub\\s*$/i.test(n)) ? 'Game Hub' : n;", 1)
    for _old, _new in [
        ("hub_name: 'HUB'", "hub_name: 'Game Hub'"),
        ("document.title = st.hub_name || 'Hub';", "document.title = HUBLABEL(st.hub_name);"),
        ("$('#hubname').textContent = st.hub_name || 'HUB';", "$('#hubname').textContent = HUBLABEL(st.hub_name);"),
        ('value="${esc(st.hub_name)}"', 'value="${esc(HUBLABEL(st.hub_name))}"'),
        ("${esc(st.hub_name)} \u00b7 version", "${esc(HUBLABEL(st.hub_name))} \u00b7 version"),
    ]:
        _js = _js.replace(_old, _new)
    gamehub.APP_JS = _js



def windows_profile_payload() -> str:
    """Read the current Windows sign-in as GameHub's single profile.

    Needs no OAuth app ID; the JSON is escaped for embedding in a script.
    """
    import ctypes
    import json

    def _get_windows_name(format_id):
        if os.name != "nt":
            return ""
        try:
            function = ctypes.WinDLL("secur32", use_last_error=True).GetUserNameExW
            function.argtypes = [ctypes.c_int, ctypes.POINTER(ctypes.c_wchar), ctypes.POINTER(ctypes.c_ulong)]
            function.restype = ctypes.c_int
            size = ctypes.c_ulong(0)
            function(format_id, None, ctypes.byref(size))
            if not size.value:
                return ""
            buffer = ctypes.create_unicode_buffer(size.value + 1)
            if function(format_id, buffer, ctypes.byref(size)):
                return buffer.value.strip()
        except (AttributeError, OSError, TypeError):
            pass
        return ""

    def _windows_account():
        display = _get_windows_name(3) or os.environ.get("USERNAME") or "Windows user"
        if "\\" in display:
            display = display.rsplit("\\", 1)[-1]
        upn = _get_windows_name(8)
        email = upn if "@" in upn else ""
        return {"signed_in": True, "provider": "windows", "display_name": display[:100], "email": email[:254]}

    payload = json.dumps(_windows_account(), ensure_ascii=True)
    return payload.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def apply_desktop_account_endpoints(gamehub, patch_js_once) -> None:
    """Desktop-only: local sign-in API endpoint and its HTTP handler."""
    import json
    import urllib.parse

    from gamehub_patch import windows_profile_payload  # re-exported helper

    def _account_action(hub, body):
        del hub
        if body.get("action", "status") != "status":
            raise ValueError("Unknown account action.")
        account = json.loads(windows_profile_payload())
        return {"account": account}

    gamehub.API.api_account = staticmethod(_account_action)
    gamehub.GET_API.add("account")

    # The bundled handler's POST whitelist does not include wrapper-added API calls.
    _original_make_handler = gamehub.make_handler
    def _make_handler_with_account(hub):
        Handler = _original_make_handler(hub)
        original_post = Handler.do_POST
        def do_POST(self):
            if urllib.parse.urlparse(self.path).path != "/api/account":
                return original_post(self)
            if not self._host_ok():
                self._send(403, b"forbidden", "text/plain")
                return
            try:
                length = min(max(0, int(self.headers.get("Content-Length", "0"))), 1000000)
                raw = self.rfile.read(length) if length else b""
                body = json.loads(raw.decode("utf-8")) if raw else {}
            except (ValueError, UnicodeDecodeError):
                body = {}
            self._api("account", body if isinstance(body, dict) else {})
        Handler.do_POST = do_POST
        return Handler
    gamehub.make_handler = _make_handler_with_account

    patch_js_once("ACT.showProfile = () => showXboxProfile();", "ACT.showProfile = () => showXboxProfile();\nACT.accountSubmit = () => submitGameHubAccount();\nACT.accountMode = () => toggleGameHubAccountMode();\nACT.accountLogout = () => logoutGameHubAccount();", "GameHub account actions")
    patch_js_once("function init() {\n  showXboxStartup();\n  setupXboxDashboard();", "function init() {\n  showXboxStartup();\n  setupXboxDashboard();\n  window.setTimeout(() => loadWindowsAccount(), 0);", "Windows account startup state")

    gamehub.STYLE_CSS += r"""

/* Desktop GameHub account form */
.xb-account-form, .xb-account-active { display:flex; flex-direction:column; align-items:stretch; gap:6px; margin-top:14px; text-align:left; }
.xb-account-form label { margin:8px 0 0; color:#c9c9c9; font:600 12px/1.3 var(--body); letter-spacing:.02em; }
.xb-account-form label:first-child { margin-top:0; }
.xb-account-form input { box-sizing:border-box; width:100%; height:42px; padding:0 14px; border:1px solid rgba(255,255,255,.16); border-radius:8px; background:#222322; color:#f4f4f4; font:400 14px/1 var(--body); outline:none; transition:border-color .15s, box-shadow .15s, background .15s; }
.xb-account-form input::placeholder { color:#777; }
.xb-account-form input:hover { border-color:rgba(255,255,255,.28); }
.xb-account-form input:focus { border-color:var(--accent); background:#262726; box-shadow:0 0 0 3px rgba(var(--accent-rgb),.18); }
#xb-account-confirm-wrap { display:flex; flex-direction:column; gap:6px; margin-top:8px; }
#xb-account-confirm-wrap[hidden] { display:none; }
#xb-account-confirm-wrap label { margin-top:0; }
.xb-account-form .xb-continue, .xb-account-active .xb-continue { width:100%; margin-top:14px; }
.xb-account-error { min-height:16px; margin:4px 0 0; color:#ff7a7a; font:500 12px/1.4 var(--body); text-align:center; }
"""



def apply_support_team_chat(gamehub, patch_js_once) -> None:
    """Add an honest local support-request chat surface.

    No support backend or team endpoint is configured in this project, so
    requests are saved locally and the UI explicitly says that they are not
    delivered to a live team.
    """
    patch_js_once(
        "const TITLES = { home: 'Home', library: 'Library', queue: 'Play Queue', friends: 'Friends & Accounts', apps: 'Apps', system: 'System', settings: 'Settings' };",
        "const TITLES = { home: 'Home', library: 'Library', queue: 'Play Queue', friends: 'Friends & Accounts', support: 'Support', apps: 'Apps', system: 'System', settings: 'Settings' };",
        "support page title",
    )
    patch_js_once(
        "const NAV = [['home', 'home'], ['library', 'grid'], ['queue', 'queue'], ['friends', 'users'], ['apps', 'apps'], ['system', 'pulse'], ['settings', 'sliders']];",
        "const NAV = [['home', 'home'], ['library', 'grid'], ['queue', 'queue'], ['friends', 'users'], ['support', 'users'], ['apps', 'apps'], ['system', 'pulse'], ['settings', 'sliders']];",
        "support navigation",
    )
    patch_js_once(
        "const PAGES = { home: pageHome, library: pageLibrary, queue: pageQueue, friends: pageFriendsAccounts, apps: pageApps, system: pageSystem, settings: pageSettings };",
        "const PAGES = { home: pageHome, library: pageLibrary, queue: pageQueue, friends: pageFriendsAccounts, support: pageSupportChat, apps: pageApps, system: pageSystem, settings: pageSettings };",
        "support page routing",
    )
    patch_js_once(
        "if (e.altKey && /^[1-7]$/.test(e.key)) { go(NAV[+e.key - 1][0]); return; }",
        "if (e.altKey && /^[1-8]$/.test(e.key)) { go(NAV[+e.key - 1][0]); return; }",
        "support keyboard shortcut",
    )
    patch_js_once(
        "const pages = [['home','home','Home'],['library','grid','Library'],['queue','queue','Play Queue'],['apps','apps','Apps'],['system','pulse','System'],['settings','sliders','Settings']];",
        "const pages = [['home','home','Home'],['library','grid','Library'],['queue','queue','Play Queue'],['friends','users','Friends'],['support','users','Support'],['apps','apps','Apps'],['system','pulse','System'],['settings','sliders','Settings']];",
        "support dashboard navigation",
    )

    gamehub.APP_JS += r"""

/* Discord Rich Presence */
const DISCORD_RPC_KEY = 'gamehub_discord_rpc_v1';
let DISCORD_RPC_ENABLED = true;
let DISCORD_RPC_CURRENT_GAME = null;

function loadDiscordRpcSettings() {
  try {
    const saved = JSON.parse(localStorage.getItem(DISCORD_RPC_KEY) || '{}');
    if (saved && typeof saved.enabled === 'boolean') {
      DISCORD_RPC_ENABLED = saved.enabled;
    }
  } catch (error) {
    console.warn('Could not load Discord RPC settings', error);
  }
}

function saveDiscordRpcSettings() {
  try {
    localStorage.setItem(DISCORD_RPC_KEY, JSON.stringify({ enabled: DISCORD_RPC_ENABLED }));
  } catch (error) {
    console.warn('Could not save Discord RPC settings', error);
  }
}

async function updateDiscordPresence(game) {
  if (!DISCORD_RPC_ENABLED) {
    clearDiscordPresence();
    return;
  }
  
  DISCORD_RPC_CURRENT_GAME = game;
  
  if (window.pywebview && window.pywebview.api) {
    try {
      if (game) {
        const details = game.name || game.title || 'Playing a game';
        const state = game.kind ? `via ${game.kind}` : 'In-game';
        const largeImageKey = game.art && game.art.cover ? `game_${game.id}` : 'gamehub_logo';
        const largeImageText = details;
        const smallImageKey = 'gamehub_logo';
        const smallImageText = 'Game Hub';
        
        await window.pywebview.api.discord_rpc_update({
          details: details,
          state: state,
          largeImageKey: largeImageKey,
          largeImageText: largeImageText,
          smallImageKey: smallImageKey,
          smallImageText: smallImageText,
          startTimestamp: Date.now()
        });
      } else {
        await window.pywebview.api.discord_rpc_clear();
      }
    } catch (error) {
      console.warn('Failed to update Discord presence', error);
    }
  }
}

function clearDiscordPresence() {
  if (window.pywebview && window.pywebview.api) {
    try {
      window.pywebview.api.discord_rpc_clear();
    } catch (error) {
      console.warn('Failed to clear Discord presence', error);
    }
  }
  DISCORD_RPC_CURRENT_GAME = null;
}

// Hook into game launch to update presence
const originalLaunch = ACT.launch;
ACT.launch = async (path) => {
  const result = await originalLaunch(path);
  if (result && result.ok !== false) {
    // Find the game that was launched
    const game = state.games.find(g => g.path === path) || state.apps.find(a => a.path === path);
    if (game) {
      updateDiscordPresence(game);
    }
  }
  return result;
};

// Hook into play action from tiles
const originalPlay = ACT.play;
if (originalPlay) {
  ACT.play = async (id) => {
    const game = state.games.find(g => g.id === id) || state.apps.find(a => a.id === id);
    if (game) {
      updateDiscordPresence(game);
    }
    return originalPlay(id);
  };
}

loadDiscordRpcSettings();

/* Local support request history. No network transport is configured. */
const GAMEHUB_SUPPORT_KEY = 'gamehub_support_transcript_v1';
let GAMEHUB_SUPPORT_MESSAGES = [];
try {
  const savedSupport = JSON.parse(localStorage.getItem(GAMEHUB_SUPPORT_KEY) || '[]');
  if (Array.isArray(savedSupport)) GAMEHUB_SUPPORT_MESSAGES = savedSupport
    .filter(item => item && typeof item.text === 'string' && typeof item.time === 'number')
    .slice(-100)
    .map(item => ({ text:item.text.slice(0, 2000), time:item.time }));
} catch (error) {
  console.warn('Could not load the local support transcript', error);
}
function persistSupportTranscript() {
  try {
    localStorage.setItem(GAMEHUB_SUPPORT_KEY, JSON.stringify(GAMEHUB_SUPPORT_MESSAGES.slice(-100)));
    return true;
  } catch (error) {
    console.error('Could not save the support transcript', error);
    toast('Could not save this request on this PC.', true);
    return false;
  }
}
function sendSupportRequest() {
  const field = $('#support-message-input');
  const text = String(field && field.value || '').trim();
  if (!text) { toast('Write a message before saving your request.', true); field?.focus(); return; }
  if (text.length > 2000) { toast('Keep each message under 2,000 characters.', true); return; }
  const previous = GAMEHUB_SUPPORT_MESSAGES;
  GAMEHUB_SUPPORT_MESSAGES = [...previous, { text, time:Date.now() }].slice(-100);
  if (!persistSupportTranscript()) { GAMEHUB_SUPPORT_MESSAGES = previous; return; }
  render();
  requestAnimationFrame(() => $('#support-message-input')?.focus({ preventScroll:true }));
  toast('Request saved on this PC. It has not been sent to a support team.');
}
function clearSupportTranscript() {
  if (!GAMEHUB_SUPPORT_MESSAGES.length || !window.confirm('Clear the support-request history saved on this PC?')) return;
  const previous = GAMEHUB_SUPPORT_MESSAGES;
  GAMEHUB_SUPPORT_MESSAGES = [];
  if (!persistSupportTranscript()) { GAMEHUB_SUPPORT_MESSAGES = previous; return; }
  render();
  toast('Local support history cleared');
}
async function copySupportTranscript() {
  const transcript = GAMEHUB_SUPPORT_MESSAGES
    .map(item => new Date(item.time).toLocaleString() + ' — ' + item.text)
    .join('\\n\\n');
  if (!transcript) { toast('There are no saved messages to copy.', true); return; }
  try {
    await navigator.clipboard.writeText(transcript);
    toast('Transcript copied. You can paste it into a support request.');
  } catch (error) {
    console.warn('Clipboard access unavailable', error);
    toast('Clipboard access is unavailable in this window.', true);
  }
}
function pageSupportChat() {
  const messages = GAMEHUB_SUPPORT_MESSAGES.map(item =>
    '<article class="support-message"><div class="support-message-meta"><b>Your request</b><time datetime="' + new Date(item.time).toISOString() + '">' + esc(new Date(item.time).toLocaleString()) + '</time></div><p>' + esc(item.text).replace(/\\n/g, '<br>') + '</p></article>'
  ).join('');
  const transcript = messages || '<div class="support-empty"><span class="support-empty-icon">' + I('users', 25) + '</span><b>No saved requests yet</b><p>Write down what you need help with. Your request history stays on this PC.</p></div>';
  return '<div class="page support-page"><header class="support-heading"><div><div class="eyebrow">GAME HUB HELP</div><h1>Support</h1><p>Keep a support request and its details together while you troubleshoot.</p></div><span class="support-local-badge">' + I('lock', 14) + ' PRIVATE · THIS PC</span></header>' +
    '<section class="support-status" role="status"><span class="support-status-dot"></span><div><b>Support team chat is not connected</b><p>Messages below are saved locally only. They are not delivered to a support team and replies cannot arrive here yet.</p></div></section>' +
    '<section class="card support-chat-card"><div class="support-chat-top"><div><h2>Your request history</h2><p>' + GAMEHUB_SUPPORT_MESSAGES.length + (GAMEHUB_SUPPORT_MESSAGES.length === 1 ? ' saved message' : ' saved messages') + '</p></div><div class="support-chat-tools">' + (GAMEHUB_SUPPORT_MESSAGES.length ? '<button type="button" class="btn sm" data-act="copySupportTranscript">Copy transcript</button><button type="button" class="btn sm danger" data-act="clearSupportTranscript">Clear</button>' : '') + '</div></div>' +
    '<div class="support-messages" aria-live="polite">' + transcript + '</div>' +
    '<form class="support-compose" data-act="sendSupportRequest"><label for="support-message-input">Describe what you need help with</label><textarea id="support-message-input" maxlength="2000" rows="4" placeholder="Include what you were doing and what happened…"></textarea><div class="support-compose-foot"><small>Up to 2,000 characters · saved on this device</small><button class="btn primary" type="submit">Save request</button></div></form></section>' +
    '<p class="support-privacy-note">Don’t include passwords, payment details, or other sensitive information.</p></div>';
}
ACT.sendSupportRequest = event => { event.preventDefault(); sendSupportRequest(); };
ACT.copySupportTranscript = () => copySupportTranscript();
ACT.clearSupportTranscript = () => clearSupportTranscript();
document.addEventListener('keydown', event => {
  if (event.key === 'Enter' && event.target && event.target.id === 'support-message-input' && !event.shiftKey) {
    event.preventDefault();
    sendSupportRequest();
  }
});
"""

    gamehub.STYLE_CSS += r"""

/* In-app support request / transcript panel. */
.support-page { display:flex; max-width:1040px; flex-direction:column; gap:16px; margin-inline:auto; }
.support-heading { display:flex; align-items:flex-end; justify-content:space-between; gap:18px; }
.support-heading h1 { margin:7px 0 5px; font:800 clamp(26px,3vw,38px)/1.08 var(--display); letter-spacing:-.035em; }
.support-heading p { margin:0; color:var(--text2); }
.support-local-badge { display:flex; flex:none; align-items:center; gap:7px; padding:9px 12px; border:1px solid rgba(155,240,11,.18); border-radius:999px; background:rgba(155,240,11,.07); color:#dfffbd; font:700 9px/1 var(--body); letter-spacing:.08em; }
.support-local-badge svg { width:14px; height:14px; }
.support-status { display:flex; align-items:flex-start; gap:12px; padding:15px 17px; border:1px solid rgba(255,190,85,.24); border-radius:11px; background:rgba(255,175,55,.07); }
.support-status-dot { width:9px; height:9px; flex:none; margin-top:4px; border-radius:50%; background:#ffc56b; box-shadow:0 0 12px rgba(255,190,85,.36); }
.support-status b { color:#ffe1b5; font:700 12px/1.25 var(--body); }
.support-status p { margin:5px 0 0; color:rgba(255,236,207,.72); font:400 11px/1.45 var(--body); }
.support-chat-card { display:flex; min-height:460px; flex-direction:column; gap:14px; padding:18px; }
.support-chat-top { display:flex; align-items:center; justify-content:space-between; gap:12px; padding-bottom:13px; border-bottom:1px solid var(--line); }
.support-chat-top h2 { margin:0; font:700 15px/1.2 var(--body); }
.support-chat-top p { margin:4px 0 0; color:var(--text3); font-size:11px; }
.support-chat-tools { display:flex; flex-wrap:wrap; gap:7px; }
.support-messages { display:flex; min-height:180px; flex:1; flex-direction:column; gap:10px; overflow-y:auto; padding:3px 2px 10px; }
.support-empty { display:grid; flex:1; align-content:center; justify-items:center; gap:8px; padding:30px 18px; color:var(--text2); text-align:center; }
.support-empty-icon { display:grid; width:52px; height:52px; margin-bottom:4px; place-items:center; border:1px solid rgba(155,240,11,.2); border-radius:15px; background:rgba(155,240,11,.08); color:var(--accent); }
.support-empty b { color:var(--text); font-size:13px; }
.support-empty p { max-width:42ch; margin:0; color:var(--text3); font-size:11px; line-height:1.5; }
.support-message { max-width:min(82%,680px); align-self:flex-end; padding:11px 13px; border:1px solid rgba(155,240,11,.18); border-radius:12px 12px 3px 12px; background:linear-gradient(145deg,rgba(155,240,11,.10),rgba(155,240,11,.045)); }
.support-message-meta { display:flex; align-items:center; justify-content:space-between; gap:16px; margin-bottom:6px; }
.support-message-meta b { color:#dfffbd; font:700 10px/1.2 var(--body); }
.support-message-meta time { color:var(--text3); font:400 9px/1.2 var(--body); }
.support-message p { margin:0; color:var(--text); font-size:12px; line-height:1.5; overflow-wrap:anywhere; }
.support-compose { display:flex; flex-direction:column; gap:8px; padding-top:13px; border-top:1px solid var(--line); }
.support-compose label { color:var(--text2); font-size:11px; font-weight:700; }
.support-compose textarea { width:100%; min-height:96px; resize:vertical; padding:12px 13px; border:1px solid var(--line2); border-radius:9px; background:rgba(0,0,0,.18); color:var(--text); font:400 12px/1.5 var(--body); }
.support-compose textarea:focus { border-color:var(--accent); outline:2px solid rgba(var(--accent-rgb),.16); }
.support-compose-foot { display:flex; align-items:center; justify-content:space-between; gap:12px; }
.support-compose-foot small, .support-privacy-note { color:var(--text3); font-size:10px; }
.support-privacy-note { margin:0; text-align:center; }
@media (max-width:620px) {
  .support-heading { align-items:flex-start; flex-direction:column; }
  .support-chat-card { min-height:380px; padding:13px; }
  .support-chat-top { align-items:flex-start; flex-direction:column; }
  .support-chat-tools { width:100%; }
  .support-compose-foot { align-items:flex-start; flex-direction:column; }
  .support-compose-foot .btn { align-self:flex-end; }
  .support-message { max-width:95%; }
}"""
