"""Check that a drawn sheet says what the model says.

    python -m pidgen.check_drawing model.json sheet.svg [--sheet P&ID-101]

The sheet builder tags every element it draws with ``data-*`` attributes that
name the model object behind it. This check reads those attributes back and
compares them with the model, so a drawing that has lost a valve, swapped two
items, labelled a line with the wrong number or dropped a signal is caught by
code, not only by eye.

The checks are geometric as well as by name. An in-line item must sit on its
own pipe, in model order. A line must start and end on the nozzle, tee or
off-page connector the model names.

Each finding has a ``DRW-`` code. The codes are listed in
``references/review-checklist.md``. The exit code is the number of findings,
capped at 125.
"""

from __future__ import annotations

import argparse
import math
import sys
import xml.etree.ElementTree as ET

from .check_layout import _path_points
from .model import PidModel, load
from .profile import Profile
from .rules import Finding

NS = "{http://www.w3.org/2000/svg}"
IDENTITY = (1, 0, 0, 1, 0, 0)
TOL = 1.5


def _pt(s):
    x, y = s.split(",")
    return (float(x), float(y))


def _near(a, b, tol=TOL):
    return math.hypot(a[0] - b[0], a[1] - b[1]) <= tol


def _dist_to_path(p, pts):
    best = float("inf")
    for a, b in zip(pts, pts[1:]):
        ax, ay, bx, by = a[0], a[1], b[0], b[1]
        L2 = (bx - ax) ** 2 + (by - ay) ** 2
        t = 0.0 if not L2 else max(0.0, min(1.0, ((p[0] - ax) * (bx - ax) + (p[1] - ay) * (by - ay)) / L2))
        best = min(best, math.hypot(ax + t * (bx - ax) - p[0], ay + t * (by - ay) - p[1]))
    return best


class _Sheet:
    """Index of the data-* attributes on one drawn sheet."""

    def __init__(self, svg_path):
        root = ET.parse(svg_path).getroot()
        self.groups = list(root.iter(f"{NS}g"))
        self.texts = list(root.iter(f"{NS}text"))
        self.ports, self.pipes, self.items = {}, {}, {}
        self.equipment, self.instruments, self.connectors = set(), {}, set()
        self.equipment_items = set()
        self.signals, self.interlocks = [], set()
        for g in self.groups:
            a = g.attrib
            if "data-port" in a:
                self.ports[a["data-port"]] = _pt(a["data-at"])
            if a.get("data-role") == "pipe":
                legs = []
                for path in g.iter(f"{NS}path"):
                    pts, _ = _path_points(path.get("d"), IDENTITY)
                    legs.append(pts)
                self.pipes[a["data-line"]] = {"legs": legs, "start": _pt(a["data-start"]), "end": _pt(a["data-end"])}
            elif "data-line" in a and "data-item" in a:
                self.items[(a["data-line"], int(a["data-item"]))] = a
            if "data-equipment" in a:
                self.equipment.add(a["data-equipment"])
            if "data-instrument" in a:
                self.instruments[a["data-instrument"]] = a
            if "data-connector" in a:
                self.connectors.add(a["data-connector"])
            if "data-equipment-item" in a:
                self.equipment_items.add((a["data-equipment-item"], int(a["data-item"])))
            if "data-loop" in a or "data-interlock-signal" in a:
                self.signals.append((a.get("data-from"), a.get("data-to")))
            if "data-interlock" in a:
                self.interlocks.add(a["data-interlock"])
        self.line_labels = {t.get("data-line-label"): "".join(t.itertext())
                            for t in self.texts if t.get("data-line-label")}
        self.eq_tags = {t.get("data-equipment-tag") for t in self.texts if t.get("data-equipment-tag")}
        self.strip = {t.get("data-strip") for t in self.texts if t.get("data-strip")}
        self.title = {t.get("data-title-field"): "".join(t.itertext())
                      for t in self.texts if t.get("data-title-field")}


