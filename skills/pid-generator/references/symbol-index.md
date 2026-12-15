# Symbol index

Selection guide only. Coordinates and anchor names live in
`assets/symbols/manifest.json`; do not duplicate them here. Ids are paths under
`assets/symbols/`, without the extension.

Load with `scripts/symbols.py`. Never hand-draw a symbol in the build script.
`python symbols.py` prints every id with its anchors and frame size.

Connect symbols with `d.route(a, b)` and `d.loop(a, b)`, never by writing a path.
Each port knows the direction it faces, so the router leaves and arrives on the
correct side of the equipment.

```python
d.cvalve(500, 400, "TV-101", fail="FC")                     # the common ones
d.symbol("equipment/reboiler-kettle", box=(600, 500, 850, 690))
d.symbol("valves/relief-psv", anchor="inlet", anchor_at=(720, 260))
d.inline("fittings/strainer", 430, 700)
```

Symbols are fixed aspect ratio: `box=` fits and centres, it does not stretch.
`anchor=` is the one to use when a symbol hangs off something else, because it
lands the named connection exactly on the point you give it.

## Instruments (`instruments/`)

Balloons carry no text — the tag is drawn on the sheet so it stays editable.
Reach them through `d.bubble(...)` rather than by id.

| id | reach for it when |
|---|---|
| `bubble-field` | field mounted, not normally accessible to the operator |
| `bubble-panel` | primary location, operator accessible at a panel |
| `bubble-dcs` | shared display and control — the ordinary DCS point |
| `bubble-plc` | logic solver: interlocks, permissives, trips |
| `thermowell` | any temperature element in pressurised or corrosive service, so it can be pulled without breaking containment |
| `rotameter` | local variable-area flow indication; vertical, upward flow only |
| `pressure-gauge` | local dial with no signal leaving it — otherwise use a field balloon tagged PI |
| `bubble-aux-panel` | auxiliary or local panel: analyzer house, package skid |
| `bubble-sis` | a safety instrumented function. Kept distinct from the PLC diamond so layer independence shows |
| `interlock` | a numbered interlock or trip (I-101 written inside), with signal lines in from causes and out to effects |
| `orifice-plate` | DP flow element; taps rise to the transmitter, each with a root valve |
| `flowmeter-magnetic` | conductive (water-based) liquids; must run full |
| `flowmeter-coriolis` | mass flow and density; custody transfer and dosing |
| `flowmeter-vortex` | steam, gas and clean liquids; check low-flow cut-off |
| `level-gauge-glass` | local level reading bridled to the vessel, with root valves and a drain |
| `level-displacer` | level or interface in an external cage |
| `level-radar` | non-contacting level on a top nozzle |
| `diaphragm-seal` | keeps corrosive, plugging or sanitary fluid out of a transmitter |
| `flowmeter-venturi` | DP flow with low permanent loss; large lines, dirty water; straight run upstream |
| `flowmeter-ultrasonic` | no pressure drop; clamp-on needs no process connection. Bubbles and solids upset it |
| `flowmeter-turbine` | clean, low-viscosity liquids, custody transfer; strainer upstream |
| `flowmeter-thermal` | mass flow of a clean gas of known composition |

## Valve bodies (`valves/bodies/`)

A body has no stem. A **manual valve is drawn as the body alone**, with no handwheel or
lever: that is how P&IDs show a hand-operated valve, and an operator symbol on every block
valve only clutters the sheet. An actuated valve is a body plus an actuator, stacked with
`compose(body, actuator, ...)`, which draws the stem from the body centre up to the actuator.
`cvalve()` does this for you. Bodies are told apart by their centre mark: a **solid dot** for
globe, a **hollow circle** for ball.

