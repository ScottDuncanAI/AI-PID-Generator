"""The delivery gate: no blocking findings, and every close-up looked at and marked clean.

The automated checks cannot see everything a reader sees, so a set is not deliverable on the
checker alone. These tests pin down the gate: a pending or changed close-up blocks delivery, a
verdict survives a rebuild only while its close-up is unchanged, and the B-503 boiler set (the
largest example) builds with no blocking findings and with the drafting fixes in place.
"""

import re

import pytest

from conftest import EXAMPLES
from pidgen import cli, signoff

B503 = EXAMPLES / "b503" / "model.json"

CLEAN_REVIEW = "# Review\n\n## P&ID-101\n\n### Layout\n\nNo findings.\n\nConnector pairs\n- 101 to 102\n"


def _out(tmp_path, review=CLEAN_REVIEW, crops=("PID-101-D8-C6.png", "PID-101-B8-A6.png")):
    (tmp_path / "review.md").write_text(review, encoding="utf-8")
    rev = tmp_path / "review"
    rev.mkdir()
    for k, name in enumerate(crops):
        (rev / name).write_bytes(b"png" + bytes([k]))
    signoff.write(tmp_path, [f"review/{c}" for c in crops])
    return tmp_path


def _mark_all(out, verdict="clean"):
    f = out / signoff.FILE
    f.write_text(re.sub(r"^verdict: .*$", f"verdict: {verdict}", f.read_text(encoding="utf-8"), flags=re.M),
                 encoding="utf-8")


def test_new_close_ups_start_pending_and_block_delivery(tmp_path):
    out = _out(tmp_path)
    problems = signoff.check(out)
    assert len(problems) == 2 and all("pending" in p for p in problems)
    assert signoff.main([str(out)]) == 1


def test_every_close_up_clean_passes(tmp_path):
    out = _out(tmp_path)
    _mark_all(out)
    assert signoff.check(out) == []
    assert signoff.main([str(out)]) == 0


def test_a_defect_verdict_blocks(tmp_path):
    out = _out(tmp_path)
    _mark_all(out, "defects: signal runs along the BFW line")
    assert all("defects" in p for p in signoff.check(out))


def test_a_changed_close_up_is_never_signed_off_by_an_old_verdict(tmp_path):
    out = _out(tmp_path)
    _mark_all(out)
    (out / "review" / "PID-101-D8-C6.png").write_bytes(b"redrawn")
    assert any("changed since it was reviewed" in p for p in signoff.check(out))
    # The next build rewrites the file: the changed close-up goes back to pending, the other keeps its verdict.
    signoff.write(out, ["review/PID-101-D8-C6.png", "review/PID-101-B8-A6.png"])
    entries = signoff.read(out)
    assert entries["PID-101-D8-C6.png"][1] == "pending"
    assert entries["PID-101-B8-A6.png"][1] == "clean"


def test_blocking_findings_block_even_when_every_close_up_is_clean(tmp_path):
    review = CLEAN_REVIEW.replace("No findings.", "- signal LIC-520 runs along line 5211 for 180 units")
    out = _out(tmp_path, review=review)
    _mark_all(out)
    problems = signoff.check(out)
    assert len(problems) == 1 and "LIC-520" in problems[0]


def test_connector_pairs_are_information_not_findings(tmp_path):
    assert signoff.blocking_in_review(_out(tmp_path)) == []


def test_signoff_brings_the_status_in_review_md_up_to_date(tmp_path):
    # The build writes the status before anyone has looked; it used to say "review open" for good.
    review = CLEAN_REVIEW.replace("# Review\n\n", "# Review\n\nModel: `m.json`\n" + signoff.status(0, 2) + "\n\n")
    out = _out(tmp_path, review=review)
    _mark_all(out, "defects: tag under the line")
    signoff.main([str(out)])
    assert "2 close-up(s)" in (out / "review.md").read_text(encoding="utf-8")
    _mark_all(out)
    assert signoff.main([str(out)]) == 0
    text = (out / "review.md").read_text(encoding="utf-8")
    assert signoff.status(0, 0) in text and "visual review open" not in text
    assert text.replace(signoff.status(0, 0), signoff.status(0, 2)) == review   # nothing else is touched
    (out / "review" / "PID-101-D8-C6.png").write_bytes(b"redrawn")              # its verdict no longer holds
    assert signoff.main([str(out)]) == 1
    assert signoff.status(0, 1) in (out / "review.md").read_text(encoding="utf-8")


