"""The deliverables made from the model: DEXPI, the lists and the PDF set.

Each is generated from the same model as the sheets, so these tests check that
what the model says shows up in each, and that the DEXPI file validates.
"""

import csv
import re

import pytest
from lxml import etree

from conftest import EXAMPLES, three_way_mixing
from pidgen import cli, lists, pdf, sheets
from pidgen.dexpi import map_model
from pidgen.model import load
from pidgen.profile import Profile

TK101 = EXAMPLES / "tk101" / "model.json"
C201 = EXAMPLES / "c201" / "model.json"


def _setup(path):
    model = load(path)
    return model, Profile.load(model.profile)


@pytest.fixture(scope="module")
def c201_export():
    model, profile = _setup(C201)
    return model, profile, map_model.export(model, profile)


@pytest.mark.parametrize("path", [TK101, C201])
def test_examples_export_valid_dexpi(path):
    model, profile = _setup(path)
    ex = map_model.export(model, profile)
    assert ex.validation.ok, ex.report()


def _objects(xml, cls):
    root = etree.fromstring(xml)
    return [o for o in root.iter("Object") if o.get("type", "").endswith(cls)]


def _data(obj, prop):
    for d in obj.findall("Data"):
        if d.get("property") == prop:
            return "".join(d.itertext()).strip()
    return None


def test_dexpi_carries_every_equipment_tag_and_line_number(c201_export):
    model, profile, ex = c201_export
    root = etree.fromstring(ex.xml)
    tags = {"".join(d.itertext()).strip() for d in root.iter("Data") if d.get("property") == "TagName"}
    assert {e.tag for e in model.equipment} <= tags
    numbers = {_data(o, "LineNumber") for o in _objects(ex.xml, "PipingNetworkSystem")}
    assert {profile.line_number(ln) for ln in model.lines} <= numbers


def test_dexpi_pairs_connectors_like_the_drawing(c201_export):
    model, profile, ex = c201_export
    views = sheets.split(model, profile)
    line_pairs = {c.id for v in views for c in v.connectors if c.kind == "line"}
    signal_pairs = {c.id for v in views for c in v.connectors if c.kind == "signal"}
    assert len(_objects(ex.xml, "PipeOffPageConnectorObjectReference")) == 2 * len(line_pairs)
    assert len(_objects(ex.xml, "SignalOffPageConnectorObjectReference")) == 2 * len(signal_pairs)
    outs = {_data(o, "PipeConnectorNumber") for o in _objects(ex.xml, "FlowOutPipeOffPageConnector")}
    assert line_pairs <= outs


def test_dexpi_spec_break_starts_a_segment_with_the_new_class():
    model, profile = _setup(TK101)
    ln = next(ln for ln in model.lines if ln.items)
    ln.items.insert(0, type(ln.items[0])(kind="spec_break", spec="B1A"))
    ex = map_model.export(model, profile)
    assert ex.validation.ok, ex.report()
    classes = [_data(o, "PipingClassCode") for o in _objects(ex.xml, "PipingNetworkSegment")
               if (_data(o, "SegmentNumber") or "").startswith(f"{ln.seq}-")]
    assert ln.spec in classes and "B1A" in classes


def test_dexpi_records_fail_action_for_control_valves(c201_export):
    _, _, ex = c201_export
    root = etree.fromstring(ex.xml)
    fails = [d for d in root.iter("Data") if d.get("property") == "FailAction"]
    refs = {d.find("DataReference").get("data").rsplit(".", 1)[1] for d in fails}
    assert {"FailClose", "FailOpen"} <= refs


def test_dexpi_joins_a_line_to_the_third_port_of_a_three_way_valve():
    model = three_way_mixing()
    ex = map_model.export(model, Profile.load(model.profile))
    assert ex.validation.ok, ex.report()
    valve = next(o for o in _objects(ex.xml, "OperatedValve") if _data(o, "PipingComponentName") == "FV-201")
    assert len(valve.find("Components[@property='Nodes']")) == 3     # ports A, B and C
    assert valve.find("Data[@property='NumberOfPorts']/DataReference").get("data").endswith(".ThreePortValve")
    bypass = next(o for o in _objects(ex.xml, "PipingNetworkSegment") if _data(o, "SegmentNumber") == "2002-1")
    targets = {r.get("objects") for r in bypass.iter("References") if r.get("property") == "TargetItem"}
    assert f"#{valve.get('id')}" in targets


def test_dexpi_lists_what_it_cannot_carry(c201_export):
    _, _, ex = c201_export
    assert "valve_position" in ex.mapping.unrepresented
    assert "set_pressure" in ex.mapping.unrepresented
    assert "Not carried by DEXPI" in ex.report()


def test_invalid_dexpi_is_not_written(tmp_path, monkeypatch):
    model, profile = _setup(TK101)

    class Bad:
        ok = False

    real = map_model.export

    def broken(m, p, mm=None):
        ex = real(m, p, mm)
        ex.validation = Bad()
        return ex

    monkeypatch.setattr(map_model, "export", broken)
    out = tmp_path / "x.dexpi.xml"
    map_model.write(model, profile, out)
    assert not out.exists()


@pytest.fixture(scope="module")
def c201_lists():
    model, profile = _setup(C201)
    views = sheets.split(model, profile)
    cli.place_connectors(views, profile)
    return model, profile, lists.build_lists(model, profile, views)


