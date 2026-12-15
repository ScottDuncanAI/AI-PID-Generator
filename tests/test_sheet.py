"""The sheet builder, the drawing check and the build command.

The TK-101 example is the quality gate: it must build with no builder issues,
no drawing findings and no layout findings. The seeded-error tests then prove
that check_drawing catches each kind of mismatch between drawing and model.
"""

import json
import math
import re

import pytest

from conftest import EXAMPLES, three_way_mixing
from pidgen import check_drawing, check_layout, cli, furniture
from pidgen.model import PidModel, load
from pidgen.profile import Profile
from pidgen.sheet import SheetBuilder, _seg_cross, _side_normal
from pidgen.templates import expand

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


#: Rough Helvetica/Arial advance widths, in em, for the text in a balloon: bold capitals, regular digits.
_EM_BOLD = {"I": 0.28, "M": 0.83, "W": 0.94, "O": 0.78, "G": 0.78, "Q": 0.78}
_EM = {c: 0.56 for c in "0123456789"} | {"-": 0.33}


@pytest.mark.parametrize("plc", [False, True])
def test_the_tag_in_a_sis_or_plc_balloon_stays_inside_its_diamond(plc):
    # The SIS diamond sits inside the inner of two squares, and four-letter tags such as LSHH ran across its
    # sides ("PSHH" read as "PSHN" on B-503). The number line was never fitted at all.
    d = load(TK101).model_dump(by_alias=True, exclude_none=True)
    for inst in d["instruments"]:
        if inst["tag"] in ("LSHH-103", "LSLL-104") and plc:
            inst["sis"], inst["location"] = False, "plc"
    model = PidModel.model_validate(d)
    text = SheetBuilder(model, Profile.load(model.profile)).build()
    half = {"bubble-sis": 15.0, "bubble-plc": 18.0}
    found = 0
    for m in re.finditer(r'<g data-instrument="(LS..-10.)" data-at="([\d.]+),([\d.]+)"[^>]*>\s*<g transform="translate'
                         r'\([^)]*\) scale\(([\d.]+)\)" data-symbol="instruments/(bubble-\w+)"', text):
        tag, cx, cy, s = m.group(1), float(m.group(2)), float(m.group(3)), float(m.group(4))
        assert m.group(5) == ("bubble-plc" if plc else "bubble-sis")
        reach = half[m.group(5)] * s - 0.75 * s - 1.0      # to the inside of the diamond's stroke, 1 clear
        lines = re.findall(r'<text x="[\d.]+" y="([\d.]+)" font-size="([\d.]+)"( font-weight="bold")?[^>]*'
                           r'data-inside="1">([^<]*)</text>', text[m.end():m.end() + 800])[:2]
        assert [t for *_, t in lines] == tag.split("-")
        for y, size, bold, t in lines:
            y, size = float(y) - cy, float(size)
            w = sum((_EM_BOLD.get(c, 0.72) if bold else _EM.get(c, 0.67)) for c in t) * size
            assert w / 2 + max(abs(y), abs(y - 0.72 * size)) <= reach, (tag, t, size)
            assert size >= 7.0, (tag, t, size)
        found += 1
    assert found == 2


def _bonnets(text):
    """Where the bonnet of each relief valve on the sheet points, as a unit vector: the symbol's 'up'."""
    found = {}
    for m in re.finditer(r'data-kind="psv"[^>]*data-tag="([^"]+)">\s*<g transform="matrix\(([^)]*)\)"', text):
        a, b, c, d, _, _ = (float(v) for v in m.group(2).split(","))
        found[m.group(1)] = (round(-c), round(-d))
    return found


