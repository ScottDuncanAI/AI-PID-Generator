# Drawing review checklist

Every `pidgen build` is one round of review. Read `out/review.md`, fix what it
reports, then look at the rendered sheet and its close-ups against the visual
checklist below. Fix everything in the model or its layout hints, never in the
SVG, and build again.

**Nothing may overlap. This is the one finding that never becomes a hold.**
Before any set is delivered, every sheet must have zero `check_layout`
findings and must pass the overlap sweep in section 2, close-up by close-up.
Nothing touches or sits on anything it is not part of: no valve, cap, branch,
balloon, label or connector on another line or symbol. If four rounds have not
cleared an overlap, keep going: move equipment apart, reroute a line, or split
the sheet. If it still cannot be cleared, do not present the set as finished;
tell the user what is overlapping and where.

For any other problem, stop after four rounds. Anything still open becomes a
numbered HOLD in the model's `holds`, so it is printed on the sheet and listed
in the delivery. A problem left in the drawing must never be dropped silently.

## 1. What code checks

`review.md` has one section per check. Each finding names the zone it is in.

| Check | What it catches | Fix it in |
|---|---|---|
| `check_model` | Engineering practice rules (`references/practices/`): piping and instrumentation practice, and process design (inventory control, trips, tube rupture, sampling, column detail) | the model: equipment, lines, items, loops, interlocks, or a `basis` |
| Builder | Things the sheet builder could not place well: a line too short for its items, a missing layout hint, a signal that cannot avoid a balloon | layout hints |
| `check_drawing` | The drawing does not say what the model says (codes below) | usually a layout hint; a model error if the model is wrong |
| `check_layout` | Overlaps: a symbol on a symbol; a line through a valve, cap or branch of another line; a branch stub across another line; a line or stub through the wall of equipment, or a nozzle flange inside it; a balloon on a line; a function block on a balloon; text within 3 units of a line. Also dangling ends and overshooting signals | layout hints |
| `check_set` | Across sheets: connector pairs, partner zones, line numbers, tags on one sheet each, sheet X of Y (codes below) | usually the model's `sheet` fields or a line's `sheet_break`; never the SVG |

### check_drawing codes

| Code | The drawing... |
|---|---|
| DRW-01 | lacks an equipment item, its tag, or its entry in the description strip |
| DRW-02 | lacks a line, or the line does not start and end on the nozzle, tee or connector the model names |
| DRW-03 | lacks an item on a line, or draws it as a different kind or with a different tag |
| DRW-04 | puts an item off its own line, or out of the model's order along it |
| DRW-05 | has no line number on a line, or the wrong one |
| DRW-06 | lacks an instrument balloon |
| DRW-07 | lacks a signal in a control loop |
| DRW-08 | lacks an interlock or one of its cause or effect signals |
| DRW-09 | lacks an item mounted on a nozzle (vent, drain, instrument tap) |
| DRW-10 | has the wrong drawing number in the title block |

### check_set codes

| Code | The set... |
|---|---|
| SET-01 | has a connector with no partner, more than one, or a partner on another sheet than the one it names |
| SET-02 | has a connector that gives the wrong zone for its partner |
| SET-03 | has a line connector pair whose ends carry different line numbers |
| SET-04 | has a pair that is not one TO and one FROM, or both ends on one sheet |
| SET-05 | draws an equipment item or instrument on no sheet, or on more than one |
| SET-06 | leaves a line undrawn, repeats a drawing number, or has a title block with the wrong number or sheet X of Y |

## 2. What only eyes check

Look at the whole sheet first, then each close-up in `out/review/`, at full size, one at a time.
Record a verdict for each in `out/visual-review.md`; `python -m pidgen signoff out/` will not pass
until every close-up is `clean` and unchanged since you marked it.

**Defects a reader sees at once (every close-up)**
- [ ] A signal line running along or through a process line, or disappearing into one.
- [ ] A valve stem drawn as an arrow, broken, short of the actuator, or missing.
- [ ] A line, signal or arrow that ends in empty space: every open end carries an arrowhead and
      says where it goes or comes from; every signal ends on an instrument, actuator or connector.
- [ ] A fitting (reducer, strainer, check valve) inside an equipment symbol or a pump.
- [ ] A Y-strainer leg or an eccentric reducer's flat side on the wrong side of the pipe.
- [ ] Two signals crossing or doubling back near their instrument when moving it would untangle them.
- [ ] A line drawn unrealistically close to equipment it does not connect to.
- [ ] Off-page connectors that say "FROM" or "TO": the arrow already says it.

**Overlap sweep (every close-up, every round, before anything else)**
- [ ] Go across each close-up item by item. Does any valve, cap, plug, blind,
      vent or drain branch, instrument lead, balloon, label, arrowhead or
      connector touch or sit on a line or symbol that it is not part of?
      Branches drawn near a parallel line are the usual culprit: a vent stub
      pointing up into the line above, a drain pointing down into the line
      below.