| id | reach for it when |
|---|---|
| `gate` | on/off isolation, the default block valve |
| `globe` | throttling, and the default body under a control valve. Bowtie with a solid dot |
| `ball` | quarter turn, full bore, tight shutoff, low pressure drop. Bowtie with a hollow circle |
| `butterfly` | large line, low pressure drop, cooling water and vapour |
| `plug` | slurry or fouling service where a ball would seize |
| `diaphragm` | clean, corrosive, or sterile; no packing to leak |
| `three-way` | diverting or mixing; label the common port. Ports A and B sit on the line; give the valve an `id` and start or end the mixing or diverting line at `tee:<id>`, which lands on port C |
| `needle` | instrument roots and fine throttling, 1 in. and smaller |
| `angle` | globe turned 90°: replaces an elbow; letdown and severe service. Inlet from below |
| `knife-gate` | isolation in slurry, pulp and solids service |
| `pinch` | abrasive slurry and corrosive fluids; sleeve limits P and T |

## Actuators (`valves/actuators/`)

| id | reach for it when | fail position |
|---|---|---|
| `handwheel` | only where the operator matters: a gear operator, chain wheel or locked valve. Not on ordinary manual valves | not applicable |
| `lever` | as for `handwheel`: only where the operator is worth showing | not applicable |
| `diaphragm` | the default control valve actuator | FC / FO |
| `piston` | high thrust, high dP, or fast stroke | FC / FO |
| `motor` | MOV; slow, holds position on power loss | FL |
| `solenoid` | two position trip or vent, or the trip element on an air line | FC typically |

Common pairings: `globe + diaphragm` is the ordinary control valve. A bare `gate` is the
ordinary block valve and a bare `ball` the ordinary manual quarter turn. `butterfly + motor`
is a large MOV. Anything else is legal but worth a note saying why.

## Valves that take no actuator (`valves/`)

| id | notes |
|---|---|
| `check` | self acting; flow left to right, mirror about the body centre to reverse |
| `relief-psv` | bottom inlet, side outlet. Vertical — place with `anchor="inlet"`, not `inline()` |
| `rupture-disc` | non-reclosing; the bowed disc faces the process side, so orientation carries meaning |
| `check-lift` | lift or piston check for small lines and frequent reversal; never vertical downflow |
| `stop-check` | check that can be screwed shut: boiler feed and steam headers. Solid dot like a globe |
| `dbb-integral` | two seats and a bleed in one body (chain-line outline); only where the owner accepts integral DBB |
| `pvrv` | pressure-vacuum breather on a tank nozzle; pair with a flame arrester on flammable service |
| `vacuum-breaker` | admits air when pressure falls: stops exchanger stall and vessel collapse |
| `accessories/positioner` | on the side of every throttling control valve's actuator; not on on/off valves |
| `regulator-self-contained` | senses the process directly. No balloon, no signal, no fail position. Use a control valve and a controller instead whenever the setpoint must be operable |

## Rotating equipment (`equipment/`)

| id | notes |
|---|---|
| `pump-centrifugal` | suction on the centreline, discharge from the top |
| `pump-positive-displacement` | fixed volume per revolution, so it needs a relief path back to suction. Never draw a throttling valve on its discharge — control on speed or recycle |
| `compressor-centrifugal` | tapered casing with the driver on the wide end; suction top near the wide end, discharge bottom near the narrow one. Needs an anti-surge recycle through a cooler and a suction knockout drum, or the scheme is incomplete |
| `blower-fan` | low pressure rise, high volume: combustion air, ventilation, conveying |
| `pump-vertical-inline` | centrifugal, motor on top, suction and discharge on one axis. Kind `pump-centrifugal` with `symbol` set |
| `pump-submersible` | runs under the liquid in a sump or tank: no suction line, discharge riser with check and block |
| `pump-diaphragm` | air-operated double diaphragm; dead-heads at the air pressure. Kind `pump-pd` |
| `pump-gear` | rotary PD, viscous clean liquids; relief path required. Kind `pump-pd` |
| `pump-screw` | progressing cavity, slurries and viscous liquids; dry-run protection. Kind `pump-pd` |
| `pump-metering` | dosing; relief valve, calibration column and back-pressure valve. Kind `pump-pd` |
| `vacuum-pump` | liquid ring; seal liquid supply, discharge separator, knock-out on the suction |
| `compressor-reciprocating` | relief on every stage, suction knock-out, pulsation bottles. Kind `compressor` |
| `compressor-screw` | relief and a discharge check against reverse rotation. Kind `compressor` |
| `driver-motor` | only when the motor needs its own tag or controls (VFD, heater); otherwise part of the machine |
| `driver-steam-turbine` | trip-and-throttle valve, governor, sentinel relief and casing drains |