@pytest.mark.parametrize("station", [False, True])
def test_a_relief_valve_off_a_nozzle_facing_down_is_not_drawn_upside_down(station, tmp_path):
    # Thermal relief off the bottom of a drum (as on the CT-601 exchangers): the inlet used to run straight
    # down into the valve, which then hung from it with its bonnet down. One nozzle each side of the centre.
    def psv(tag):
        if station:
            return {"use": "psv_station", "tag": tag, "set_pressure_barg": 5}
        return {"kind": "psv", "tag": tag, "set_pressure_barg": 5}
    d = {"project": "t", "title": "T-1 test", "fluids": [{"id": "W", "name": "Water", "phase": "liquid"}],
         "equipment": [{"tag": "V-1", "kind": "vessel", "name": "Drum", "contents": "W", "at": [900, 700],
                        "relief": "none: test",
                        "nozzles": [{"id": f"R{k}", "service": "relief", "side": "down", "pos": pos, "size": 0.75}
                                    for k, pos in ((1, 0.15), (2, 0.85))]}],
         "lines": [{"seq": f"10{k}", "size": 0.75, "service": "P", "spec": "A1A", "fluid": "W",
                    "from": f"V-1:R{k}", "to": "open:Drain hub", "items": [psv(f"PSV-{k}")],
                    "layout": {"end": [None, 1300], "end_dir": "down"}} for k in (1, 2)]}
    model = expand(PidModel.model_validate(d))
    profile = Profile.load(model.profile)
    b = SheetBuilder(model, profile)
    svg = tmp_path / "sheet.svg"
    b.save(svg)
    # on its side, turned out from under the drum: bonnet left of the centre, right of it
    assert _bonnets(svg.read_text(encoding="utf-8")) == {"PSV-1": (-1, 0), "PSV-2": (1, 0)}
    assert b.issues == []
    assert check_drawing.check(model, svg, profile) == []
    assert check_layout.find(str(svg))[0] == []


def test_layout_check_catches_a_relief_valve_upside_down(tmp_path):
    from pidgen import symbols

    def sheet(matrix):
        svg = tmp_path / "psv.svg"
        svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 400">'
                       f'<g transform="matrix({matrix})">{symbols.place("valves/relief-psv")}</g></svg>',
                       encoding="utf-8")
        return [f for f in check_layout.find(str(svg))[0] if "upside down" in f]

    assert not sheet("1,0,0,1,170,150")         # as drawn: upright
    assert not sheet("0,1,-1,0,230,170")        # on its side, bonnet to the right
    assert sheet("-1,0,0,-1,230,250")           # turned half round: bonnet down


def test_a_trip_and_a_control_signal_land_apart_on_one_actuator_or_machine(tmp_path):
    # A trip and a controller output into the same fan motor (CT-601) ran down the same last stretch into the
    # one signal point, and read as a single arrow. Here LIC-101 also drives P-101A, which I-102 trips, and
    # I-101 also closes LV-101, which LIC-101 drives.
    d = load(TK101).model_dump(by_alias=True, exclude_none=True)
    next(lp for lp in d["loops"] if lp["id"] == "L-101")["final"].append("P-101A")
    next(il for il in d["interlocks"] if il["id"] == "I-101")["effects"].append("LV-101")
    model = PidModel.model_validate(d)
    b = SheetBuilder(model, Profile.load(model.profile))
    svg = tmp_path / "sheet.svg"
    b.save(svg)
    text = svg.read_text(encoding="utf-8")
    for tag in ("LV-101", "P-101A"):
        ends = [tuple(float(v) for v in re.findall(r"-?[\d.]+", m)[-2:])
                for m in re.findall(rf'data-to="{tag}">\s*<path d="([^"]+)"', text)]
        assert len(ends) == 2
        assert abs(ends[0][0] - ends[1][0]) + abs(ends[0][1] - ends[1][1]) > 14, (tag, ends)
    findings, _ = check_layout.find(str(svg))
    assert not [f for f in findings if "merged" in f or "lands on nothing" in f]