- [ ] Is there clear white space between every pair of neighbouring things,
      so that at half size they still read as separate?

The code check catches geometric overlaps. This sweep catches near misses
that read as connected, and anything the code cannot see. One overlap fails
the sheet.

**Reading the process**
- [ ] Can the main flow be followed left to right, or top to bottom, without
      backtracking?
- [ ] Does each line visibly leave and enter the right nozzle, with its arrow
      in the flow direction?
- [ ] Is every crossing a hop, and is no line hidden behind a symbol or a label?
- [ ] Is every off-page connector labelled with where the line comes from or
      goes to, and the drawing and zone of its partner? Open the partner sheet:
      is the partner there, with the same line number, pointing the other way?
- [ ] Does each sheet read on its own: does the line leave the sheet at a
      sensible edge, with its connector clear of the title block and notes?

**Reading the details**
- [ ] Is each tag, line number and note next to the thing it names and nowhere
      else, so that it cannot be read as naming a neighbour?
- [ ] Are a valve's operator, tag and position (NC, CSO) all on the same side
      and clear of other text?
- [ ] Do control-valve stations, bypasses, bleeds and drains read as one
      assembly, with nothing else drawn inside them?
- [ ] Is every reducer next to its size change, labelled with both sizes?

**Reading the engineering**
- [ ] Does what is drawn look physically right as well as being topologically
      right? For example: an eccentric reducer drawn flat side up on a horizontal
      pump suction, a relief discharge that does not pocket, a steam trap below
      the equipment it drains.
- [ ] Do signals run from the measurement to the controller to the final
      element, with arrowheads on the device that receives them?
- [ ] Do the symbols read as a process engineer expects? Manual valves are the
      body alone, with no handwheel; a globe has a solid dot and a ball a hollow
      circle; a stem appears only under an actuator; caps are small; reducers sit
      level on their line and pump suction reducers read FOT.

**Reading the process design** (the `review` rules in `process-system.md`,
`traits.md` and the family files; code cannot check these)
- [ ] For each pressure system, which relief case governs, and is every other
      overpressure cause covered or ruled out (SYS-02)? Unconfirmed cases are holds.
- [ ] On loss of instrument air, do the fail positions together take the unit to
      a safe state: heat off, cooling and reflux on, nothing blocked in (SYS-03)?
- [ ] Is the column's pressure control scheme named and sound for its condenser
      (COL-01)? Is there one relief path for the column and its overhead (COL-05)?
- [ ] Can each system be purged, drained and depressured for maintenance (SYS-04)?
- [ ] Is every proposed trip listed as a hold for the safety review, with no SIL
      assigned?

**The sheet**
- [ ] Do the title block, revision table, notes and holds match the model?
- [ ] Is anything outside the frame, or in the notes or title-block column?
- [ ] Would the drawing still read at half size? If text is lost at half
      size, there is too much on the sheet: move equipment apart or split the
      sheet.

## 3. Fixing

| You see | Change |
|---|---|
| Items crammed on a line, or a line too short | move the equipment apart (`at`), or add `layout.via` to lengthen the run |
| An item on the wrong run, or a station split by a corner | `layout.pin` the item, or a tee, at a distance along the line |
| Actuators or side items on the crowded side | `layout.flip` (`true`, `"vertical"` or `"horizontal"`) |
| A vent, drain, bleed or instrument branch on or against another line | The builder already turns a branch away from another line when the other side is clear. It never turns a drain upward. If it reports that a branch has no clear side: `layout.pin` the item to a clear stretch, `layout.branch` (item id or tag to `up`, `down`, `left` or `right`), or reroute the other line with `layout.via` |
| A line number in a bad spot | `layout.pin.label` |
| Two lines parallel and too close | `layout.via` to move one onto its own corridor or band |
| A nozzle on the wrong face, or nozzles too close together | `Nozzle.side` and `Nozzle.pos`, or a larger `Equipment.box` |
| A signal crossing balloons | move the controller (`Instrument.at`) or the interlock (`Interlock.at`) |
| A balloon on a line | `layout.pin` the tap elsewhere, or give the run more room so it lands on a clear stretch |
| An eccentric suction reducer on a vertical run | lengthen the horizontal run into the pump: move the pump, or `layout.pin` the tee that feeds it |
| A connector in a bad spot, or crowding another | the line's `layout.end` (first half) or `continued.start` (second half); for a signal, the loop's `offpage` |
| A line split in the wrong place between sheets | the line's `sheet_break` |
| Anything the drawing gets right but the engineering gets wrong | the model, then `check_model` again |
