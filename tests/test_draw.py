"""The drawing engine carried over from the PFD generator still draws a clean sheet."""

import sys

import pytest

from pidgen import check_layout, draw
from pidgen.draw import PID


def test_small_sheet_draws_and_passes_layout_check(tmp_path):
    d = PID(1400, 940)
    d.title("SMOKE TEST", "pidgen scaffold")
    p = d.pump(700, 760, "P-101")
    v = d.vessel(300, 300, 460, 620)
    d.route(v["bottom"], p["suction"])
    out = tmp_path / "smoke.svg"
    d.save(str(out))
    text = out.read_text(encoding="utf-8")
    assert text.startswith("<svg") or text.startswith("<?xml")
    assert "P-101" in text
    assert check_layout.check(str(out)) == 0  # returns the number of findings


@pytest.fixture
def no_browser(tmp_path, monkeypatch):
    """A machine with no browser in the usual folders and none on PATH."""
    monkeypatch.delenv(draw.CHROME_ENV, raising=False)
    for var in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
        monkeypatch.setenv(var, str(tmp_path / var))
    monkeypatch.setattr(draw.shutil, "which", lambda name: None)
    return tmp_path


def _touch(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"")
    return str(path)


def test_chrome_is_where_pidgen_chrome_says(no_browser, monkeypatch):
    exe = _touch(no_browser / "portable" / "chrome-headless-shell.exe")
    monkeypatch.setenv(draw.CHROME_ENV, exe)
    assert draw._chrome() == exe


def test_chrome_installed_for_this_user_only_is_found(no_browser):
    # Chrome installed without administrator rights goes under %LOCALAPPDATA%, not Program Files.
    exe = _touch(no_browser / "LOCALAPPDATA" / "Google" / "Chrome" / "Application" / "chrome.exe")
    assert draw._chrome() == exe


def test_a_browser_on_path_is_found(no_browser, monkeypatch):
    monkeypatch.setattr(draw.os.path, "isfile", lambda p: False)   # nothing in the usual folders
    monkeypatch.setattr(draw.shutil, "which", lambda name: "/opt/edge/msedge" if name == "msedge" else None)
    assert draw._chrome() == "/opt/edge/msedge"


def test_render_with_nothing_to_render_names_the_variable(no_browser, monkeypatch):
    for mod in ("cairosvg", "svglib", "svglib.svglib"):
        monkeypatch.setitem(sys.modules, mod, None)   # importing it fails, as when it is not installed
    with pytest.raises(RuntimeError, match=draw.CHROME_ENV):
        draw.render(str(no_browser / "sheet.svg"), str(no_browser / "sheet.png"))