def check(model: PidModel, svg_path, profile: Profile | None = None, sheet: str | None = None) -> list[Finding]:
    profile = profile or Profile.load(model.profile)
    sh = _Sheet(svg_path)
    number = sheet or (model.sheets[0].number if model.sheets else None)
    out: list[Finding] = []

    def f(code, where, msg):
        out.append(Finding(code, "error", where, msg))

    def on_sheet(obj):
        s = getattr(obj, "sheet", None)
        return s is None or s == number

    # DRW-01 equipment drawn, tagged and described
    equipment = [e for e in model.equipment if on_sheet(e)]
    for e in equipment:
        if e.tag not in sh.equipment:
            f("DRW-01", e.tag, "equipment is not drawn")
        if e.tag not in sh.eq_tags:
            f("DRW-01", e.tag, "equipment has no tag on the drawing")
        if e.tag not in sh.strip:
            f("DRW-01", e.tag, "equipment is missing from the description strip")
        # DRW-09 items mounted on nozzles
        for nz in e.nozzles:
            for k, it in enumerate(nz.items):
                if it.kind in ("cap", "plug", "blind"):
                    continue
                if (f"{e.tag}:{nz.id}", k) not in sh.equipment_items:
                    f("DRW-09", f"{e.tag}:{nz.id}", f"{it.tag or it.kind} on the nozzle is not drawn")

    tee_at = {}
    for (seq, i), a in sh.items.items():
        # A tee, or a three-way valve whose port C takes a line
        if a.get("data-kind") == "tee" or "data-port-c" in a:
            ln = next((x for x in model.lines if x.seq == seq), None)
            if ln and i < len(ln.items) and ln.items[i].id:
                tee_at[ln.items[i].id] = _pt(a.get("data-port-c") or a["data-at"])

    for ln in (x for x in model.lines if on_sheet(x)):
        where = f"line {ln.seq}"
        pipe = sh.pipes.get(ln.seq)
        # DRW-02 the line is drawn, from and to the right places
        if pipe is None:
            f("DRW-02", where, "line is not drawn")
            continue
        for which, ep, pt in (("from", ln.from_, pipe["start"]), ("to", ln.to, pipe["end"])):
            kind = ep.split(":", 1)[0]
            if kind in ("bl", "utility", "offpage"):
                if f"{ln.seq}:{which}" not in sh.connectors:
                    f("DRW-02", where, f"'{ep}' end has no off-page connector")
            elif kind == "open":
                continue
            elif kind == "tee":
                t = ep.split(":", 1)[1]
                if t not in tee_at:
                    f("DRW-02", where, f"tee {t} is not drawn")
                elif not _near(pt, tee_at[t]):
                    f("DRW-02", where, f"line does not {'start' if which == 'from' else 'end'} on tee {t}")
            else:
                port = sh.ports.get(ep)
                if port is None:
                    f("DRW-02", where, f"nozzle {ep} is not drawn")
                elif not _near(pt, port):
                    f("DRW-02", where, f"line does not {'start' if which == 'from' else 'end'} on nozzle {ep}")
        # DRW-03 every item drawn as what it is; DRW-04 on the pipe, in order
        last = {}
        for i, it in enumerate(ln.items):
            a = sh.items.get((ln.seq, i))
            label = it.tag or it.id or f"{it.kind} #{i + 1}"
            if a is None:
                f("DRW-03", where, f"{label} is not drawn")
                continue
            if a.get("data-kind") != it.kind:
                f("DRW-03", where, f"{label} is drawn as a {a.get('data-kind')}")
            if it.tag and a.get("data-tag") != it.tag:
                f("DRW-03", where, f"{label} is drawn with tag {a.get('data-tag')}")
            leg, s, at = int(a["data-leg"]), float(a["data-s"]), _pt(a["data-at"])
            if it.kind == "psv":
                continue
            legs = pipe["legs"]
            if leg >= len(legs) or _dist_to_path(at, legs[leg]) > TOL:
                f("DRW-04", where, f"{label} is not on its line")
            if leg in last and s < last[leg][0]:
                f("DRW-04", where, f"{label} is drawn before {last[leg][1]}, against the model's order")
            last[leg] = (s, label)
        # DRW-05 the line number
        want = profile.line_number(ln)
        got = sh.line_labels.get(ln.seq)
        if got is None:
            f("DRW-05", where, f"no line number on the drawing (expected {want})")
        elif got != want:
            f("DRW-05", where, f"line number reads {got}, model says {want}")

    # DRW-06 instruments
    for inst in model.instruments:
        if inst.tag not in sh.instruments:
            f("DRW-06", inst.tag, "instrument is not drawn")
    # DRW-07 loops, DRW-08 interlocks
    signals = set(sh.signals)
    for lp in model.loops:
        if (lp.measurement, lp.controller) not in signals:
            f("DRW-07", f"loop {lp.id}", f"no signal from {lp.measurement} to {lp.controller}")
        for fe in lp.final:
            if (lp.controller, fe) not in signals:
                f("DRW-07", f"loop {lp.id}", f"no signal from {lp.controller} to {fe}")
    for il in model.interlocks:
        if il.id not in sh.interlocks:
            f("DRW-08", il.id, "interlock is not drawn")
        for c in il.causes:
            if (c, il.id) not in signals:
                f("DRW-08", il.id, f"no signal from cause {c}")
        for e in il.effects:
            if (il.id, e) not in signals:
                f("DRW-08", il.id, f"no signal to effect {e}")
    # DRW-10 title block
    if number and sh.title.get("drawing") != number:
        f("DRW-10", "title block", f"drawing number reads {sh.title.get('drawing')}, expected {number}")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("model")
    ap.add_argument("svg")
    ap.add_argument("--sheet", help="drawing number; defaults to the model's first sheet")
    a = ap.parse_args(argv)
    model = load(a.model)
    findings = check(model, a.svg, sheet=a.sheet)
    for x in findings:
        print(x)
    print(f"{len(findings)} findings")
    return min(len(findings), 125)


if __name__ == "__main__":
    sys.exit(main())
