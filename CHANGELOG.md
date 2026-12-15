# Changelog

## 0.1.0 (unreleased)

P&ID sets of one or more sheets, drawn from a checked model and reviewed, with templates for repeated arrangements and off-page connector pairs made by code, and the set's PDF, lists and DEXPI file made from the same model. See `docs/PLAN.md`.

- Fixed: no line could reach the third port (C) of a three-way valve, so it was drawn open and a mixing or diverting line had to end on a tee beside the valve, with no check to say so. A line now starts or ends on port C as `tee:<id>`, with the valve's id: the builder draws it to port C, on the side away from the actuator; `check_drawing` checks that it ends there; the DEXPI valve gets its third node and `NumberOfPorts` ThreePortValve; and the line list names the port. LIN-02 reports a three-way valve with nothing on port C.
- Fixed: a second tap (`second_tap`) on an equipment nozzle was never drawn, and nothing said so: the second impulse leads were run before the nozzle taps were placed. A lead whose balloon is not drawn yet now waits until the nozzle taps are, and only then is a missing balloon reported.
- Fixed: on Windows the renderer looked for Chrome and Edge only under Program Files, so a browser installed for one user (under `%LOCALAPPDATA%`), or one on PATH, was not found and the PNG, the close-ups and the vector PDF could not be made without Cairo. It now looks there too, and the environment variable `PIDGEN_CHROME` names a browser anywhere, `chrome-headless-shell` included. The error when nothing can render says so.
- Fixed: letters outside A–Z vanished from file names made from sheet numbers and the model title, so "Kølevand" became `Klevand.dexpi.xml`. They are now spelled out (æ as ae, ø as o, å as aa) or lose only their accent (é as e); `check_set` finds the sheets by the same names. Names that were plain ASCII do not change.
- Fixed: the status line at the top of `review.md` was written by the build, before any close-up had been looked at, and never changed after, so a fully signed-off set still said "visual review open". `pidgen signoff` now brings it up to date with the verdicts in `visual-review.md` (a NOT DELIVERABLE line is left for the next build), and the four examples' status lines are refreshed.
- Fixed: a relief valve on a nozzle that faces down hung from its inlet, bonnet down, and no check said so (PSV-635 to PSV-637 on the CT-601 exchangers). Its inlet now drops past any items before the valve, turns out from under the equipment, and the valve lies on its side with its outlet towards the discharge, its tag beside it. A new blocking layout check (16) reports a relief valve drawn upside down. CT-601 is rebuilt and its close-ups reviewed again.
- Fixed: the tag in a SIS balloon ran across the sides of its diamond, so "PSHH" read as "PSHN" (B-503), and a four-letter tag still touched the PLC diamond. The text was sized for a width that did not depend on the diamond or on how high the line sits, and the number line was not fitted at all. Both lines now take the largest size at which their corners stay clear of the diamond actually drawn, the wider line nearer the centre. All four examples are rebuilt.
- Fixed: two signals into one valve actuator or machine, such as a controller output and a trip, ran down the same last stretch into its one signal point and read as a single arrow (the CT-601 fan motor, from TIC-613 and I-602). They now land side by side across the face of the signal point, each on the outline of the actuator or machine, and the layout check for two signals merged into one, which looked only at balloons, now covers actuators and machines too. CT-601 is rebuilt.
- Fixed: the profile had no service code for seawater or district heating, so a seawater cooler or a district heating substation could only be drawn with LIN-01 errors or under a code that says something else. Added `SW` (seawater) and the pair `DHS` and `DHR` (district heating supply and return), in the style of `CWS` and `CWR`.
- Fixed: the tag inside a vessel was centred on the symbol's box, which on a vertical vessel runs on past the shell to make room for the side nozzles, so the tag sat off to one side, and on a small vessel (a membrane expansion vessel) it ran across the wall. It is now centred on the straight shell, and set smaller when the shell is narrower than the tag. TK-101, C-201 and B-503 are rebuilt.
- Fixed: a vent on a horizontal run pointed down, and a drain up, when the line's layout flipped its branches, and a vent with a line just above it was turned to point down; either way it read as the other (the level bridles of C-201 and D-502 had their vents hanging down, capped). A vent on a horizontal run now always points up and a drain down; when there is no room above a vent, the builder says so instead of turning it. To make room for the two vents in the examples, the upper nozzle of the C-201 bridle is moved down (`top_pos` 0.62 to 0.72), and the line number of the D-502 bridle is pinned earlier along the line (620 to 545), which lets its vent come out from under the LV-511 bypass; C-201 and B-503 are rebuilt.
- Fixed: a check valve was hard to tell from a block valve: an open bowtie with a short disc line, much like a butterfly valve, or with a bar across it, much like a knife gate, and only a faint arrow above, which was marked as a drafting aid and safe to delete. The check valve symbols (swing and lift) are now solid on the outlet half, and the flow arrow is part of the symbol. The stop-check valve and the block valves do not change. All four examples are rebuilt.
- Fixed: a function block (such as `<` or `f(x)`) on a shared-display, PLC or SIS balloon hid the corner of its square frame: the block was tucked 6 into the corner of the balloon's box, which is empty beside a circle but filled by a square. On a square frame the block now meets the frame corner to corner; on a circle nothing changes. `check_layout` did not look at function blocks at all, so it never reported this; a new check reports a function block over a balloon or any other symbol. B-503 is rebuilt.
- Fixed: a valve or fitting sitting directly on a nozzle no longer loses the nozzle stub and floats off the vessel (B-503 V-503). New layout checks catch an unattached valve, a signal run along an impulse lead or another signal, and two signals merged into one at a balloon.
- B-503 example: combustion control redrawn as fully metered cross-limiting (boiler master PY-532, low select on the fuel setpoint, high select on the air setpoint, O2 trim on the ratio); proof-of-closure switches on the main gas block valves; pilot gas line labelled; V-503 water column with two level-transmitter taps and locked-open block valves. New rule TR-21: fired equipment needs cross-limited air/fuel control.
- Every close-up of all four examples has now been looked at and signed off (`pidgen signoff`); before this the shipped verdicts were all still `pending`.
- The worked examples are now also in `example outputs/` at the root of the repository, so they are one click from the front page. The copy in `skills/pid-generator/examples/` stays, so the examples go with the skill when it is copied; a test checks the two copies match. The README now opens with the C-201 column sheet. `PID-101.png` in the C-201 example is re-rendered from the current sheet.
- CT-601 example: an open recirculating cooling water system on three sheets, closed loop from
  the tower basin through P-601A/B to three exchangers and back to the spray header. P&ID-601 has
  the induced-draft tower, circulating pumps, side-stream filter, makeup on basin level and
  blowdown on conductivity. P&ID-602 has the water treatment: three chemical totes and metering
  pumps (inhibitor with tracer, hypochlorite, non-oxidising biocide), a coupon rack and a 3D
  TRASAR-type controller. P&ID-603 has a product cooler, a plate lube oil cooler and an air
  aftercooler with thermal reliefs on their cooling water side.