def test_layout_check_catches_two_signals_merged_into_one_actuator(tmp_path):
    from pidgen import symbols
    valve = symbols.compose("valves/bodies/globe", "valves/actuators/diaphragm")
    def sheet(x2):
        svg = tmp_path / "merged.svg"
        svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 400">'
                       f'<g transform="translate(176,200)">{valve}</g>'
                       '<g data-loop="L-1" data-from="LIC-1" data-to="LV-1"><path d="M 100,100 L 200,100 L 200,200" '
                       'stroke="#000" stroke-dasharray="7,5.5" fill="none" marker-end="url(#aSig)"/></g>'
                       f'<g data-interlock-signal="I-1" data-from="I-1" data-to="LV-1"><path d="M 300,120 L {x2},120 '
                       f'L {x2},200" stroke="#000" stroke-dasharray="7,5.5" fill="none" marker-end="url(#aSig)"/></g>'
                       '</svg>', encoding="utf-8")
        return [f for f in check_layout.find(str(svg))[0] if "merged" in f]

    assert sheet(200)                                  # the trip runs down the controller's last stretch
    assert not sheet(216)                              # each lands on its own point


@pytest.mark.parametrize("box", [None, (90, 160), (24, 60)])
def test_a_vessel_tag_sits_on_the_shell(tmp_path, box):
    # The tag was centred on the symbol's box, which on a vertical vessel runs on past the shell for the side
    # nozzles, so it sat off to one side; on a small vessel (a membrane expansion vessel) it crossed the wall.
    d = load(TK101).model_dump(by_alias=True, exclude_none=True)
    if box:
        next(e for e in d["equipment"] if e["tag"] == "TK-101")["box"] = list(box)
    model = PidModel.model_validate(d)
    b = SheetBuilder(model, Profile.load(model.profile))
    text = b.build()
    m = re.search(r'<text x="([\d.]+)" y="[\d.]+" font-size="([\d.]+)"[^>]*data-equipment-tag="TK-101"', text)
    x, size = float(m.group(1)), float(m.group(2))
    sx0, _, sx1, _ = b.eq_shell["TK-101"]
    assert x == pytest.approx((sx0 + sx1) / 2, abs=0.1)
    assert size >= 11                                       # however narrow the shell, the tag stays readable
    assert size == 11 or len("TK-101") * size * 0.6 <= sx1 - sx0 - 12 + 0.5


def _vents_and_drains(lines, assemblies=()):
    d = {"project": "t", "title": "t", "fluids": [{"id": "W", "name": "Water", "phase": "liquid"}],
         "profile": "isa-ansi-d", "instruments": [{"tag": "LT-1", "location": "field"}], "lines": lines,
         "assemblies": list(assemblies),
         "equipment": [{"tag": "V-1", "kind": "vessel", "name": "Drum", "at": [900, 700], "contents": "W",
                        "nozzles": [{"id": "N1", "service": "inlet", "side": "up"},
                                    {"id": "N2", "service": "outlet", "side": "down"},
                                    {"id": "N3", "service": "inlet", "side": "right", "pos": 0.1}]}]}
    model = expand(PidModel.model_validate(d))
    b = SheetBuilder(model, Profile.load(model.profile))
    b.build()
    return {pl.item.role: b.side_dir[id(pl)] for pls in b.placed.values() for pl in pls
            if pl.item.role in ("vent", "drain") and abs(pl.f[1]) < 0.5}, b.issues


@pytest.mark.parametrize("flip", [None, "horizontal", True])
def test_a_vent_points_up_and_a_drain_down_on_a_flipped_line(flip):
    # Flipping a line's branches turned its vent down and its drain up, so each read as the other.
    layout = {"start": [1300, 400], "end": [2100, 400], **({"flip": flip} if flip else {})}
    dirs, _ = _vents_and_drains([{"seq": "102", "size": 2, "service": "PW", "spec": "A1A", "fluid": "W",
                                  "from": "bl:In", "to": "bl:Out", "layout": layout,
                                  "items": [{"kind": "valve", "role": "drain"}, {"kind": "valve", "role": "vent"}]}])
    assert dirs["vent"][1] == -1 and dirs["drain"][1] == 1


