"""check_model: the example is clean, and each seeded design error is caught by its rule."""

import copy
import json
import subprocess
import sys

import pytest

from conftest import EXAMPLES, SCRIPTS, three_way_mixing
from pidgen.check_model import basis_register
from pidgen.model import PidModel, load
from pidgen.rules import run

EXAMPLE = EXAMPLES / "tk101" / "model.json"
# The example is written with templates; the seeded errors mutate its expansion.
BASE = load(EXAMPLE).model_dump(by_alias=True, exclude_none=True)


def line(d, seq):
    return next(ln for ln in d["lines"] if ln["seq"] == seq)


def eq(d, tag):
    return next(e for e in d["equipment"] if e["tag"] == tag)


def nozzle(d, tag, nid):
    return next(n for n in eq(d, tag)["nozzles"] if n["id"] == nid)


def drop(items, pred):
    i = next(i for i, it in enumerate(items) if pred(it))
    del items[i]


def find(items, pred):
    return next(it for it in items if pred(it))


def is_(kind, **kw):
    return lambda it: it["kind"] == kind and all(it.get(k) == v for k, v in kw.items())


def findings(d):
    return run(PidModel.model_validate(d))


def test_example_is_clean():
    assert findings(BASE) == []


MUTATIONS = {
    # pumps
    "no discharge check": ("PMP-02", lambda d: drop(line(d, "1004")["items"], is_("check_valve"))),
    "block before check": ("PMP-02", lambda d: line(d, "1004")["items"].reverse()),
    "no suction block": ("PMP-01", lambda d: drop(line(d, "1003")["items"], is_("valve", role="block"))),
    "concentric suction reducer": ("PMP-06", lambda d: find(line(d, "1003")["items"], is_("reducer")).update(type="concentric")),
    "no discharge gauge": ("PMP-07", lambda d: drop(line(d, "1004")["items"], is_("tap"))),
    "no suction strainer": ("PMP-03", lambda d: drop(line(d, "1003")["items"], is_("strainer"))),
    "PD pump without relief": ("PMP-04", lambda d: eq(d, "P-101A").update(kind="pump-pd")),
    "no minimum flow line": ("PMP-05", lambda d: d["lines"].remove(line(d, "1008"))),
    # relief
    "PSV inlet block not CSO": ("REL-02", lambda d: line(d, "1009")["items"][0].pop("position")),
    "hazardous PSV to atmosphere": ("REL-03", lambda d: line(d, "1009").update(to="open:atmosphere")),
    "vessel with no relief": ("REL-01", lambda d: eq(d, "TK-101").pop("relief")),
    "relief names a missing PSV": ("REL-01", lambda d: eq(d, "TK-101").update(relief="PSV-999")),
    "disc with no telltale": ("REL-05", lambda d: line(d, "1009")["items"].insert(1, {"kind": "rupture_disc", "tag": "PSE-101"})),
    # control valves
    "no fail position": ("CV-01", lambda d: find(line(d, "1005")["items"], is_("control_valve")).pop("fail")),
    "no bypass": ("CV-02", lambda d: d["lines"].remove(line(d, "1007"))),
    "no station and no basis": ("CV-02", lambda d: find(line(d, "1001")["items"], is_("control_valve")).pop("basis")),
    "no bleed in station": ("CV-03", lambda d: drop(line(d, "1005")["items"], lambda it: it.get("role") == "bleed")),
    "SIS valve with open bypass": ("CV-04", lambda d: find(line(d, "1005")["items"], is_("control_valve")).update(sis=True)),
    # valve selection
    "gate bypass": ("VLV-01", lambda d: line(d, "1007")["items"][0].update(type="gate")),
    "ball bypass": ("VLV-02", lambda d: line(d, "1007")["items"][0].update(type="ball")),
    "4 inch needle valve": ("VLV-07", lambda d: find(line(d, "1003")["items"], is_("valve")).update(type="needle")),
    # steam
    "trap without strainer": ("STM-03", lambda d: drop(line(d, "2003")["items"], is_("strainer"))),
    "trap without outlet block": ("STM-03", lambda d: line(d, "2003")["items"].pop()),
    "condensate with no trap": ("STM-02", lambda d: drop(line(d, "2003")["items"], is_("steam_trap"))),
    # vents and drains
    "vessel with no drain valve": ("VD-01", lambda d: nozzle(d, "TK-101", "N9")["items"].clear()),
    "open vent on corrosive vessel": ("VD-03", lambda d: nozzle(d, "TK-101", "N8")["items"][0].pop("end")),
    "open bleed in corrosive line": ("VD-03", lambda d: find(line(d, "1005")["items"], lambda it: it.get("role") == "bleed").pop("end")),
    # instruments
    "level tap without root": ("INS-03", lambda d: nozzle(d, "TK-101", "N10")["items"][0].pop("root")),
    "temperature in a bare tap": ("INS-04", lambda d: nozzle(d, "TK-101", "N11")["items"][0].update(kind="tap")),
    "non-canonical tag": ("INS-01", lambda d: d["instruments"].append({"tag": "Level-1"})),
    "invalid tag": ("INS-01", lambda d: d["instruments"].append({"tag": "101"})),
    "duplicate tag": ("INS-02", lambda d: d["instruments"].append({"tag": "LV-101"})),
    "loop with a missing valve": ("INS-05", lambda d: d["loops"][0].update(final=["LV-999"])),
    "control loop on an SIS sensor": ("INS-06", lambda d: d["loops"][0].update(measurement="LSHH-103")),
    # utilities
    "utility with no check": ("UTL-01", lambda d: drop(line(d, "3001")["items"], is_("check_valve"))),
    "utility into corrosive without DBB": ("UTL-02", lambda d: drop(line(d, "3001")["items"], lambda it: it.get("role") == "bleed")),
    # isolation
    "battery limit with no blind": ("ISO-04", lambda d: drop(line(d, "1001")["items"], is_("blind"))),
    # lines
    "valve bigger than line, no reducer": ("LIN-05", lambda d: find(line(d, "1004")["items"], is_("check_valve")).update(size=4)),
    "discharge never expanded": ("LIN-05", lambda d: drop(line(d, "1004")["items"], is_("reducer"))),
    "branch changes class with no spec break": ("LIN-04", lambda d: line(d, "1008").update(spec="A3A")),
    "duplicate line number": ("LIN-03", lambda d: line(d, "1003").update(seq="1002")),
    "line to missing equipment": ("LIN-02", lambda d: line(d, "1003").update(to="P-101C:suction")),
    "line to missing tee": ("LIN-02", lambda d: line(d, "1003").update({"from": "tee:T99"})),
    "three-way valve with nothing on port C": (
        "LIN-02", lambda d: find(line(d, "1005")["items"], is_("control_valve")).update(type="three-way")),
    "unknown piping class": ("LIN-01", lambda d: line(d, "1001").update(spec="ZZZ")),
    # structure
    "undefined fluid": ("MODEL", lambda d: line(d, "1001").update(fluid="XYZ")),
    "tap for an undefined instrument": ("MODEL", lambda d: d["instruments"].remove(next(i for i in d["instruments"] if i["tag"] == "PT-102"))),
}


