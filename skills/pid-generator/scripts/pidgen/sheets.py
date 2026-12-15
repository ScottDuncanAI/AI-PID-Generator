"""Split a model into sheets, and make the off-page connector pairs between them.

A model names a sheet for each equipment item. Everything else follows:

- **A line** goes on the sheet of its ends. When its ends are on two sheets,
  the line is split at ``sheet_break``, by default after its last item. Each
  half ends at an off-page connector, and the two connectors are a pair. Both
  halves keep the line's number. One connector says ``TO`` and the other
  ``FROM``, and each names the other's drawing and zone.
- **An instrument** goes on the sheet of its process tap, or on
  ``Instrument.sheet``. An instrument with neither goes on its measurement's
  sheet.
- **A signal** between two sheets gets a pair of signal connectors. This covers
  a loop or interlock signal whose ends are on different sheets.

Connectors are made by code, never written by hand, so every connector has
exactly one partner. ``check_set`` confirms the pairing on the drawn sheets.

Each sheet gets a *view*: a model holding only what is on that sheet, with the
connector ends written as ``offpage:<id>`` endpoints. The sheet builder draws a
view, and ``check_drawing`` checks the drawing against the same view.

Zones are filled in two passes. The first pass draws every sheet, which
records where each connector landed. The second pass draws them again with
each partner's zone. The layout does not depend on the zone text, so the
connectors do not move between passes.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Optional

from .model import Instrument, Interlock, Item, Line, Loop, PidModel
from .profile import Profile


class SheetError(ValueError):
    pass


@dataclass
class Connector:
    """One end of an off-page connector pair, as drawn on ``sheet``."""

    id: str                      # line seq for a line; "<from tag>><to tag>" for a signal
    kind: str                    # "line" or "signal"
    sheet: str
    which: str                   # "to": leaves this sheet; "from": arrives on it
    partner_sheet: str
    remote: str                  # what is at the far end, in words
    line_number: Optional[str] = None
    local: Optional[str] = None  # signal: the tag on this sheet
    at: Optional[tuple] = None   # signal: layout hint
    zone: Optional[str] = None
    partner_zone: Optional[str] = None

    @property
    def key(self) -> str:
        return f"{self.id}:{self.which}"


@dataclass
class View:
    number: str
    model: PidModel
    connectors: list[Connector] = field(default_factory=list)

    def connector(self, cid: str, which: str) -> Optional[Connector]:
        return next((c for c in self.connectors if c.id == cid and c.which == which), None)


def _kind(ep: str) -> str:
    return ep.split(":", 1)[0] if ":" in ep else ""


FREE = ("bl", "utility", "open")


class _Split:
    def __init__(self, model: PidModel, profile: Profile):
        if not model.expanded:
            raise SheetError("expand the model's templates before splitting it into sheets")
        self.m, self.p = model, profile
        self.numbers = [s.number for s in model.sheets] or ["P&ID-001"]
        self.first = self.numbers[0]
        self.eq_sheet = {e.tag: e.sheet or self.first for e in model.equipment}
        self.lines = {ln.seq: ln for ln in model.lines}
        self.tee_line = {it.id: ln for ln in model.lines for it in ln.items
                         if (it.kind == "tee" or it.three_way) and it.id}
        self._ends: dict[str, tuple[str, str]] = {}
        self.item_sheet: dict[str, str] = {}      # item tag -> sheet
        self.parts: dict[str, list[tuple[str, Line]]] = {}

    # ------------------------------------------------------------ lines

    def end_sheet(self, ep: str, depth=0) -> Optional[str]:
        k = _kind(ep)
        if k in FREE:
            return None
        if k == "tee":
            parent = self.tee_line.get(ep[4:])
            if parent is None or depth > 30:
                return None
            return self.sheet_of_item(parent, ep[4:], depth + 1)
        tag = ep.rpartition(":")[0]
        return self.eq_sheet.get(tag)

    def line_sheets(self, ln: Line, depth=0) -> tuple[str, str]:
        if ln.seq in self._ends:
            return self._ends[ln.seq]
        a, b = self.end_sheet(ln.from_, depth), self.end_sheet(ln.to, depth)
        a = a or ln.sheet or b or self.first
        b = b or ln.sheet or a
        self._ends[ln.seq] = (a, b)
        return a, b

    def break_index(self, ln: Line) -> int:
        """Items [0, k) are on the 'from' sheet."""
        sb = ln.sheet_break
        if sb is None or sb == "end":
            return len(ln.items)
        if sb == "start":
            return 0
        for i, it in enumerate(ln.items):
            if it.id == sb or it.tag == sb:
                return i + 1
        raise SheetError(f"line {ln.seq}: sheet_break '{sb}' names no item on the line")

    def sheet_of_item(self, ln: Line, ident: str, depth=0) -> str:
        a, b = self.line_sheets(ln, depth)
        if a == b:
            return a
        k = self.break_index(ln)
        idx = next((i for i, it in enumerate(ln.items) if it.id == ident or it.tag == ident), 0)
        return a if idx < k else b

    def remote_text(self, ep: str, other: Optional[str] = None) -> str:
        """What a connector names at the far end ep. A branch from a tee also says what it carries when its
        other end is a named nozzle, e.g. 'pilot (igniter) gas from line ...'."""
        k = _kind(ep)
        if k in FREE:
            return ep.split(":", 1)[1].strip()
        if k == "tee":
            parent = self.tee_line.get(ep[4:])
            if not parent:
                return ep
            text = f"line {self.p.line_number(parent)}"
            if other and _kind(other) not in FREE and _kind(other) != "tee":
                tag, _, nid = other.rpartition(":")
                e = next((x for x in self.m.equipment if x.tag == tag), None)
                nz = next((n for n in e.nozzles if n.id == nid), None) if e else None
                if nz is not None and nz.name:
                    text = f"{nz.name} from {text}"
            return text
        tag, _, nid = ep.rpartition(":")
        e = next((x for x in self.m.equipment if x.tag == tag), None)
        if e is None:
            return tag
        nz = next((n for n in e.nozzles if n.id == nid), None)
        if nz is not None and nz.name:
            return f"{tag} {e.name}, {nz.name}"
        if (e.origin or "").startswith("pump_set:"):
            # A pump set is one service: name it as P-101A/B, not by the pump that heads the line.
            tags = e.origin.split(":", 1)[1].split("/")
            stem = os.path.commonprefix(tags)
            name = e.name.replace(" (spare)", "")
            return f"{stem}{'/'.join(t[len(stem):] for t in tags)} {name}s" if len(tags) > 1 else f"{tag} {name}"
        return f"{tag} {e.name}"

    def split_lines(self):
        conns = []
        for ln in self.m.lines:
            a, b = self.line_sheets(ln)
            if a == b:
                self.parts.setdefault(a, []).append((a, ln.model_copy(update={"sheet": a})))
                for it in ln.items:
                    if it.tag:
                        self.item_sheet[it.tag] = a
                continue
            k = self.break_index(ln)
            number = self.p.line_number(ln)
            first = ln.model_copy(update={"sheet": a, "to": f"offpage:{ln.seq}", "items": ln.items[:k]})
            second = ln.model_copy(update={"sheet": b, "from_": f"offpage:{ln.seq}", "items": ln.items[k:],
                                           "layout": ln.continued})
            self.parts.setdefault(a, []).append((a, first))
            self.parts.setdefault(b, []).append((b, second))
            for it in ln.items[:k]:
                if it.tag:
                    self.item_sheet[it.tag] = a
            for it in ln.items[k:]:
                if it.tag:
                    self.item_sheet[it.tag] = b
            conns.append(Connector(ln.seq, "line", a, "to", b, self.remote_text(ln.to, ln.from_), number))
            conns.append(Connector(ln.seq, "line", b, "from", a, self.remote_text(ln.from_, ln.to), number))
        return conns

    # ------------------------------------------------------------ instruments

    def instrument_sheets(self) -> dict[str, str]:
        out: dict[str, str] = {}
        for ln_sheet, ln in (p for parts in self.parts.values() for p in parts):
            for it in ln.items:
                if it.kind in ("tap", "thermowell") and it.tag:
                    out.setdefault(it.tag, ln_sheet)
        for e in self.m.equipment:
            for n in e.nozzles:
                for it in n.items:
                    if it.kind in ("tap", "thermowell") and it.tag:
                        out.setdefault(it.tag, self.eq_sheet[e.tag])
        for inst in self.m.instruments:
            if inst.sheet:
                out.setdefault(inst.tag, inst.sheet)
        # Controllers and other untapped instruments: their measurement's sheet, else a final element's.
        for _ in range(5):
            for lp in self.m.loops:
                if lp.controller not in out:
                    s = out.get(lp.measurement) or self.item_sheet.get(lp.measurement)
                    if s is None:
                        s = next((out.get(f) or self.item_sheet.get(f) for f in lp.final
                                  if out.get(f) or self.item_sheet.get(f)), None)
                    if s:
                        out[lp.controller] = s
        for inst in self.m.instruments:
            out.setdefault(inst.tag, self.first)
        return out

    def where(self, tag: str, inst_sheet: dict) -> str:
        return inst_sheet.get(tag) or self.item_sheet.get(tag) or self.eq_sheet.get(tag) or self.first


def split(model: PidModel, profile: Optional[Profile] = None) -> list[View]:
    """One view per sheet, in the model's sheet order, with every off-page connector pair."""
    profile = profile or Profile.load(model.profile)
    sp = _Split(model, profile)
    for s in model.sheets:
        for e in model.equipment:
            if e.sheet and e.sheet not in sp.numbers:
                raise SheetError(f"{e.tag}: sheet '{e.sheet}' is not in sheets")
    conns = sp.split_lines()
    inst_sheet = sp.instrument_sheets()

    views = {n: View(n, None) for n in sp.numbers}
    loops: dict[str, list[Loop]] = {n: [] for n in sp.numbers}
    interlocks: dict[str, list[Interlock]] = {n: [] for n in sp.numbers}

    def _hint(hints, cid, which, local):
        """A connector's position: by its own name ("A>B:to" or "A>B:from"), else by the local tag it sits beside."""
        return hints.get(f"{cid}:{which}", hints.get(local))

    def signal(a, b, hints, make):
        """Signal a -> b: local, or a connector pair. ``make(x, y)`` returns the view object for a local pair."""
        sa, sb = sp.where(a, inst_sheet), sp.where(b, inst_sheet)
        if sa == sb:
            return [(sa, make(a, b))]
        cid = f"{a}>{b}"
        ca = Connector(cid, "signal", sa, "to", sb, b, local=a, at=_hint(hints, cid, "to", a))
        cb = Connector(cid, "signal", sb, "from", sa, a, local=b, at=_hint(hints, cid, "from", b))
        conns.extend([ca, cb])
        return [(sa, make(a, f"SIG:{ca.key}")), (sb, make(f"SIG:{cb.key}", b))]

    # One signal per pair of instruments: a cascade slave's measurement can be the master's output, which the
    # master's loop already carries as controller -> final.
    drawn = set()
    for lp in model.loops:
        def mk(x, y, lp=lp):
            return Loop(id=lp.id, kind=lp.kind, measurement=x, controller=y, final=[])
        for a, b in [(lp.measurement, lp.controller)] + [(lp.controller, f) for f in lp.final]:
            if (a, b) in drawn:
                continue
            drawn.add((a, b))
            for s, obj in signal(a, b, {**lp.offpage}, mk):
                loops[s].append(obj)

    for il in model.interlocks:
        home = il.sheet or (sp.where(il.causes[0], inst_sheet) if il.causes else sp.first)
        causes, effects = [], []
        for c in il.causes:
            if sp.where(c, inst_sheet) == home:
                causes.append(c)
            else:
                cid = f"{c}>{il.id}"
                conns.append(Connector(cid, "signal", sp.where(c, inst_sheet), "to", home, il.id, local=c,
                                       at=_hint(il.offpage, cid, "to", c)))
                conns.append(Connector(cid, "signal", home, "from", sp.where(c, inst_sheet), c, local=il.id,
                                       at=_hint(il.offpage, cid, "from", il.id)))
                causes.append(f"SIG:{cid}:from")
                loops[sp.where(c, inst_sheet)].append(Loop(id=il.id, measurement=c, controller=f"SIG:{cid}:to", final=[]))
        for e in il.effects:
            if sp.where(e, inst_sheet) == home:
                effects.append(e)
            else:
                cid = f"{il.id}>{e}"
                conns.append(Connector(cid, "signal", home, "to", sp.where(e, inst_sheet), e, local=il.id,
                                       at=_hint(il.offpage, cid, "to", il.id)))
                conns.append(Connector(cid, "signal", sp.where(e, inst_sheet), "from", home, il.id, local=e,
                                       at=_hint(il.offpage, cid, "from", e)))
                effects.append(f"SIG:{cid}:to")
                loops[sp.where(e, inst_sheet)].append(Loop(id=il.id, measurement=f"SIG:{cid}:from", controller=e, final=[]))
        interlocks[home].append(il.model_copy(update={"causes": causes, "effects": effects, "sheet": home}))

    for n in sp.numbers:
        eq = [e.model_copy(update={"sheet": sp.eq_sheet[e.tag]}) for e in model.equipment if sp.eq_sheet[e.tag] == n]
        lines = [ln for _, ln in sp.parts.get(n, [])]
        insts = [i.model_copy(update={"sheet": n}) for i in model.instruments if inst_sheet.get(i.tag) == n]
        views[n].model = model.model_copy(update={
            "equipment": eq, "lines": lines, "instruments": insts, "loops": loops[n], "interlocks": interlocks[n],
            "sheets": [s for s in model.sheets if s.number == n] or model.sheets[:1]})
        views[n].connectors = [c for c in conns if c.sheet == n]
    return [views[n] for n in sp.numbers]


def fill_zones(views: list[View], positions: dict[tuple[str, str, str], str]) -> None:
    """Give every connector its own zone and its partner's, from ``positions[(sheet, id, which)] = zone``."""
    for v in views:
        for c in v.connectors:
            c.zone = positions.get((c.sheet, c.id, c.which))
            other = "from" if c.which == "to" else "to"
            c.partner_zone = positions.get((c.partner_sheet, c.id, other))
