"""The visual review sign-off: one entry per close-up, which a reviewer must look at and mark.

The automated checks catch what geometry can catch. They do not see what a person sees: a line that
looks as if it leads nowhere, a stem drawn as an arrow, a signal that reads as part of a pipe, a
label hidden under something, an arrangement no plant would build. So every close-up the build cuts
has an entry in ``out/visual-review.md``:

    ## PID-505-A8-B6.png
    hash: 3f9c2a...
    verdict: pending

The reviewer opens each close-up and sets ``verdict:`` to ``clean``, or to ``defects:`` followed by what
is wrong. A build keeps a verdict only while its close-up is unchanged; when the image changes, the
entry goes back to ``pending``. ``pidgen signoff <out>`` passes only when ``review.md`` has no blocking
findings and every close-up is marked ``clean``. A set is not delivered until it passes.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

FILE = "visual-review.md"

#: What the reviewer looks for in every close-up. These are the defects people have found that the
#: geometric checks missed or could miss; each close-up is checked against all of them.
LOOK_FOR = [
    "A line, signal or label sits on, under or along something it is not part of",
    "A signal line runs along or through a process line, or vanishes into one",
    "A line, signal or arrow ends in empty space or leads nowhere a reader can follow",
    "A valve stem or actuator is missing, broken, or drawn as an arrow instead of a line",
    "A fitting (reducer, strainer, valve) sits inside an equipment symbol",
    "A label is hidden, clipped, or too far from what it names",
    "A line runs unrealistically close to equipment it does not connect to",
    "Instruments or valves are crowded so that it is unclear what belongs to what",
    "An arrangement no plant would build (a relief valve upside down, a drain pointing up)",
]

_ENTRY = re.compile(r"^## (?P<name>\S+)\s*\nhash: (?P<hash>\w+)\s*\nverdict: (?P<verdict>.*)$", re.M)


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def read(out: Path) -> dict[str, tuple[str, str]]:
    """name -> (hash, verdict) from an existing sign-off file."""
    f = out / FILE
    if not f.exists():
        return {}
    return {m["name"]: (m["hash"], m["verdict"].strip()) for m in _ENTRY.finditer(f.read_text(encoding="utf-8"))}


def write(out: Path, crops: list[str]) -> int:
    """Write the sign-off file for these close-ups (paths relative to ``out``), keeping each verdict whose
    close-up has not changed. Returns how many entries are not ``clean``."""
    old = read(out)
    lines = ["# Visual review sign-off", "",
             "Open every close-up below at full size and look for each of these:", ""]
    lines += [f"- {x}" for x in LOOK_FOR]
    lines += ["", "Then set its `verdict:` to `clean`, or to `defects:` and what is wrong. Fix defects in the "
              "model and build again; a close-up that changes goes back to `pending`. "
              "`python -m pidgen signoff <out>` must pass before the set is delivered.", ""]
    open_ = 0
    for rel in crops:
        name = Path(rel).name
        h = _digest(out / rel)
        verdict = old[name][1] if name in old and old[name][0] == h else "pending"
        if verdict != "clean":
            open_ += 1
        lines += [f"## {name}", f"hash: {h}", f"verdict: {verdict}", ""]
    (out / FILE).write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return open_


def status(blocking: int, open_tiles: int | None) -> str:
    """The status line at the top of review.md: whether the set may be delivered, and if not, what is left.
    ``open_tiles`` is the number of close-ups not marked clean, or None when no close-ups were made."""
    if blocking:
        return (f"**Status: NOT DELIVERABLE.** {blocking} blocking finding(s) below. Fix every one, build again, "
                "then do the visual review.")
    if open_tiles:
        return (f"**Status: checks clean, visual review open.** {open_tiles} close-up(s) in `{FILE}` are "
                "not yet marked clean. Look at each one; `python -m pidgen signoff` must pass before delivery.")
    if open_tiles is None:
        return "**Status: checks clean; no close-ups were made, so the visual review cannot be signed off.**"
    return "**Status: checks clean and every close-up signed off.**"


#: The status lines that depend on the verdicts alone, which the reviewer changes after the build
_REVIEWED = ("**Status: checks clean, visual review open.**", "**Status: checks clean and every close-up signed off.**")


def refresh_status(out: Path) -> bool:
    """Bring the status line of review.md up to date with the verdicts in the sign-off file. The build
    writes the line before anyone has looked at a close-up, so without this it says the review is open
    after every close-up has been marked clean. A blocking finding needs a new build, so that line is
    left as it is. A close-up that is missing or has changed since its verdict counts as not reviewed,
    as it does in check(). Returns whether the line changed."""
    f = out / "review.md"
    entries = read(out)
    if not f.exists() or not entries:
        return False
    lines = f.read_text(encoding="utf-8").split("\n")
    rev = out / "review"
    new = status(0, sum(verdict != "clean" or not (rev / name).exists() or _digest(rev / name) != digest
                        for name, (digest, verdict) in entries.items()))
    for i, line in enumerate(lines):
        if line.startswith(_REVIEWED):
            if line == new:
                return False
            lines[i] = new
            f.write_text("\n".join(lines), encoding="utf-8", newline="\n")
            return True
    return False


def blocking_in_review(out: Path) -> list[str]:
    """Blocking findings recorded in review.md: anything listed under a sheet's builder, drawing or layout
    heading, or under the set."""
    f = out / "review.md"
    if not f.exists():
        return ["review.md is missing: build first"]
    found, heading = [], ""
    for line in f.read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            heading = line
            continue
        if line.startswith("Connector pairs"):
            heading = "pairs"  # the list that follows is information, not findings
            continue
        if not line.startswith("- "):
            continue
        if heading.startswith(("### Builder", "### Drawing", "### Layout", "## The set")) or \
                ("legend" in heading and "Sheet:" not in line):
            found.append(f"{heading.lstrip('# ')}: {line[2:]}")
    return found


def check(out: Path) -> list[str]:
    problems = blocking_in_review(out)
    rev = out / "review"
    crops = sorted(rev.glob("*.png")) if rev.exists() else []
    if not crops:
        problems.append("no close-ups: build with rendering on")
    entries = read(out)
    for p in crops:
        e = entries.get(p.name)
        if e is None:
            problems.append(f"{p.name}: not in {FILE}; build again")
        elif e[0] != _digest(p):
            problems.append(f"{p.name}: changed since it was reviewed")
        elif e[1] != "clean":
            problems.append(f"{p.name}: verdict is '{e[1]}'")
    return problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="pidgen signoff",
                                 description="Pass only when the build has no blocking findings and every "
                                             "close-up has been reviewed and marked clean.")
    ap.add_argument("out", help="the build's output folder")
    a = ap.parse_args(argv)
    if refresh_status(Path(a.out)):
        print("review.md: status brought up to date with the verdicts")
    problems = check(Path(a.out))
    if problems:
        print(f"NOT DELIVERABLE: {len(problems)} open item(s)")
        for p in problems:
            print(f"- {p}")
        return 1
    print("signed off: no blocking findings, every close-up reviewed and clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
