"""Check a drawn P&ID set as a whole: connector pairs, references and tags across sheets.

    python -m pidgen.check_set model.json out/

``check_drawing`` checks each sheet against its own part of the model. This
check reads every sheet of the set together, because these faults only show
up across sheets:

=======  ===================================================================
SET-01   Every off-page connector has exactly one partner, on the sheet it names
SET-02   The zone a connector gives for its partner is where the partner is
SET-03   Both connectors of a line pair carry the same line number
SET-04   One connector of each pair says TO and the other FROM
SET-05   Every equipment item and every instrument is drawn on exactly one sheet
SET-06   Every line of the model is drawn, and the drawing numbers are unique
         and match the title blocks, sheet X of Y
=======  ===================================================================

The exit code is the number of findings, capped at 125.
"""

from __future__ import annotations

import argparse
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

from .furniture import Geometry
from .model import PidModel, load
from .rules import Finding

NS = "{http://www.w3.org/2000/svg}"


def _sheet_facts(svg_path):
    root = ET.parse(svg_path).getroot()
    facts = {"connectors": [], "equipment": set(), "instruments": set(), "lines": set(), "title": {}}
    for g in root.iter(f"{NS}g"):
        a = g.attrib
        if "data-connector" in a and a.get("data-kind") in ("offpage", "signal"):
            cid, _, which = a["data-connector"].rpartition(":")
            x, y = (float(v) for v in a["data-at"].split(","))
            facts["connectors"].append({"id": cid, "which": which, "kind": a["data-kind"], "at": (x, y),
                                        "partner": a.get("data-partner", ""), "partner_zone": a.get("data-partner-zone", ""),
                                        "line_number": a.get("data-line-number")})
        if "data-equipment" in a:
            facts["equipment"].add(a["data-equipment"])
        if "data-instrument" in a:
            facts["instruments"].add(a["data-instrument"])
        if a.get("data-role") == "pipe":
            facts["lines"].add(a["data-line"])
    for t in root.iter(f"{NS}text"):
        if t.get("data-title-field"):
            facts["title"][t.get("data-title-field")] = "".join(t.itertext())
    return facts


def check(model: PidModel, sheets: dict[str, Path], legend: str | None = None) -> list[Finding]:
    """``sheets`` maps drawing number -> SVG path for every process sheet of the set."""
    g = Geometry()
    out: list[Finding] = []

    def f(code, where, msg):
        out.append(Finding(code, "error", where, msg))

    facts = {n: _sheet_facts(p) for n, p in sheets.items()}
    index = {}
    for n, fx in facts.items():
        for c in fx["connectors"]:
            index.setdefault((c["id"], c["which"]), []).append((n, c))

    for (cid, which), found in index.items():
        if len(found) > 1:
            f("SET-01", f"connector {cid}", f"'{which}' end is drawn {len(found)} times, on {[n for n, _ in found]}")
        n, c = found[0]
        other = "from" if which == "to" else "to"
        partner = index.get((cid, other))
        where = f"{n} connector {cid} ({which.upper()})"
        if which not in ("to", "from"):
            f("SET-04", where, f"connector direction '{which}' is neither TO nor FROM")
            continue
        if not partner:
            f("SET-01", where, f"has no partner; it names {c['partner'] or 'no sheet'}")
            continue
        pn, pc = partner[0]
        if c["partner"] != pn:
            f("SET-01", where, f"names {c['partner']}, but its partner is on {pn}")
        if pn == n:
            f("SET-01", where, "its partner is on the same sheet")
        zone = g.zone_of(*pc["at"])
        if c["partner_zone"] != zone:
            f("SET-02", where, f"gives the partner's zone as '{c['partner_zone']}', but it is in {zone}")
        if c["kind"] == "offpage" and c["line_number"] != pc["line_number"]:
            f("SET-03", where, f"line number {c['line_number']} differs from its partner's {pc['line_number']}")
    for n, fx in facts.items():
        ids = Counter((c["id"]) for c in fx["connectors"])
        for cid, k in ids.items():
            whiches = {c["which"] for c in fx["connectors"] if c["id"] == cid}
            if k > 1 and whiches == {"to", "from"}:
                f("SET-04", f"{n} connector {cid}", "both ends of the pair are on the same sheet")

    # SET-05 each tag on exactly one sheet
    for kind, tags in (("equipment", [e.tag for e in model.equipment]), ("instruments", [i.tag for i in model.instruments])):
        for t in tags:
            on = [n for n, fx in facts.items() if t in fx[kind]]
            if len(on) != 1:
                f("SET-05", t, f"is drawn on {len(on)} sheets{': ' + ', '.join(on) if on else ''}")

    # SET-06 lines and sheet identity
    drawn = set().union(*(fx["lines"] for fx in facts.values())) if facts else set()
    for ln in model.lines:
        if ln.seq not in drawn:
            f("SET-06", f"line {ln.seq}", "is not drawn on any sheet")
    numbers = list(sheets) + ([legend] if legend else [])
    for n, k in Counter(numbers).items():
        if k > 1:
            f("SET-06", n, "drawing number is used twice")
    total = len(numbers)
    order = ([legend] if legend else []) + list(sheets)
    for n, fx in facts.items():
        if fx["title"].get("drawing") != n:
            f("SET-06", n, f"title block reads {fx['title'].get('drawing')}")
        want = f"{order.index(n) + 1} OF {total}"
        if fx["title"].get("sheet") != want:
            f("SET-06", n, f"title block reads sheet {fx['title'].get('sheet')}, expected {want}")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("model")
    ap.add_argument("out", help="the build folder holding one SVG per sheet")
    a = ap.parse_args(argv)
    model = load(a.model)
    out = Path(a.out)
    from .cli import _file_stem  # the names the build gave the sheets

    sheets = {s.number: out / f"{_file_stem(s.number)}.svg" for s in model.sheets}
    from .legend import legend_number, wanted
    from .profile import Profile

    findings = check(model, sheets, legend=legend_number(Profile.load(model.profile)) if wanted(model) else None)
    for x in findings:
        print(x)
    print(f"{len(findings)} findings")
    return min(len(findings), 125)


if __name__ == "__main__":
    sys.exit(main())