## Heat transfer (`equipment/`)

| id | notes |
|---|---|
| `exchanger-shell-tube` | U-tube bundle, drawn countercurrent. **This is also your condenser** — a condenser is a service, not an equipment type, so it is a shell-and-tube, a plate, or an air cooler, and the tag says which service it is doing |
| `exchanger-plate` | close temperature approach in a small footprint. Not for fouling or solids service |
| `air-cooler` | no cooling water; duty falls away on a hot day, so state the design ambient |
| `reboiler-kettle` | weir keeps the bundle submerged. An inlet or level below the top of the tubes is a dry bundle |
| `fired-heater` | process coil in an open flame. Low flow is the hazard — it needs a trip per pass, not just an alarm |
| `exchanger-double-pipe` | small duties, high pressure; true counter-current |
| `exchanger-hairpin` | double-pipe bent into a U, both ends of each fluid at one end |
| `cooling-tower` | basin needs makeup on level, blowdown and treatment; fan vibration trip |

## Vessels, tanks and columns (`equipment/`)

| id | notes |
|---|---|
| `vessel-vertical` | 2:1 elliptical heads; nozzles land on straight shell only |
| `vessel-horizontal` | separator, reflux drum, knockout pot. Level connections on a head or a bridle |
| `tank-agitated` | carries a liquid level anchor; respect it when placing inlets |
| `tank-atmospheric` | cone roof, vented. Holds almost no pressure or vacuum — the vent is a safety device, not a detail |
| `column-trayed` | tray count is symbolic; state the real count in a note |
| `column-packed` | lower pressure drop, the vacuum column choice. A bed drawn without a distributor is the commonest error on it |
| `reactor-jacketed` | the jacket is a second pressure envelope with its own relief requirement |
| `drum-knockout-boot` | gas knock-out with a boot for water; interface level and drain on the boot. Kind `drum` with `symbol` set |
| `tank-dome-roof` | low-pressure storage; breather, emergency vent, flame arrester where flammable |
| `tank-floating-roof` | volatile liquids; roof drain and roof-landing low level alarm |
| `sphere` | liquefied gas under pressure; fire-case relief, fire-safe ESD valve on the outlet, deluge |
| `scrubber` | gas washing; low circulation flow is the usual trip |

## Separation, solids and disposal (`equipment/`)

| id | notes |
|---|---|
| `filter` | a planned blockage: needs differential pressure indication and a way to change over or clean |
| `centrifuge` | three streams, not two — feed, centrate, and cake |
| `cyclone` | tangential inlet is what makes it work. The solids leg must be sealed against gas short-circuiting up it |
| `clarifier` | gravity settling with a rake. Three streams — feed, clarified overflow, sludge underflow. Show where the sludge goes |
| `ejector` | steam jet vacuum. Motive, suction and a combined discharge; label the motive pressure, since the ejector is sized on it. Draw each stage of a multi-stage set |
| `flare-elevated` | elevated flare stack with smokeless steam and a pilot. All three connections are load-bearing: no pilot and it goes out, no steam and it smokes. The flare header must never be blocked in — no isolation valve on it, ever. Knockout drum and liquid seal are separate items upstream |
| `silo` | solids storage; vent filter, relief for pneumatic filling, explosion venting for combustible dust |
| `bin` | short hold-up above a feeder; high and low level switches |
| `conveyor-belt` | zero-speed switch, pull-cord stop, belt scale where flow is measured |
| `bag-filter` | DP across the bags, rotary valve under the hopper, explosion venting |
| `dryer-rotary` | gas temperatures in and out, exhaust cyclone or filter, oxygen or inerting when flammable |

