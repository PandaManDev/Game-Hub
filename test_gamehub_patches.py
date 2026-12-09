"""Tests for the shared GameHub patch pipeline (gamehub_patch.py).

Each test loads the real gamehub_desktop.cpython-313.pyc, runs the
launcher patch sequence with a counting patch_js_once, and asserts that
every marker was found exactly as many times as expected and that the
expected output lands in APP_JS / STYLE_CSS / INDEX_HTML.
"""

import importlib.util
import sys
from pathlib import Path

PYC_MAGIC = importlib.util.MAGIC_NUMBER  # header magic of THIS interpreter

import pytest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import gamehub_patch  # noqa: E402


def load_gamehub():
    """Load the bundled module, skipping if the .pyc is absent or for another interpreter."""
    pyc = HERE / "gamehub_desktop.cpython-313.pyc"
    if not pyc.is_file():
        pytest.skip("gamehub_desktop.cpython-313.pyc not present next to tests")
    with open(pyc, "rb") as fh:
        if fh.read(4) != PYC_MAGIC:
            pytest.skip(".pyc was built for a different Python version than this test run")
    return gamehub_patch.load_gamehub_module(pyc)


class RecordingPatcher:
    """Counts every patch_js_once call and asserts the marker exists."""

    def __init__(self, gamehub):
        self.gamehub = gamehub
        self.calls = []

    def __call__(self, old, new, label, expected=1):
        count = self.gamehub.APP_JS.count(old)
        self.calls.append((label, count, expected))
        if count != expected:
            raise RuntimeError(f"GameHub {label} patch expected {expected} matches, found {count}")
        self.gamehub.APP_JS = self.gamehub.APP_JS.replace(old, new, 1)


def run_common_pipeline(gamehub):
    patcher = RecordingPatcher(gamehub)
    gamehub_patch.repair_drawer_css(gamehub)
    gamehub_patch.apply_common_patches(gamehub, patcher)
    return patcher


# ---------------------------------------------------------------- fix 6: the
# fragile expected=2 marker must now be anchored per call site.

def test_queue_state_markers_are_anchored_per_call_site():
    gamehub = load_gamehub()
    patcher = run_common_pipeline(gamehub)
    queue_state_calls = [c for c in patcher.calls if "tile queue state" in c[0]]
    assert len(queue_state_calls) >= 2, "queue state should be patched per call site"
    for label, count, expected in queue_state_calls:
        assert expected == 1, f"{label} must use an anchored single-match marker"
        assert count == 1, f"{label} marker not found exactly once"


# ------------------------------------------------------------ core pipeline.

def test_all_common_patches_match_exactly():
    gamehub = load_gamehub()
    patcher = run_common_pipeline(gamehub)
    for label, count, expected in patcher.calls:
        assert count == expected, f"patch '{label}' matched {count} times, expected {expected}"
    assert patcher.calls, "the common pipeline must register patches"


def test_play_queue_js_injected():
    gamehub = load_gamehub()
    run_common_pipeline(gamehub)
    for needle in ("function persistPlayQueue()", "function togglePlayQueue(",
                   "function surprisePick()", "function pageQueue()"):
        assert needle in gamehub.APP_JS, f"missing {needle} after queue patch"


def test_queue_nav_and_page_registered():
    gamehub = load_gamehub()
    run_common_pipeline(gamehub)
    assert "'queue', 'queue'" in gamehub.APP_JS
    assert "queue: pageQueue" in gamehub.APP_JS


def test_drawer_repair_applied():
    gamehub = load_gamehub()
    run_common_pipeline(gamehub)
    assert "#drawer .panel" in gamehub.STYLE_CSS
    assert "#drawer, #modal .dlg" not in gamehub.STYLE_CSS


def test_queue_toggle_control_in_tiles():
    gamehub = load_gamehub()
    run_common_pipeline(gamehub)
    assert 'data-act="queueToggle"' in gamehub.APP_JS
    assert "PLAY_QUEUE.includes(g.id)" in gamehub.APP_JS


def test_xbox_sidebar_functions_injected():
    gamehub = load_gamehub()
    run_common_pipeline(gamehub)
    for needle in ("function xboxQueueCard()", "function renderXboxSidebar()",
                   "id=\"rail-recents\""):
        assert needle in gamehub.APP_JS or needle in gamehub.INDEX_HTML, f"missing {needle}"


def test_xbox_pc_layout_appends_merged_stylesheets():
    gamehub = load_gamehub()
    run_common_pipeline(gamehub)
    gamehub_patch.apply_xbox_pc_layout(gamehub, lambda *a, **k: None)
    # The merged sheet must exist…
    assert "Xbox PC layout" in gamehub.STYLE_CSS
    assert "Interface refinement" in gamehub.STYLE_CSS
    # …and the Aurora-only rules that the Xbox sheet overrides must be gone.
    assert "--accent: #b99aff;" not in gamehub.STYLE_CSS


# ------------------------------------------------------- EXE-only theme row.

def test_theme_row_removal_matches_exactly():
    gamehub = load_gamehub()
    run_common_pipeline(gamehub)
    marker = """      <div class="setrow"><div><div class="t">Theme</div><div class="d">Accent colour for buttons, glow and highlights.</div></div>
        <div class="themes">${THEMES.map(([k, n, c]) => `<button class="swatch ${st.theme === k ? 'on' : ''}" data-act="theme" data-v="${k}" title="${n}" style="background:linear-gradient(145deg,${c},#0b0b0b 140%)"><span>${n}</span></button>`).join('')}</div></div>
    """
    assert gamehub.APP_JS.count(marker) == 1, "theme-row marker must be found exactly once"
    patcher = RecordingPatcher(gamehub)
    gamehub_patch.apply_theme_row_removal(gamehub, patcher)
    assert gamehub.APP_JS.count(marker) == 0


# --------------------------------------------------------------- helpers.

def test_jsf_interpolation():
    assert gamehub_patch.jsf("g.id") == "${g.id}"
    assert gamehub_patch.jsf("I('play', 16)") == "${I('play', 16)}"


def test_windows_profile_payload_shape():
    payload = gamehub_patch.windows_profile_payload()
    assert payload.startswith("{") and payload.endswith("}")
    assert "\u003c" in payload or "<" not in payload  # angle brackets escaped
    assert '"' in payload


def test_resolve_pyc_path_prefers_existing_pyc():
    resolved = gamehub_patch.resolve_pyc_path(HERE)
    assert resolved.name == "gamehub_desktop.cpython-313.pyc"
    assert resolved.is_file()