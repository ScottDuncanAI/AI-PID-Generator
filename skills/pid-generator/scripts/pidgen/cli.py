"""Build a P&ID set from a model and review it.

    python -m pidgen build model.json -o out/ [--no-render] [--profile NAME]

One build is one round of the review loop:

1. ``check_model``: engineering practices, before anything is drawn.
2. Each sheet is drawn to ``out/<drawing number>.svg``.
3. ``check_drawing``: the drawing says what the model says.
4. ``check_layout``: nothing overlaps, crosses or dangles.
5. ``check_set``: connector pairs, zones and tags across the sheets.
6. The deliverables from the same model: ``<title>.dexpi.xml`` (written only
   when it passes the XSD and the metamodel check), the lists as CSV and
   ``lists.xlsx`` in ``out/lists/``, and, unless ``--no-render``, the set as
   one PDF.
7. Unless ``--no-render``, each sheet is rendered to PNG and cut into close-up
   crops in ``out/review/`` for the visual review.
8. ``out/review.md`` lists every finding with its zone, the crops to look at,
   the outputs, and the assumptions register.

Fix what the review finds in the model or its layout hints, never in the SVG,
and build again. The exit code is the number of findings that block issue:
model errors plus drawing, layout, builder and set findings, and a DEXPI
file that does not validate, capped at 125. Model
warnings are listed but do not count.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import unicodedata
from pathlib import Path

from pydantic import ValidationError

from . import check_drawing, check_layout, check_model, check_set, draw, lists, pdf, signoff
from .dexpi import map_model
from . import legend as legend_mod
from . import sheets as sheets_mod
from .model import load
from .templates import TemplateError
from .profile import Profile
from .sheet import SheetBuilder

CROP_GRID = (3, 2)   # columns x rows over the drawing area


# Letters that Unicode does not split into a base letter and an accent, spelled out instead of lost
_SPELLED = str.maketrans({"æ": "ae", "Æ": "AE", "ø": "o", "Ø": "O", "å": "aa", "Å": "AA", "œ": "oe", "Œ": "OE",
                          "ß": "ss", "ð": "d", "Ð": "D", "þ": "th", "Þ": "Th", "ł": "l", "Ł": "L", "đ": "d", "Đ": "D"})


def _file_stem(number: str) -> str:
    """A file name from a sheet number or a title: "Kølevand" gives "Kolevand", "Vérin" gives "Verin"."""
    s = unicodedata.normalize("NFKD", number.replace("&", "").translate(_SPELLED))
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^A-Za-z0-9._-]+", "", s) or "sheet"


def _crops(png, out_dir, stem, geometry, width):
    """Cut the drawing area into overlapping close-ups, named by the zones they cover."""
    try:
        from PIL import Image
    except ImportError:
        return []
    im = Image.open(png).convert("RGB")
    k = im.width / geometry.w
    x0, y0, x1, y1 = geometry.draw_area
    y0 = geometry.frame[1]
    cols, rows = CROP_GRID
    cw, rh = (x1 - x0) / cols, (y1 - y0) / rows
    pad = 60
    made = []
    for r in range(rows):
        for c in range(cols):
            bx0, by0 = x0 + c * cw - pad, y0 + r * rh - pad
            bx1, by1 = x0 + (c + 1) * cw + pad, y0 + (r + 1) * rh + pad
            z0 = geometry.zone_of(bx0 + pad, by0 + pad)
            z1 = geometry.zone_of(bx1 - pad - 1, by1 - pad - 1)
            box = tuple(int(v * k) for v in (max(0, bx0), max(0, by0), min(geometry.w, bx1), min(geometry.h, by1)))
            crop = im.crop(box)
            scale = 1400 / crop.width
            crop = crop.resize((1400, int(crop.height * scale)), Image.LANCZOS)
            name = f"{stem}-{z0}-{z1}.png"
            crop.save(out_dir / name)
            made.append((name, f"{z0} to {z1}"))
    return made


def place_connectors(views, profile, offset=0, count=None) -> None:
    """Pass 1 of a build: draw each sheet once to find where its connectors land, then give every
    connector its partner's zone. Pass 2 draws each sheet with those zones."""
    count = count or len(views) + offset
    positions = {}
    for no, v in enumerate(views, 1 + offset):
        b = SheetBuilder(v.model, profile, v.number, sheet_no=no, sheet_count=count, connectors=v.connectors)
        b.build()
        for (cid, which), P in b.conn_pos.items():
            positions[(v.number, cid, which)] = b.g.zone_of(*P)
    sheets_mod.fill_zones(views, positions)