def test_signoff_leaves_a_not_deliverable_status_alone(tmp_path):
    review = CLEAN_REVIEW.replace("# Review\n\n", "# Review\n\n" + signoff.status(3, 2) + "\n\n")
    out = _out(tmp_path, review=review)
    _mark_all(out)
    signoff.main([str(out)])
    assert (out / "review.md").read_text(encoding="utf-8") == review


def test_no_close_ups_is_not_a_sign_off(tmp_path):
    out = _out(tmp_path, crops=())
    assert any("no close-ups" in p for p in signoff.check(out))


# ------------------------------------------------------------ the boiler set

@pytest.fixture(scope="module")
def b503(tmp_path_factory):
    out = tmp_path_factory.mktemp("b503")
    code = cli.build(str(B503), out, render=False)
    return code, out


def test_b503_set_builds_with_no_blocking_findings(b503):
    code, out = b503
    assert code == 0, (out / "review.md").read_text(encoding="utf-8")


def test_open_inlets_are_marked_with_a_flow_arrow(b503):
    # A line that starts at an open end (atmosphere, a tote hose) must not just stop on the sheet.
    _, out = b503
    found = {s: len(re.findall(r"data-open-inlet=", (out / f"PID-{s}.svg").read_text(encoding="utf-8")))
             for s in (504, 506, 507, 508)}
    assert all(n == 1 for n in found.values()), found


def test_y_strainer_leg_hangs_below_a_flipped_horizontal_line(b503):
    # Line 5403 on P&ID-504 is laid out with flip='horizontal'; the strainer's screen leg is physical
    # and must still hang below the pipe, so the symbol is placed unmirrored (no negative y scale).
    _, out = b503
    svg = (out / "PID-504.svg").read_text(encoding="utf-8")
    m = re.search(r'<g transform="matrix\(([^)]*)\)">(?:(?!</g>).)*?fittings/strainer', svg, re.S)
    assert m, "no strainer drawn on P&ID-504"
    a, b, c, d = (float(v) for v in m.group(1).split(",")[:4])
    assert (a, b, c, d) == (1, 0, 0, 1), m.group(1)


def test_sheets_are_black_on_white_only(b503):
    # Fluids are told apart by line number and legend, never by colour: every stroke and fill is black or white.
    _, out = b503
    for svg in sorted(out.glob("PID-*.svg")):
        colours = set(re.findall(r"#[0-9a-fA-F]{6}\b", svg.read_text(encoding="utf-8"))) - {"#000000", "#ffffff"}
        assert not colours, f"{svg.name}: {sorted(colours)}"


def test_valves_on_a_symbol_nozzle_keep_the_nozzle_stub(b503):
    # V-503's top vent and bottom drain sit straight on the vessel symbol's own nozzles. The stubs
    # must be drawn, or the valves float off the vessel with a gap.
    _, out = b503
    svg = (out / "PID-503.svg").read_text(encoding="utf-8")
    group = re.search(r'<g data-equipment="V-503">.*?</g>\s*</g>\s*</g>', svg, re.S).group(0)
    assert 'data-nozzle="top"' in group and 'data-nozzle="bottom"' in group


def test_layout_check_finds_a_valve_floating_off_its_nozzle(b503, tmp_path):
    # The same sheet with the top stub removed must be flagged: this is the defect that once shipped.
    from pidgen import check_layout
    _, out = b503
    svg = (out / "PID-503.svg").read_text(encoding="utf-8")
    assert not [f for f in check_layout.find(str(out / "PID-503.svg"))[0] if "floating" in f]
    broken = re.sub(r'<g[^>]*data-nozzle="top"[^>]*>.*?</g>', "", svg, count=1, flags=re.S)
    assert broken != svg
    (tmp_path / "broken.svg").write_text(broken, encoding="utf-8")
    found = [f for f in check_layout.find(str(tmp_path / "broken.svg"))[0] if "floating" in f]
    assert found and "nozzle top of V-503" in found[0], found