def test_lists_cover_the_model(c201_lists):
    model, profile, t = c201_lists
    assert [r[0] for r in t["equipment-list"][1]] == [e.tag for e in model.equipment]
    assert [r[0] for r in t["line-list"][1]] == [profile.line_number(ln) for ln in model.lines]
    assert [r[0] for r in t["instrument-index"][1]] == [i.tag for i in model.instruments]
    valve_ids = {r[0] for r in t["valve-list"][1]}
    for ln in model.lines:
        for it in ln.items:
            if it.kind in ("control_valve", "psv", "restriction_orifice", "flow_element"):
                assert it.tag in valve_ids


def test_connector_list_gives_both_zones(c201_lists):
    _, _, t = c201_lists
    head, rows = t["connector-list"]
    assert len(rows) == 9   # 7 lines, plus the TIC-207 and I-203 signals
    for r in rows:
        assert re.fullmatch(r"[A-D][1-8]", r[head.index("TO zone")])
        assert re.fullmatch(r"[A-D][1-8]", r[head.index("FROM zone")])
        assert r[head.index("TO sheet")] != r[head.index("FROM sheet")]


def test_instrument_index_reads_the_tag(c201_lists):
    _, _, t = c201_lists
    head, rows = t["instrument-index"]
    pt = next(r for r in rows if r[0] == "PT-201")
    assert pt[head.index("Measured variable")] == "pressure"
    assert pt[head.index("Mounted on")] == "C-201 nozzle N2"


def test_lists_write_csv_and_workbook(c201_lists, tmp_path):
    model, _, t = c201_lists
    written = lists.write(t, tmp_path, model.title)
    names = {p.name for p in written}
    assert {"line-list.csv", "valve-list.csv", "connector-list.csv"} <= names
    with (tmp_path / "line-list.csv").open(encoding="utf-8-sig") as fh:
        rows = list(csv.reader(fh))
    assert rows[0][0] == "Line number" and len(rows) == len(model.lines) + 1
    if "lists.xlsx" in names:
        from openpyxl import load_workbook

        wb = load_workbook(tmp_path / "lists.xlsx")
        assert len(wb.sheetnames) == 5


def test_build_writes_dexpi_and_lists(tmp_path):
    assert cli.build(str(C201), tmp_path, render=False) == 0
    assert list(tmp_path.glob("*.dexpi.xml"))
    assert (tmp_path / "lists" / "valve-list.csv").exists()
    assert "## Outputs" in (tmp_path / "review.md").read_text(encoding="utf-8")


def _vector_engine():
    try:
        import cairosvg  # noqa: F401

        return True
    except Exception:
        from pidgen.draw import _chrome

        return _chrome() is not None


@pytest.mark.skipif(not _vector_engine(), reason="no cairosvg and no Chrome or Edge to print the SVG")
def test_pdf_set_has_one_page_per_sheet_at_sheet_size(tmp_path):
    from pypdf import PdfReader

    out = tmp_path / "set.pdf"
    svgs = [EXAMPLES / "c201" / "out" / f"PID-{n}.svg" for n in ("000", "101")]
    line = pdf.make_set(svgs, out)
    assert "2 pages" in line
    r = PdfReader(str(out))
    assert len(r.pages) == 2
    assert round(float(r.pages[0].mediabox.width) / 72) == 34
    assert "P&ID-102" in r.pages[1].extract_text()


def test_example_copies_match():
    """`example outputs/` at the root and the skill's `examples/` must hold the same files."""
    from conftest import ROOT, SKILL

    def tree(base):
        return {p.relative_to(base).as_posix(): p.read_bytes()
                for p in base.rglob("*") if p.is_file() and "review" not in p.relative_to(base).parts[2:3]}

    root, skill = tree(ROOT / "example outputs"), tree(SKILL / "examples")
    assert sorted(root) == sorted(skill), "the two example folders list different files"
    differ = [k for k in root if root[k] != skill[k]]
    assert not differ, f"these example files differ between the two copies: {differ}"


@pytest.mark.parametrize("name", ["tk101", "c201", "b503", "ct601"])
def test_shipped_example_is_current_and_signed_off(name, tmp_path):
    """A shipped example must be the current build of its model, with no open findings and every
    close-up marked clean. Catches a model or drawing-code change pushed without a rebuild and a
    fresh visual review (the close-up hashes themselves are checked by `pidgen signoff`, which needs
    the rendered images)."""
    from conftest import ROOT
    from pidgen import signoff

    out = ROOT / "example outputs" / name / "out"
    assert not signoff.blocking_in_review(out), signoff.blocking_in_review(out)
    entries = signoff.read(out)
    assert entries, "visual-review.md lists no close-ups: build with rendering on"
    open_items = {k: v for k, (_, v) in entries.items() if v != "clean"}
    assert not open_items, f"close-ups not reviewed and marked clean: {open_items}"

    assert cli.main(["build", str(out.parent / "model.json"), "-o", str(tmp_path), "--no-render"]) == 0
    stale = [p.name for p in sorted(tmp_path.glob("*.svg"))
             if p.read_text(encoding="utf-8").replace("\r\n", "\n")
             != (out / p.name).read_text(encoding="utf-8").replace("\r\n", "\n")]
    assert not stale, f"rebuild {name} and review it again: these sheets differ from a fresh build: {stale}"