@pytest.mark.parametrize("name", list(MUTATIONS))
def test_seeded_error_is_caught(name):
    rule_id, mutate = MUTATIONS[name]
    d = copy.deepcopy(BASE)
    mutate(d)
    got = {f.rule for f in findings(d)}
    assert rule_id in got, f"{name}: expected {rule_id}, got {sorted(got) or 'nothing'}"


def test_a_line_on_port_c_completes_a_three_way_valve():
    assert "LIN-02" not in {f.rule for f in run(three_way_mixing())}


def test_basis_silences_only_its_own_rule():
    d = copy.deepcopy(BASE)
    cv = find(line(d, "1005")["items"], is_("control_valve"))
    cv.pop("fail")
    cv["basis"] = [{"rule": "CV-02", "reason": "unrelated"}]
    assert "CV-01" in {f.rule for f in findings(d)}
    cv["basis"] = [{"rule": "CV-01", "reason": "fails in place by design (test)"}]
    assert "CV-01" not in {f.rule for f in findings(d)}


def test_policy_blocks_only_drops_the_bypass_requirement():
    from pidgen.profile import Profile

    d = copy.deepcopy(BASE)
    d["lines"].remove(line(d, "1007"))
    prof = Profile.load("isa-ansi-d")
    prof.policy["cv_station"] = "blocks_only"
    assert "CV-02" not in {f.rule for f in run(PidModel.model_validate(d), prof)}


def test_assumptions_register_lists_every_basis():
    reg = basis_register(PidModel.model_validate(BASE))
    assert ("line 1001 XV-103", "CV-02") in {(w, r) for w, r, _ in reg}
    assert len(reg) == 4   # SYS-01 and TR-05 on TK-101, XV-103 (CV-02), LV-101


def test_cli_exit_code_counts_errors(tmp_path):
    bad = copy.deepcopy(BASE)
    drop(line(bad, "1004")["items"], is_("check_valve"))
    p = tmp_path / "bad.json"
    p.write_text(json.dumps(bad), encoding="utf-8")
    ok = subprocess.run([sys.executable, "-m", "pidgen.check_model", str(EXAMPLE)], cwd=SCRIPTS,
                        capture_output=True, text=True)
    assert ok.returncode == 0, ok.stdout
    r = subprocess.run([sys.executable, "-m", "pidgen.check_model", str(p)], cwd=SCRIPTS,
                       capture_output=True, text=True)
    assert r.returncode >= 1 and "PMP-02" in r.stdout