@pytest.mark.parametrize("flip", [None, "horizontal", True])
def test_the_vent_on_a_level_bridle_never_points_down(flip):
    # The vent on the top run of a bridle pointed down when the bridle's layout was flipped, or when a line
    # ran above it. With no room above, it stays up and the builder says so.
    br = {"use": "level_bridle", "equipment": "V-1", "side": "right", "top": "L1", "bottom": "L2",
          "top_pos": 0.2, "lt": "LT-1", "lg": "LG-1", "spec": "A1A", "service": "PW", "seq": "110"}
    if flip:
        br["layout"] = {"start_dir": "right", "end_dir": "left", "flip": flip}
    line = {"size": 2, "service": "PW", "spec": "A1A", "fluid": "W"}
    dirs, issues = _vents_and_drains([{"seq": "101", **line, "from": "bl:Feed", "to": "V-1:N1"},
                                      {"seq": "102", **line, "from": "V-1:N2", "to": "bl:Out"},
                                      {"seq": "103", **line, "from": "bl:Return", "to": "V-1:N3"}], [br])
    assert dirs["vent"][1] == -1
    if not flip:
        assert any("no clear side" in i for i in issues)   # line 103 runs just above the vent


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


@pytest.mark.parametrize("location, sis", [("field", False), ("dcs", False), ("plc", False), ("dcs", True)])
def test_a_function_block_meets_a_square_balloon_at_its_corner(tmp_path, location, sis):
    # The block tucked 6 into the corner of the balloon's box: on a circle that corner is empty, but a square
    # frame (shared display, PLC, SIS) fills it, and the white block hid the frame's corner (TY-103).
    d = load(TK101).model_dump(by_alias=True, exclude_none=True)
    fic = next(i for i in d["instruments"] if i["tag"] == "FIC-201")
    fic.update(function="f(x)", location=location, sis=sis)
    model = PidModel.model_validate(d)
    svg = tmp_path / "sheet.svg"
    SheetBuilder(model, Profile.load(model.profile)).save(svg)
    placed = check_layout.collect(str(svg))[0]
    bx = next(p["box"] for p in placed if p["owner"] == "instrument:FIC-201" and p["id"].startswith("instruments/"))
    c = ((bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2)
    m = re.search(r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)"[^>]*data-function="f\(x\)"',
                  svg.read_text(encoding="utf-8"))
    x0, y0 = float(m.group(1)), float(m.group(2))
    x1, y1 = x0 + float(m.group(3)), y0 + float(m.group(4))
    near = (min(max(c[0], x0), x1) - c[0], min(max(c[1], y0), y1) - c[1])      # the block's point nearest the centre
    if location == "field":
        assert math.hypot(*near) > 26                                          # off the circle
    else:
        assert abs(near[0]) >= 26 - 0.01 and abs(near[1]) >= 26 - 0.01        # off the square
    assert not [f for f in check_layout.find(str(svg))[0] if "function block" in f]


def test_layout_check_catches_a_function_block_over_a_balloon(tmp_path):
    from pidgen import symbols

    def sheet(balloon, at):
        svg = tmp_path / "fn.svg"
        svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 400">'
                       f'<g transform="translate(185,185)">{symbols.place(balloon)}</g>'
                       f'<rect x="{at}" y="{at}" width="20" height="20" fill="#ffffff" stroke="#000" '
                       'data-function="f(x)"/></svg>', encoding="utf-8")
        return [f for f in check_layout.find(str(svg))[0] if "function block" in f]

    assert sheet("instruments/bubble-dcs", 170)            # over the corner of the square frame
    assert not sheet("instruments/bubble-dcs", 165)        # meeting it corner to corner
    assert not sheet("instruments/bubble-field", 170)      # in the empty corner beside a circle