def build(model_path, out, profile_name=None, render=True, width=3400) -> int:
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    try:
        model = load(model_path)
    except (ValidationError, TemplateError) as e:
        print(f"model does not validate:\n{e}")
        return 1
    profile = Profile.load(profile_name or model.profile)
    md = [f"# Review: {model.title}", "", f"Model: `{model_path}`", ""]
    blocking = 0

    findings = check_model.check(model, profile)
    errors = [f for f in findings if f.severity == "error"]
    blocking += len(errors)
    md += ["## 1. Engineering practices (check_model)", ""]
    md += [f"- `{f.severity}` **{f.rule}** {f.where}: {f.message}" for f in findings] or ["None."]
    md.append("")

    try:
        views = sheets_mod.split(model, profile)
    except sheets_mod.SheetError as e:
        print(f"model cannot be split into sheets: {e}")
        return 1
    legend_on = legend_mod.wanted(model)
    legend_no = legend_mod.legend_number(profile) if legend_on else None
    count = len(views) + (1 if legend_on else 0)
    offset = 1 if legend_on else 0
    connectors = [c for v in views for c in v.connectors]

    place_connectors(views, profile, offset, count)

    summary = []
    drawn_sheets = {}
    all_crops: list[str] = []
    if render and (out / "review").exists():
        for old in (out / "review").glob("*.png"):  # close-ups of sheets that no longer exist
            old.unlink()
    if legend_on:
        svg_text, legend_issues = legend_mod.build_legend(
            model, profile, legend_no, 1, count, [(legend_no, "Legend and drawing index")] +
            [(v.number, v.model.sheets[0].title if v.model.sheets else v.number) for v in views], connectors)
        legend_svg = out / f"{_file_stem(legend_no)}.svg"
        legend_svg.write_text(svg_text, encoding="utf-8", newline="\n")
        layout, _ = check_layout.find(str(legend_svg))
        blocking += len(legend_issues) + len(layout)
        summary.append((legend_no, len(legend_issues), 0, len(layout)))
        md += [f"## {legend_no} (legend)", "", f"Sheet: `{legend_svg.name}`", ""]
        md += [f"- {x}" for x in legend_issues + layout] or ["No findings."]
        md.append("")
        if render:
            _render(legend_svg, out / f"{_file_stem(legend_no)}.png", width, md)
    for no, v in enumerate(views, 1 + offset):
        number = v.number
        stem = _file_stem(number)
        b = SheetBuilder(v.model, profile, number, sheet_no=no, sheet_count=count, connectors=v.connectors)
        svg = out / f"{stem}.svg"
        b.save(svg)
        drawn_sheets[number] = svg
        drawn = check_drawing.check(v.model, svg, profile, number)
        layout, _ = check_layout.find(str(svg))
        blocking += len(b.issues) + len(drawn) + len(layout)
        summary.append((number, len(b.issues), len(drawn), len(layout)))
        md += [f"## {number}", "", f"Sheet: `{svg.name}`", ""]
        md += ["### Builder (what it could not place well)", ""]
        md += [f"- {x}" for x in b.issues] or ["None."]
        md += ["", "### Drawing against model (check_drawing)", ""]
        md += [f"- **{f.rule}** {f.where}: {f.message}" for f in drawn] or ["None."]
        md += ["", "### Layout (check_layout)", ""]
        md += [f"- {x} [zone {_zone_in(x, b.g)}]" if _zone_in(x, b.g) else f"- {x}" for x in layout] or ["None."]
        if render:
            png = out / f"{stem}.png"
            if _render(svg, png, width, md):
                rev = out / "review"
                rev.mkdir(exist_ok=True)
                crops = _crops(png, rev, stem, b.g, width)
                md += ["", "### Visual review", "",
                       f"Look at `{png.name}` whole, then at each close-up, against "
                       "`references/review-checklist.md`:", ""]
                md += [f"- `review/{n}` (zones {z})" for n, z in crops]
                all_crops += [f"review/{n}" for n, _ in crops]
        md.append("")

    set_findings = check_set.check(model, drawn_sheets, legend=legend_no)
    blocking += len(set_findings)
    md += ["## The set (check_set)", ""]
    md += [f"- **{f.rule}** {f.where}: {f.message}" for f in set_findings] or ["None."]
    pairs = sorted({(c.id, c.kind) for c in connectors})
    if pairs:
        md += ["", "Connector pairs:", ""]
        for cid, kind in pairs:
            ends = sorted((c for c in connectors if c.id == cid), key=lambda c: c.which != "to")
            md.append(f"- {kind} {cid}: " + "; ".join(f"{c.which.upper()} on {c.sheet} ({c.zone}) -> {c.partner_sheet} "
                                                     f"({c.partner_zone})" for c in ends))
    md.append("")

    # Deliverables, from the same model and the same connector zones as the sheets.
    md += ["## Outputs", ""]
    ex = map_model.write(model, profile, out / f"{_file_stem(model.title.split()[0])}.dexpi.xml")
    if not ex.validation.ok:
        blocking += 1
    md += ["```", ex.report(), "```", ""]
    written = lists.write(lists.build_lists(model, profile, views), out / "lists", model.title)
    md += ["Lists: " + ", ".join(f"`lists/{p.name}`" for p in written), ""]
    pdf_line = "PDF: not made (--no-render)"
    if render:
        order = ([out / f"{_file_stem(legend_no)}.svg"] if legend_on else []) + list(drawn_sheets.values())
        try:
            pdf_line = "PDF: " + pdf.make_set(order, out / f"{_file_stem(model.title.split()[0])}-set.pdf")
        except Exception as e:  # the PDF is a convenience; the checks are not
            pdf_line = f"PDF: failed ({e})"
    md += [pdf_line, ""]

    reg = check_model.basis_register(model)
    md += ["## Assumptions register", ""]
    md += [f"- {w} ({r}): {why}" for w, r, why in reg] or ["None recorded."]
    md += ["", "## Holds", ""] + ([f"- {h}" for h in model.holds] or ["None."])
    md.append("")
    # The verdict goes first: a reader of review.md sees at once whether the set may be delivered.
    open_tiles = signoff.write(out, all_crops) if render and all_crops else None
    if blocking:
        status = (f"**Status: NOT DELIVERABLE.** {blocking} blocking finding(s) below. Fix every one, build again, "
                  "then do the visual review.")
    elif open_tiles:
        status = (f"**Status: checks clean, visual review open.** {open_tiles} close-up(s) in `{signoff.FILE}` are "
                  "not yet marked clean. Look at each one; `python -m pidgen signoff` must pass before delivery.")
    elif open_tiles is None:
        status = "**Status: checks clean; no close-ups were made, so the visual review cannot be signed off.**"
    else:
        status = "**Status: checks clean and every close-up signed off.**"
    md[3:3] = [status, ""]
    (out / "review.md").write_text("\n".join(md), encoding="utf-8", newline="\n")

    print(f"model: {len(errors)} errors, {len(findings) - len(errors)} warnings")
    for number, nb, nd, nl in summary:
        print(f"{number}: builder {nb}, drawing {nd}, layout {nl}")
    print(f"set: {len(set_findings)} findings, {len(pairs)} connector pairs")
    print(ex.report().splitlines()[0])
    print(f"lists: {len(written)} files; {pdf_line}")
    print(f"review: {out / 'review.md'}")
    if open_tiles:
        print(f"visual review: {open_tiles} close-up(s) to look at and mark in {out / signoff.FILE}")
    return min(blocking, 125)


