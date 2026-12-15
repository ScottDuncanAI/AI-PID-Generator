"""Write a model as a pid-to-kg "gold" file, to score a reading of the drawings.

    python -m pidgen gold model.json -o gold.json

The round trip: build the set, have the pid-to-kg skill read the PDF into a
knowledge graph, then score the graph against this file with pid-to-kg's
``eval_kg.py``. If a reader that has only the PDF gets the same tags, the same
equipment-to-equipment flow (across sheets, through the off-page connectors),
the same instrument locations and the same loops, the drawing says what the
model says, unambiguously.

The gold file holds:

- ``sheets``: the process sheets (the legend sheet has no plant on it).
- ``tags``: every tagged item drawn: equipment, instruments and tagged line or
  nozzle items (control valves, relief valves, flow elements, orifices).
- ``feeds``: equipment to equipment, following lines through tees. Battery
  limits and utility headers are not equipment, so ``feeds_scope`` is
  ``"equipment"``.
- ``instrument_at``: for each instrument that touches the process, the
  equipment it is on, or the nearest equipment on its line.
- ``loops``: each controller's loop, keyed as pid-to-kg keys loops (first
  letter and number, ``F-202``), with every tag that shares that letter and
  number, plus its measurement and final elements.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

from .isa import parse_isa_tag
from .model import PidModel, load


class _Net:
    """The piping as a directed graph: equipment, tees and instrument taps are nodes, joined
    in flow order along each line. Feeds and instrument locations are walks on it."""

    def __init__(self, model: PidModel):
        self.equipment = {e.tag for e in model.equipment}
        self.down: dict[str, list[str]] = defaultdict(list)
        self.up: dict[str, list[str]] = defaultdict(list)
        for ln in model.lines:
            chain = [self._node(ln.from_)]
            for it in ln.items:
                if (it.kind == "tee" or it.three_way) and it.id:
                    chain.append(f"tee:{it.id}")
                elif it.tag and it.kind in ("tap", "thermowell", "flow_element"):
                    chain.append(f"tap:{it.tag}")
            chain.append(self._node(ln.to))
            for a, b in zip(chain, chain[1:]):
                if a and b:
                    self.down[a].append(b)
                    self.up[b].append(a)

    def _node(self, ep: str) -> str:
        kind, _, rest = ep.partition(":")
        if kind == "tee":
            return f"tee:{rest}"
        if kind in self.equipment:
            return kind
        return f"{kind}:{rest}"   # battery limit, utility, open end, off-page

    def reach(self, start: str, direction: str) -> list[set[str]]:
        """Equipment met first on each walk from start, by depth: [{nearest...}, ...]."""
        nxt = self.down if direction == "down" else self.up
        seen, frontier, found = {start}, [start], []
        while frontier:
            layer, hits = [], set()
            for n in frontier:
                for m in nxt[n]:
                    if m in seen:
                        continue
                    seen.add(m)
                    if m in self.equipment:
                        hits.add(m)
                    else:
                        layer.append(m)
            if hits:
                found.append(hits)
            frontier = layer
        return found

    def feeds(self) -> set[tuple[str, str]]:
        out = set()
        for e in self.equipment:
            for hits in self.reach(e, "down"):
                out |= {(e, h) for h in hits if h != e}
        return out

    def nearest(self, node: str) -> str | None:
        """The equipment a reader would place this tap at: the nearest upstream equipment when it
        is unique (a gauge on a pump discharge is at the pump), else the nearest downstream."""
        for direction in ("up", "down"):
            r = self.reach(node, direction)
            if r and len(r[0]) == 1:
                return next(iter(r[0]))
        return None


def gold(model: PidModel, legend: str | None = None) -> dict:
    net = _Net(model)
    feeds = sorted(net.feeds())
    tags = [e.tag for e in model.equipment] + [i.tag for i in model.instruments]
    at = {}
    for ln in model.lines:
        for it in ln.items:
            if it.tag and it.kind not in ("tap", "thermowell"):
                tags.append(it.tag)
            if it.tag and it.kind in ("tap", "thermowell", "flow_element"):
                eq = net.nearest(f"tap:{it.tag}")
                if eq:
                    at[it.tag] = eq
                    if it.kind == "flow_element":
                        at[it.tag.replace("FE", "FT", 1)] = eq
    for e in model.equipment:
        for nz in e.nozzles:
            for it in nz.items:
                if it.tag:
                    if it.kind not in ("tap", "thermowell"):
                        tags.append(it.tag)
                    at[it.tag] = e.tag
    instruments = {i.tag for i in model.instruments}
    at = {t: eq for t, eq in at.items() if t in instruments}
    tags = sorted(set(tags))

    loops = {}
    for lp in model.loops:
        p = parse_isa_tag(lp.controller)
        if not p:
            continue
        key = f"{p.letters[0]}-{p.number}"
        equipment = {e.tag for e in model.equipment}
        members = {t for t in tags if t not in equipment and (q := parse_isa_tag(t))
                   and q.letters[0] == p.letters[0] and q.number == p.number}
        members |= {lp.measurement, lp.controller, *lp.final}
        loops[key] = sorted(m for m in members if m in tags)
    sheets = [s.number for s in model.sheets if s.number != legend]
    return {"sheets": sheets, "tags": tags, "feeds": [list(f) for f in feeds], "instrument_at": dict(sorted(at.items())),
            "loops": loops, "feeds_scope": "equipment"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("model")
    ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args(argv)
    model = load(a.model)
    from . import legend

    g = gold(model, legend=legend.LEGEND_NUMBER)
    Path(a.out).write_text(json.dumps(g, indent=1) + "\n", encoding="utf-8")
    print(f"{len(g['tags'])} tags, {len(g['feeds'])} feeds, {len(g['instrument_at'])} instrument locations, "
          f"{len(g['loops'])} loops on {len(g['sheets'])} sheets -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
