"""The sheet builder, the drawing check and the build command.

The TK-101 example is the quality gate: it must build with no builder issues,
no drawing findings and no layout findings. The seeded-error tests then prove
that check_drawing catches each kind of mismatch between drawing and model.
"""

import json
import re

import pytest

from conftest import EXAMPLES, three_way_mixing
from pidgen import check_drawing, check_layout, cli, furniture
from pidgen.model import PidModel, load
from pidgen.profile import Profile
from pidgen.sheet import SheetBuilder, _seg_cross, _side_normal

TK101 = EXAMPLES / "tk101" / "model.json"


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    model = load(TK101)
    profile = Profile.load(model.profile)
    b = SheetBuilder(model, profile)
    svg = tmp_path_factory.mktemp("tk101") / "sheet.svg"
    b.save(svg)
    return model, profile, b, svg


# ------------------------------------------------------------ the quality gate

def test_tk101_builds_with_no_builder_issues(built):
    _, _, b, _ = built
    assert b.issues == []


def test_tk101_drawing_matches_model(built):
    model, profile, _, svg = built
    assert check_drawing.check(model, svg, profile) == []


def test_tk101_passes_layout_check(built):
    _, _, _, svg = built
    findings, _ = check_layout.find(str(svg))
    assert findings == []


def test_every_line_item_is_drawn_and_tagged(built):
    model, _, _, svg = built
    text = svg.read_text(encoding="utf-8")
    for ln in model.lines:
        assert f'data-line="{ln.seq}" data-role="pipe"' in text
        for i, it in enumerate(ln.items):
            assert f'data-line="{ln.seq}" data-item="{i}" data-kind="{it.kind}"' in text


def test_line_crossings_are_hopped(built):
    _, _, _, svg = built
    # 1004 rises through the 1002 suction header: the header hops over it.
    assert re.search(r'<g data-line="1002"[^>]*>\s*<path[^>]* d="[^"]* A 12 12 ', svg.read_text(encoding="utf-8"))


# ------------------------------------------------------------ seeded errors

def _tamper(svg, tmp_path, old, new, count=1):
    text = svg.read_text(encoding="utf-8")
    assert old in text, old
    out = tmp_path / "tampered.svg"
    out.write_text(text.replace(old, new, count), encoding="utf-8")
    return out


def _codes(model, svg, profile):
    return {f.rule for f in check_drawing.check(model, svg, profile)}


def test_missing_item_is_caught(built, tmp_path):
    model, profile, _, svg = built
    bad = _tamper(svg, tmp_path, 'data-line="1004" data-item="2" data-kind="check_valve"',
                  'data-line="1004" data-item="99" data-kind="check_valve"')
    assert "DRW-03" in _codes(model, bad, profile)


def test_item_drawn_as_the_wrong_kind_is_caught(built, tmp_path):
    model, profile, _, svg = built
    bad = _tamper(svg, tmp_path, 'data-line="1004" data-item="2" data-kind="check_valve"',
                  'data-line="1004" data-item="2" data-kind="valve"')
    assert "DRW-03" in _codes(model, bad, profile)


def test_item_off_its_line_is_caught(built, tmp_path):
    model, profile, _, svg = built
    text = svg.read_text(encoding="utf-8")
    m = re.search(r'(data-line="1004" data-item="3" data-kind="valve" [^>]*data-at=")([\d.]+),([\d.]+)"', text)
    x, y = float(m.group(2)), float(m.group(3))
    moved = f'{m.group(1)}{x + 40:.1f},{y + 40:.1f}"'   # off both axes, so off any orthogonal run
    bad = _tamper(svg, tmp_path, m.group(0), moved)
    assert "DRW-04" in _codes(model, bad, profile)


def test_items_out_of_order_are_caught(built, tmp_path):
    model, profile, _, svg = built
    text = svg.read_text(encoding="utf-8")
    m = re.search(r'data-line="2003" data-item="5" data-kind="valve" data-s="([\d.]+)"', text)
    bad = _tamper(svg, tmp_path, m.group(0), m.group(0).replace(f'data-s="{m.group(1)}"', 'data-s="1.0"'))
    assert "DRW-04" in _codes(model, bad, profile)