- Cooling tower symbol redrawn as an induced-draft counterflow cell: fan stack, fan, gearbox and
  motor, drift eliminators, spray header, fill, louvres and basin. Its `signal` anchor is a port,
  so a signal can end on the fan motor. Loops and interlocks can now drive any machine (fan,
  pump, blower) by name.
- Metering pump symbol: the stroke-adjust arrow now crosses the body diagonally, as drawn on
  industry P&IDs, instead of tracing the edge of the circle, and a `signal` anchor on the side of
  the body takes the dosing signal so it no longer lands on the adjust arrow's head.
- Profile: PVC chemical service spec `V1A`, raw water (`RW`) and blowdown (`CBD`) services.
- TR-06 no longer counts a relief, vent or drain off an exchanger's coolant side as the coolant
  return. PLC balloons shrink four-letter tags to fit inside their diamond. The equipment heading
  strip closes up when a sheet heads more items than fit at the usual spacing.
- Sheets are black on white only. Pipes, arrowheads, signals, symbols and text are all black, and
  fluids are told apart by the line number, not a colour, so a print, scan or copy loses nothing.
  The legend shows one line type for process and utility lines. The fluid colours remain only for
  reading input PFDs.
- Delivery gate for what a reader sees. Every build writes `out/visual-review.md` with one entry
  per close-up, `pending` until someone has looked at it and marked it `clean`; a close-up that
  changes goes back to `pending`. `python -m pidgen signoff <out>` passes only when no sheet has a
  blocking finding and every close-up is clean, and `review.md` opens with the set's status.
- Six new layout checks, all blocking: a signal arrow landing on nothing (10), a signal running
  along or through a pipe (11), a pipe hugging equipment it does not connect to (12), anything
  straddling the edge of the drawing area (13), an actuator with no visible stem (14), and two
  process lines drawn side by side too close (15).
