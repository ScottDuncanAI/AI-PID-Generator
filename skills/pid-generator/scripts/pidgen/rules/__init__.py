"""Engineering practice checks, one function per ``auto`` rule.

Each check is registered with ``@rule("ID", severity)`` under the same ID as
the rule it enforces in ``references/practices/``. A check yields
``(message, where, subjects)``. The engine drops a report when any subject
carries a ``basis`` naming that rule, because a recorded judgment overrides the
default practice.

``MODEL`` is the one ID with no practice rule behind it. It covers structural
consistency: references that point nowhere, and duplicate ids.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Iterable, Optional

from ..model import SIDE_KINDS, Equipment, Item, Line, PidModel
from ..profile import Profile, format_size


@dataclass(frozen=True)
class Finding:
    rule: str
    severity: str  # error | warning
    where: str
    message: str

    def __str__(self) -> str:
        return f"{self.severity.upper():7s} {self.rule:7s} {self.where}: {self.message}"


@dataclass(frozen=True)
class RuleDef:
    id: str
    severity: str
    fn: Callable


RULES: dict[str, RuleDef] = {}


def rule(rule_id: str, severity: str = "error"):
    def deco(fn):
        if rule_id in RULES:
            raise ValueError(f"rule {rule_id} registered twice")
        RULES[rule_id] = RuleDef(rule_id, severity, fn)
        return fn
    return deco


def is_block(item: Item) -> bool:
    return item.kind == "valve" and item.role in (None, "block")


class Context:
    """Indexes over a model that the checks share."""

    def __init__(self, model: PidModel, profile: Profile):
        self.m = model
        self.p = profile
        self.lines = model.lines
        self.equipment = {e.tag: e for e in model.equipment}
        self.fluids = {f.id: f for f in model.fluids}
        self.instruments = {i.tag: i for i in model.instruments}
        self.loops = {lp.id: lp for lp in model.loops}
        self.tees: dict[str, tuple[Line, int]] = {}
        for ln in self.lines:
            for i, it in enumerate(ln.items):
                # A three-way valve's port C takes a line the way a tee does.
                if (it.kind == "tee" or it.three_way) and it.id:
                    self.tees.setdefault(it.id, (ln, i))
        self.item_tags: dict[str, Item] = {}
        for it, *_ in self.all_items():
            if it.tag and it.kind not in SIDE_KINDS:
                self.item_tags.setdefault(it.tag, it)

    # ------------------------------------------------------------ endpoints

    @staticmethod
    def endpoint(ep: str) -> tuple[str, str, Optional[str]]:
        """('equipment', tag, nozzle) | ('tee', id, None) | ('bl'|'utility'|'open', text, None)."""
        for prefix in ("tee", "bl", "utility", "open"):
            if ep.startswith(prefix + ":"):
                return prefix, ep[len(prefix) + 1:].strip(), None
        if ":" in ep:
            tag, noz = ep.rsplit(":", 1)
            return "equipment", tag.strip(), noz.strip()
        return "unknown", ep, None

    def nozzle_of(self, ep: str):
        kind, tag, noz = self.endpoint(ep)
        if kind != "equipment" or tag not in self.equipment:
            return None
        return self.equipment[tag].nozzle(noz)

    def lines_at(self, eq: Equipment, service: str, end: str) -> list[Line]:
        """Lines whose ``end`` ('from' or 'to') is a nozzle of ``eq`` with this id or service."""
        out = []
        for ln in self.lines:
            kind, tag, noz = self.endpoint(ln.from_ if end == "from" else ln.to)
            if kind == "equipment" and tag == eq.tag:
                n = eq.nozzle(noz)
                if noz == service or (n is not None and n.service == service):
                    out.append(ln)
        return out

    def lines_from_tees(self, line: Line, lo: int = -1, hi: int = 10**9) -> list[Line]:
        """Branch lines that start at a tee on ``line`` whose index is in (lo, hi)."""
        ids = {it.id for i, it in enumerate(line.items) if it.kind == "tee" and it.id and lo < i < hi}
        out = []
        for ln in self.lines:
            k, a, _ = self.endpoint(ln.from_)
            if k == "tee" and a in ids:
                out.append(ln)
        return out

    def bypasses(self, line: Line, idx: int) -> list[Line]:
        """Lines that leave ``line`` at a tee before ``idx`` and rejoin it after ``idx``."""
        out = []
        for ln in self.lines:
            ka, a, _ = self.endpoint(ln.from_)
            kb, b, _ = self.endpoint(ln.to)
            if ka == kb == "tee" and a in self.tees and b in self.tees:
                (la, ia), (lb, ib) = self.tees[a], self.tees[b]
                if la is line and lb is line and ia < idx < ib:
                    out.append(ln)
        return out

    # ------------------------------------------------------------ fluids and specs

    def fluid(self, line: Line):
        return self.fluids.get(line.fluid)

    def hazardous(self, line: Line) -> bool:
        return self.p.is_hazardous(self.fluid(line))

    def spec_at(self, line: Line, idx: int, _depth: int = 0) -> str:
        cur = self.start_spec(line, _depth)
        for it in line.items[:idx]:
            if it.kind == "spec_break" and it.spec:
                cur = it.spec
        return cur

    def start_spec(self, line: Line, _depth: int = 0) -> str:
        k, a, _ = self.endpoint(line.from_)
        if k == "tee" and a in self.tees and _depth < 20:
            parent, pidx = self.tees[a]
            if parent is not line:
                return self.spec_at(parent, pidx, _depth + 1)
        return line.spec

    # ------------------------------------------------------------ sizes

    def sized(self, line: Line) -> list[tuple[int, Item, float]]:
        """Each item with the line size in effect where it sits (before a reducer acts)."""
        noz = self.nozzle_of(line.from_)
        cur = noz.size if noz is not None and noz.size else line.size
        out = []
        for i, it in enumerate(line.items):
            out.append((i, it, cur))
            if it.in_path and it.kind == "reducer" and it.size:
                cur = it.size
        return out

    def end_size(self, line: Line) -> float:
        s = self.sized(line)
        if not s:
            noz = self.nozzle_of(line.from_)
            return noz.size if noz is not None and noz.size else line.size
        i, it, cur = s[-1]
        return it.size if it.in_path and it.kind == "reducer" and it.size else cur

    # ------------------------------------------------------------ iteration and labels

    def all_items(self) -> Iterable[tuple[Item, Optional[float], Optional[Line], Optional[Equipment], int]]:
        """Every item, in lines and on nozzles: (item, size, line, equipment, index)."""
        for ln in self.lines:
            for i, it, size in self.sized(ln):
                yield it, size, ln, None, i
        for e in self.m.equipment:
            for n in e.nozzles:
                for i, it in enumerate(n.items):
                    yield it, n.size, None, e, i

    def line_label(self, line: Line) -> str:
        try:
            return f"line {self.p.line_number(line)}"
        except Exception:
            return f"line {line.seq}"

    @staticmethod
    def item_label(item: Item, idx: int) -> str:
        if item.tag:
            return item.tag
        name = " ".join(x for x in (item.type, item.kind.replace("_", " ")) if x)
        if item.role:
            name = f"{item.role} {name}"
        return f"{name} (item {idx + 1})"

    def where(self, line: Line, item: Optional[Item] = None, idx: int = 0) -> str:
        w = self.line_label(line)
        return f"{w}, {self.item_label(item, idx)}" if item is not None else w

    @staticmethod
    def size_text(s: Optional[float]) -> str:
        return f'{format_size(s)}"' if s else "?"


def _suppressed(rule_id: str, subjects) -> bool:
    for s in subjects or ():
        for b in getattr(s, "basis", None) or ():
            if b.rule == rule_id:
                return True
    return False


def run_detailed(model: PidModel, profile: Optional[Profile] = None, only: Optional[set[str]] = None):
    """[(finding, subjects)] and the Context they refer to (over the expanded model)."""
    from . import checks  # noqa: F401  (registers the rules)

    profile = profile or Profile.load(model.profile)
    if not model.expanded:
        from ..templates import expand

        model = expand(model, profile)
    ctx = Context(model, profile)
    out = []
    for rid, rd in RULES.items():
        if only and rid not in only:
            continue
        for message, where, subjects in rd.fn(ctx):
            if not _suppressed(rid, subjects):
                out.append((Finding(rid, rd.severity, where, message), tuple(subjects or ())))
    order = {"error": 0, "warning": 1}
    out.sort(key=lambda fs: (order.get(fs[0].severity, 2), fs[0].rule, fs[0].where))
    return out, ctx


def run(model: PidModel, profile: Optional[Profile] = None, only: Optional[set[str]] = None) -> list[Finding]:
    return [f for f, _ in run_detailed(model, profile, only)[0]]