def test_wrong_line_number_is_caught(built, tmp_path):
    model, profile, _, svg = built
    bad = _tamper(svg, tmp_path, '>3"-PL-1001-B1A-IH<', '>3"-PL-1010-B1A-IH<')
    assert "DRW-05" in _codes(model, bad, profile)


def test_missing_loop_signal_is_caught(built, tmp_path):
    model, profile, _, svg = built
    bad = _tamper(svg, tmp_path, 'data-from="LIC-101" data-to="LV-101"', 'data-from="LIC-101" data-to="XX"')
    assert "DRW-07" in _codes(model, bad, profile)


def test_missing_connector_is_caught(built, tmp_path):
    model, profile, _, svg = built
    bad = _tamper(svg, tmp_path, 'data-connector="2001:from"', 'data-connector="2001:nowhere"')
    assert "DRW-02" in _codes(model, bad, profile)


def test_line_that_misses_its_nozzle_is_caught(built, tmp_path):
    model, profile, _, svg = built
    text = svg.read_text(encoding="utf-8")
    m = re.search(r'data-port="TK-101:N1" data-at="([\d.]+),([\d.]+)"', text)
    bad = _tamper(svg, tmp_path, m.group(0), f'data-port="TK-101:N1" data-at="{float(m.group(1)) + 30:.1f},{m.group(2)}"')
    assert "DRW-02" in _codes(model, bad, profile)


def test_wrong_drawing_number_is_caught(built, tmp_path):
    model, profile, _, svg = built
    bad = _tamper(svg, tmp_path, 'data-title-field="drawing">P&amp;ID-101<', 'data-title-field="drawing">P&amp;ID-102<')
    assert "DRW-10" in _codes(model, bad, profile)


def test_missing_instrument_is_caught(built, tmp_path):
    model, profile, _, svg = built
    bad = _tamper(svg, tmp_path, 'data-instrument="PT-102"', 'data-instrument="PT-999"')
    assert "DRW-06" in _codes(model, bad, profile)


# ------------------------------------------------------------ pieces

def test_zones_follow_ansi_convention():
    g = furniture.Geometry()
    x0, y0, x1, y1 = g.frame
    assert g.zone_of(x0 + 5, y0 + 5) == "D8"     # top left
    assert g.zone_of(x1 - 5, y1 - 5) == "A1"     # bottom right
    for z in ("A1", "B4", "C7", "D8"):
        assert g.zone_of(*g.zone_center(z)) == z


def test_side_normal_flip_modes():
    right, down = (1.0, 0.0), (0.0, 1.0)
    assert _side_normal(right, False) == (0.0, -1.0)
    assert _side_normal(right, True) == (0.0, 1.0)
    assert _side_normal(right, "vertical") == (0.0, -1.0)
    assert _side_normal(down, "vertical") == (1.0, 0.0)
    assert _side_normal(down, "horizontal") == (-1.0, 0.0)


def test_segment_crossing():
    assert _seg_cross((0, 0), (10, 0), (5, -5), (5, 5)) == (5, 0)
    assert _seg_cross((0, 0), (10, 0), (10, -5), (10, 5)) is None   # at an end: a tee, not a crossing
    assert _seg_cross((0, 0), (10, 0), (0, 1), (10, 1)) is None     # parallel


def test_a_line_ends_on_the_third_port_of_a_three_way_valve(tmp_path):
    # Port C used to be drawn open: no line could reach it, so a mixing line ended on a tee after the valve.
    model = three_way_mixing()
    profile = Profile.load(model.profile)
    svg = tmp_path / "sheet.svg"
    SheetBuilder(model, profile).save(svg)
    text = svg.read_text(encoding="utf-8")
    valve = re.search(r'data-at="([-\d.]+),([-\d.]+)" data-tag="FV-201" data-port-c="([-\d.]+),([-\d.]+)"', text)
    assert valve, "FV-201 is drawn with no port C"
    x, y, cx, cy = (float(v) for v in valve.groups())
    end = re.search(r'<g data-line="2002" data-role="pipe"[^>]*data-end="([^"]+)"', text).group(1)
    assert end == f"{cx:.1f},{cy:.1f}"
    assert cx == x and cy > y   # below the run, away from the actuator above it
    assert check_drawing.check(model, svg, profile) == []
    assert check_layout.find(str(svg))[0] == []
    # and a line that misses port C is caught
    moved = _tamper(svg, tmp_path, f'data-end="{end}"', f'data-end="{cx + 40:.1f},{cy:.1f}"')
    assert "DRW-02" in _codes(model, moved, profile)