- Drafting fixes found on the B-503 boiler set: valve stems are one stroke from body to actuator
  that cannot render as a marker; off-page connectors carry no "FROM"/"TO" (the arrow says it);
  open inlets get a flow arrowhead so they never read as a line to nowhere; a Y-strainer's leg
  hangs below a horizontal pipe even on a flipped layout; item labels slide along the line to
  clear symbols, other labels and signals; a PSV tag drops below the valve when its outlet
  fittings are in the way; `pump_set` reliefs can return to one destination per pump.
- B-503 example: a package boiler with its feedwater, deaeration, combustion, blowdown and
  chemical dosing systems on eight sheets, one chemical skid per sheet.
- Process design rulebook. Rules are attached by layer: the whole unit (`process-system.md`,
  SYS-01 to SYS-07), what equipment does (`traits.md`, TR-01 to TR-20), and the equipment family
  (`columns.md`, `vessels.md`, `exchangers.md`). `pidgen.families` gives each of the 28 equipment
  kinds a family and traits, with variants such as kettle, thermosiphon and forced reboilers, so one
  trait rule covers every kind that has the trait. 41 new rules, 16 checked automatically in
  `pidgen.rules.process`: inventory control on every level and pressure system, complete trips,
  sample points on products, low-low level pump trips, heat input controlled from the process,
  tube rupture by the 10/13 rule, coolant-side thermal relief, seal plans, two valves on
  light-ends drains, and column tray numbers, differential pressure and temperature profile.
- New model fields: `Equipment.type` (variant), `design_p2_barg` (second side of an exchanger),
  `seal_plan`, `traits`; `Nozzle.tray`; `Item.double` (two valves in series); the `light-ends`
  hazard. `pump_set` takes `seal_plan`, `sample_point` takes an `id`, and templates double the
  drains they make in light-ends service. `elaborate` doubles hand-written ones.
- Symbols drawn as P&IDs show them: manual valves are the body alone, with no handwheel, lever or
  stem; a stem is drawn only under an actuator; the globe has a solid dot and the ball a hollow
  circle; the eccentric reducer is flat on top (FOT), level on its line and labelled, with a new
  flat-on-bottom variant; the cap is a small half-round. The symbol check rejects a through symbol
  whose ends are not level, and the builder never tilts one. `tests/test_drafting_conventions.py`
  guards all of these.
- The builder draws interlock signals to pumps, a second valve for `double` drains, tray labels
  outside the column nozzle flange, the seal plan under each pump, and sample points with their
  closure. The layout check accepts a relief discharge ending at its labelled safe location.
- C-201 example redesigned to the new rules: column pressure by hot vapour bypass, kettle level
  control with the column sump floating on it, reboiler steam cascaded from a column temperature,
  low-low level trips on the reflux drum and kettle, a high pressure steam trip, cooling water
  relief for tube rupture, sample points, tray numbers, column differential pressure and
  temperatures, and seal plans. TK-101 gains a low-low level pump trip and a gauge glass. Both
  build with no findings. The C-201 round-trip score predates this revision.

- Nothing may overlap, and the build now enforces it. The layout check catches a line through a valve,
  cap or branch of another line; a branch stub across another line; a line through the wall of equipment;
  a nozzle flange inside the vessel; and text within 3 units of a line. An overlap is never turned into a
  hold: the set is not delivered until every sheet is clean and the visual overlap sweep passes.
- The builder points a vent, bleed or instrument branch away from another line when the other side is
  clear (never a drain upwards); `layout.branch` overrules it for one item.
- Nozzles on curved heads and ends sit on the drawn curve, read from the symbol's outline, with their
  flanges outside the vessel. Before, they started on the straight-shell line inside the head.
- Item tags move to the other side of their line when the usual side is too close to another line, and
  instrument signals are routed around valve tags.
- Fixed in the examples: the C-201 bridle vent on the LPG feed line, the C-201 head nozzles N1, N5 and N6,
  the V-202 level nozzles, the nozzle labels N1 and N6, the XV-103 tag on its trip signal, and the
  RO-203 tag against the 2090B bypass.