## Fittings (`fittings/`)

All sit on the process line at y=32 in their own frame, so `d.inline(id, cx, cy)`
centres them correctly.

| id | notes |
|---|---|
| `reducer-concentric` | centrelines coincide; the default for vertical runs and gas |
| `reducer-eccentric` | flat on top (FOT), with both ends level on the line so it never tilts the run. Use it on a pump suction, flat side up, so vapour cannot collect; the builder labels it FOT |
| `reducer-eccentric-fob` | flat on bottom (FOB): where liquid must drain through, such as a pipe rack run that must not hold a pocket |
| `strainer` | upstream of every pump, control valve and flowmeter that weld slag would ruin |
| `steam-trap` | on the condensate side of every steam-heated exchanger, jacket and tracer. Steam into equipment with no trap is an open loop |
| `spectacle-blind` | positive isolation for a permit. A closed valve is not the same thing |
| `restriction-orifice` | drops pressure or limits flow, and is a real fitting on the line. Not a measuring element: on a P&ID a flow measurement is drawn with its primary element (`instruments/orifice-plate`, a flowmeter) |
| `spec-break` | where the piping class changes; both class names on the sheet |
| `strainer-basket` | permanent protection for PD pumps, meters and burners |
| `strainer-temporary` | cone strainer at every centrifugal pump suction for commissioning; note TEMPORARY |
| `blind-flange` / `cap` / `plug` | close the end of a line, nozzle, vent or drain: the second barrier in hazardous service. The cap is a small closed half-round on the pipe end |
| `flange-pair` | a joint that matters: removable spool, break-out point |
| `union` | small-bore break-out point |
| `hose-connection` | intermittent utility or utility station; capped |
| `sight-glass` | in-line flow or clarity check; avoid on hazardous high-pressure service |
| `drain-funnel` | open drain hub with an air gap; non-hazardous liquids only |
| `vent-gooseneck` | atmospheric vent of a non-hazardous fluid |
| `flame-arrester` | tank vents and vapour lines that can carry a flammable mixture |
| `expansion-joint` | bellows for thermal growth or vibration |
| `flexible-hose` | permanent flexible connection |
| `sample-point` | sampling nozzle; valving drawn on the stub |
| `static-mixer` | blends two streams with no moving parts; item kind `static_mixer` |
| `desuperheater` | water spray into steam; straight run before the TE and a drain pot; item kind `desuperheater` |
| `silencer` | open end of a vent or relief to atmosphere; item kind `silencer` |
| `rotary-valve` | airlock feeder under bins, silos and filters; zero-speed switch; item kind `rotary_valve` |

## Sheet (`sheet/`)

Generated by the sheet builder, not placed by hand.

| id | notes |
|---|---|
| `offpage` | process off-page connector, pointing in flow direction; drawn in mated pairs |
| `offpage-utility` | utility header continuing on a utility distribution drawing |
| `offpage-signal` | instrument signal continuing on another sheet |
| `tie-in` | where new piping joins existing; number inside |
| `battery-limit` | chain line across a pipe at the unit limit |

## Choosing between an equipment type and a service

The library gives a symbol its own entry when the **geometry** differs, not when
only the service does. A kettle reboiler is a separate symbol because the shell
really is a different shape — enlarged vapour space, weir, submerged bundle. A
condenser is not, because a condenser is a shell-and-tube, a plate exchanger or
an air cooler doing a condensing duty; the tag and the stream labels carry that.

Same test for anything you are tempted to add: if you would draw it the same way,
it is a service and belongs in the tag.

## Not yet drawn

Everything in the plan's Tier 1 and Tier 2 is drawn (127 symbols). Add a symbol only when its geometry differs from one here (see above).