def _render(svg, png, width, md) -> bool:
    try:
        draw.render(str(svg), str(png), width=width)
        return True
    except Exception as e:  # rendering is optional; the checks are not
        md += ["", f"Rendering {svg.name} failed: {e}"]
        return False


def _zone_in(finding, g):
    m = re.search(r"at \((\d+(?:\.\d+)?),\s*(\d+(?:\.\d+)?)\)", finding)
    return g.zone_of(float(m.group(1)), float(m.group(2))) if m else ""


#: Subcommands that are another module's command line.
DELEGATES = {
    "check": ("check_model", "check the model against the practice rules"),
    "elaborate": ("elaborate", "add what the practice rules demand and the model lacks"),
    "expand": ("templates", "expand template calls; --list shows the templates"),
    "from-pfd": ("from_pfd", "read a PFD-generator SVG into a starter model"),
    "dexpi": ("dexpi.map_model", "write the model as DEXPI 2.0.1"),
    "lists": ("lists", "write the equipment, line, instrument, valve and connector lists"),
    "signoff": ("signoff", "pass only when there are no findings and every close-up is reviewed and clean"),
    "gold": ("gold", "write the model as a pid-to-kg gold file, to score a reading of the PDF"),
}


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in DELEGATES:
        import importlib

        mod = importlib.import_module(f".{DELEGATES[argv[0]][0]}", __package__)
        return mod.main(argv[1:])
    ap = argparse.ArgumentParser(prog="pidgen", description=__doc__.split("\n\n")[0],
                                 epilog="Also: " + "; ".join(f"pidgen {k}: {v[1]}" for k, v in DELEGATES.items()))
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="draw every sheet, check it and write review.md")
    b.add_argument("model")
    b.add_argument("-o", "--out", default="out")
    b.add_argument("--profile")
    b.add_argument("--no-render", action="store_true", help="skip PNG and close-ups (CI, or no renderer)")
    a = ap.parse_args(argv)
    if a.cmd == "build":
        return build(a.model, a.out, a.profile, render=not a.no_render)
    return 2


if __name__ == "__main__":
    sys.exit(main())