- Symbol library: the 52 CC0 symbols from the PFD generator (local `main`, 79ae93a), with the same file contract, so new symbols can flow back.
- Drawing engine: `pidgen.draw` (the PFD generator's `pid_lib.py`), `pidgen.symbols`, `pidgen.check_layout` and `pidgen.contact_sheet`, now importable as one package.
- ISA-5.1 tag parser `pidgen.isa`, ported from pid-to-kg with its letter tables inlined.
- DEXPI 2.0.1 writer and two-layer validator (XSD and metamodel) from pid-to-kg, with the DEXPI model files (CC BY 4.0).
- P&ID model (`pidgen.model`): equipment with nozzles, lines with ordered in-line and side items, instruments, loops, interlocks and sheets, as validated JSON. `python -m pidgen.model --schema` prints its JSON Schema.
- Standard profile `isa-ansi-d` (`pidgen.profile`): line number format and parsing, service codes, generic piping classes, insulation codes, hazard list and design policy.
- Engineering practices rulebook (`references/practices/`): 59 rules in 10 topics, each with its reason, exceptions and governing standard. Topics: isolation and DBB, valve selection, control valve stations, steam and condensate, pumps, relief, vents and drains, instruments, lines and utility connections.
- `pidgen.check_model`: 36 of those rules checked automatically, plus model consistency. A recorded `basis` overrides a rule for one item, and `--basis` prints the assumptions register.
- Example model `examples/tk101/model.json`: a heated hold tank with spared pumps, a level-control station, steam cascade, trap station, nitrogen blanket with DBB and an SIS feed trip.
- 42 new symbols (94 in all), drawn from scratch to the same file contract:
  - sheet elements: process, utility and signal off-page connectors, tie-in and battery limit
  - valve bodies: needle, angle, knife-gate and pinch
  - valves: lift check, stop-check, integral DBB, PVRV and vacuum breaker
  - a positioner
  - fittings: spec break, blind flange, cap, plug, flange pair, union, hose connection, basket and temporary strainers, sight glass, drain funnel, gooseneck vent, flame arrester, expansion joint, flexible hose and sample point
  - instruments: SIS balloon, interlock, auxiliary-panel balloon, orifice plate, magnetic, coriolis and vortex flowmeters, gauge glass, displacer, radar and diaphragm seal
- `pidgen.symbol_map`: maps every model item kind and type, instrument location and sheet element to its symbol. `check_model` reports item types that have no symbol.
- Tests for tag parsing, the symbol library, the drawing engine and the layout checker, DEXPI validation, profiles, the model, practices-to-checks agreement and one seeded design error per rule, run in CI.
- Sheet builder (`pidgen.sheet`) and sheet furniture (`pidgen.furniture`):
  - an ANSI D sheet with an A-D by 1-8 zone border, title block, revision table, notes and holds, and an equipment description strip
  - equipment placed from `at` or a zone `slot`, with nozzles drawn on the shell from `side` and `pos`
  - lines routed from nozzle to nozzle, tee or off-page connector, with optional bands, corridors and pins
  - valves and fittings spaced along their lines in model order, kept off corners, with a clear stretch reserved for the line number
  - bleeds, drains, vents and instrument taps on short branches with their root valves and closures; bypasses offset from their station
  - balloons sized to their tag, signals routed around balloons and equipment, interlock diamonds, PSVs with their outlet leg, and hops where lines cross
  - every element tagged with the model object it draws
- `pidgen.check_drawing`: compares the drawing with the model (DRW-01 to DRW-10). It checks that each item is drawn, is the right kind with the right tag, sits on its own line in model order, and that lines start and end at the right nozzles. It also checks line numbers, loop and interlock signals, and the title block.
- `pidgen.check_layout` now boxes rotated text correctly and returns its findings as a list (`find`).
- `python -m pidgen build`: one review round. It draws each sheet and runs all three checks, then renders the sheet, cuts it into zone close-ups, and writes `review.md`.
- `references/review-checklist.md`: the code checks, the visual checks, and which layout hint fixes which problem.
- Model layout hints: `Equipment.at`, `box`; `Nozzle.side`, `pos`; `Line.layout` (start, end, via, pin, flip); `Instrument.at`; `Interlock.at`; sheet revisions and status.
- The TK-101 example is laid out and built (`examples/tk101/out/`), with no findings from any check.
- Templates (`pidgen.templates`, `references/templates.md`): twelve arrangements written once from the practice rules and called from the model with `{"use": ...}`:
  - in a line: `cv_station`, `dbb`, `battery_limit`, `orifice_run`, `trap_station`, `psv_station`, `utility_connection`, `sample_point`
  - as assemblies: `pump_set`, `vessel_basics`, `level_bridle`, `utility_station`
  - options are validated per template; company defaults (station style, bypass size limit, block valve body by size, closures) come from the profile's `policy`
  - everything a template adds carries `origin`; `pidgen expand` writes or lists the expansion
- `pidgen elaborate`: fixes findings that have one obvious answer (missing vents and drains, root valves, suction strainers, discharge gauges, CV bleeds, relief CSO marks, eccentric suction reducers, battery-limit isolation) in the model as written, marks each as an assumption in the register, and lists the judgment calls it leaves alone.
- `pidgen check`, `pidgen elaborate` and `pidgen expand` subcommands.
- The TK-101 example is written with templates.
- Multi-sheet sets (`pidgen.sheets`): every equipment item names its sheet; a line whose ends are on two sheets is split at its `sheet_break` (default: after its last item) into two halves with a TO/FROM off-page connector pair; a loop or interlock signal that crosses sheets gets a signal connector pair. The second half is routed by `Line.continued`, signal connectors are placed by `offpage` on the loop or interlock.
- Each connector names the far end (a pump set by its pair, e.g. "P-202A/B reflux pumps"), the partner drawing and the zone the partner landed in, found by a first build pass.
- `pidgen.check_set` (SET-01 to SET-06): connector pairs, partner zones, line numbers on both ends, TO and FROM, each tag on one sheet, every line drawn, and drawing numbers and sheet X of Y in the title blocks. `pidgen build` runs it and lists every pair in `review.md`.
- Legend and drawing index sheet (`pidgen.legend`), drawn first in a set: the drawing index, line types, line number key with the codes used, every symbol used, abbreviations and the instrument letters used.
- `check_layout` catches a process line running through or grazing an instrument balloon.
- The builder puts an eccentric pump-suction reducer on the horizontal run into the pump and reports a run too short for it; a battery-limit marker sits in the gap before the first item; an exchanger's tag moves clear of the nozzles below it; a pinned line number keeps the order of the items around it; a pin just past a corner lands after it.
- Example `examples/c201/`: a depropanizer on three sheets plus the legend, with five line and two signal connector pairs, built with no findings.
- DEXPI 2.0.1 export (`pidgen.dexpi.map_model`): equipment with nozzles; a piping system per line number with segments split at spec breaks, items in flow order joined by pipes, and side items on branch segments off tees; nozzle-mounted items; pipe and signal off-page connector pairs that reference each other, as on the drawing; instrument functions with their sensing locations; loops, cascades, actuating functions with fail action, and interlocks. Written only when it passes the XSD and the metamodel check. What DEXPI 2.0.1 cannot carry here (valve positions, set pressures, insulation codes) is listed in the report.
- Lists (`pidgen.lists`): equipment list, line list, instrument index, valve and specialty item list and off-page connector list, as CSV and one `lists.xlsx`.
- The set as one PDF (`pidgen.pdf`), one page per sheet at sheet size, vector through cairosvg or headless Chrome/Edge, raster only as a last resort.
- `pidgen build` now writes the DEXPI file, the lists and the PDF, and a DEXPI file that does not validate counts as a blocking finding. CI builds both examples as a quality gate.
- `openpyxl` and `pypdf` are now dependencies.
- Starting from a PFD (`pidgen from-pfd`): reads a PFD-generator SVG into a starter model, recovering the equipment, every line's two ends (nozzle, pump suction or discharge, tee, battery limit or utility header), control valves with their fail positions, instruments with where they tap in, and loops including cascades, from the symbols, labels, line colours and signal lines. The rule checks then list what a P&ID needs that the PFD left out.
- Round trip (`pidgen gold`): writes the model as a pid-to-kg gold file. The C-201 set read back with pid-to-kg scores 1.00 on tags and on cross-sheet equipment flow, 12 of 12 on instrument placement and 6 of 6 loops; see `examples/c201/roundtrip/`.
- `pidgen` subcommands `from-pfd`, `gold`, `dexpi` and `lists`.
- 32 more symbols (126 in all): vertical in-line, submersible, diaphragm, gear, screw and metering pumps; liquid-ring vacuum pump; reciprocating and screw compressors; motor and steam-turbine drivers; double-pipe and hairpin exchangers; cooling tower; knock-out drum with boot; dome-roof and floating-roof tanks; sphere; silo, bin, rotary valve, belt conveyor, bag filter, rotary dryer; scrubber; static mixer, desuperheater, silencer; venturi, ultrasonic, turbine and thermal flowmeters. New equipment kinds and in-line item kinds for them, each with a DEXPI class.
- DEXPI: local classes extend PipeFitting, so a tagged item DEXPI has no class for keeps its tag.
- README in house style with a how-it-works diagram (`docs/build_diagram.py`), a plugin manifest, and CI on Ubuntu and Windows. The skill's description now triggers on P&ID requests, and the workflow opens with at most three intake questions.