@pytest.mark.parametrize("tag, drawn", [("LT-101", True), ("PDT-999", False)])
def test_a_second_tap_on_a_nozzle_runs_its_lead_or_says_why_not(tag, drawn):
    # Nozzle taps were placed after the second leads were run, so a second tap on a nozzle was dropped unsaid.
    d = load(TK101).model_dump(by_alias=True, exclude_none=True)
    tank = next(e for e in d["equipment"] if e["tag"] == "TK-101")
    tank["nozzles"].append({"id": "N16", "service": "instrument", "side": "right", "pos": 0.58,
                            "items": [{"kind": "tap", "tag": tag, "root": "ball", "second_tap": True}]})
    model = PidModel.model_validate(d)
    b = SheetBuilder(model, Profile.load(model.profile))
    text = b.build()
    assert (f'data-impulse="{tag}"' in text) == drawn
    assert any(f"second tap of {tag}" in x for x in b.issues) != drawn


def test_null_layout_coordinate_lines_up_with_the_other_end(built):
    model, _, b, _ = built
    leg = b.legs["2001"][0]
    assert leg[0][1] == pytest.approx(leg[-1][1])   # starts level with nozzle N3, so it runs straight in


def test_rotated_labels_are_boxed_vertically(tmp_path):
    svg = tmp_path / "rot.svg"
    svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 400">'
                   '<path d="M 200,50 L 200,350" stroke="#000" stroke-width="2" fill="none"/>'
                   '<text x="180" y="200" font-size="12" text-anchor="middle" '
                   'transform="rotate(-90 180 200)">3"-PL-1001-B1A</text></svg>', encoding="utf-8")
    findings, _ = check_layout.find(str(svg))
    assert not any("label under a line" in f for f in findings)


def test_build_command_writes_sheet_and_review(tmp_path):
    rc = cli.build(TK101, tmp_path, render=False)
    assert rc == 0
    assert (tmp_path / "PID-101.svg").exists()
    review = (tmp_path / "review.md").read_text(encoding="utf-8")
    assert "## P&ID-101" in review
    assert "Assumptions register" in review
    assert "XV-103" in review       # its CV-02 basis is in the register


def test_build_command_counts_blocking_findings(tmp_path):
    d = json.loads(TK101.read_text(encoding="utf-8"))
    # A gate valve used to throttle steam: a VLV-02 error, which must count as blocking.
    steam = next(ln for ln in d["lines"] if ln["seq"] == "2001")
    steam["items"].append({"kind": "valve", "type": "gate", "role": "throttle"})
    m = tmp_path / "model.json"
    m.write_text(json.dumps(d), encoding="utf-8")
    assert cli.build(m, tmp_path / "out", render=False) >= 1


@pytest.mark.parametrize("text, stem", [
    ("P&ID-101", "PID-101"),             # the names the examples ship with do not change
    ("PID-603", "PID-603"),
    ("Kølevand", "Kolevand"),            # æ, ø and å used to vanish: "Klevand"
    ("Ærø-Å1", "AEro-AA1"),
    ("Vérin à gaz", "Verinagaz"),
    ("ø & å", "oaa"),
    ("—", "sheet"),
])
def test_file_names_spell_out_letters_instead_of_dropping_them(text, stem):
    assert cli._file_stem(text) == stem


def test_build_names_files_after_a_title_with_danish_letters(tmp_path):
    d = json.loads(TK101.read_text(encoding="utf-8"))
    d["title"] = "Kølevandstank TK-101"
    m = tmp_path / "model.json"
    m.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    cli.build(m, tmp_path / "out", render=False)
    assert (tmp_path / "out" / "Kolevandstank.dexpi.xml").exists()
