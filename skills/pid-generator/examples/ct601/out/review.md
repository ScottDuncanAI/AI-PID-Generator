# Review: CT-601 Cooling water system

Model: `../../example outputs/ct601/model.json`
**Status: checks clean and every close-up signed off.**


## 1. Engineering practices (check_model)

None.

## P&ID-000 (legend)

Sheet: `PID-000.svg`

No findings.

## P&ID-601

Sheet: `PID-601.svg`

### Builder (what it could not place well)

None.

### Drawing against model (check_drawing)

None.

### Layout (check_layout)

None.

### Visual review

Look at `PID-601.png` whole, then at each close-up, against `references/review-checklist.md`:

- `review/PID-601-D8-C6.png` (zones D8 to C6)
- `review/PID-601-D6-C4.png` (zones D6 to C4)
- `review/PID-601-D4-C2.png` (zones D4 to C2)
- `review/PID-601-B8-A6.png` (zones B8 to A6)
- `review/PID-601-B6-A4.png` (zones B6 to A4)
- `review/PID-601-B4-A2.png` (zones B4 to A2)

## P&ID-602

Sheet: `PID-602.svg`

### Builder (what it could not place well)

None.

### Drawing against model (check_drawing)

None.

### Layout (check_layout)

None.

### Visual review

Look at `PID-602.png` whole, then at each close-up, against `references/review-checklist.md`:

- `review/PID-602-D8-C6.png` (zones D8 to C6)
- `review/PID-602-D6-C4.png` (zones D6 to C4)
- `review/PID-602-D4-C2.png` (zones D4 to C2)
- `review/PID-602-B8-A6.png` (zones B8 to A6)
- `review/PID-602-B6-A4.png` (zones B6 to A4)
- `review/PID-602-B4-A2.png` (zones B4 to A2)

## P&ID-603

Sheet: `PID-603.svg`

### Builder (what it could not place well)

None.

### Drawing against model (check_drawing)

None.

### Layout (check_layout)

None.

### Visual review

Look at `PID-603.png` whole, then at each close-up, against `references/review-checklist.md`:

- `review/PID-603-D8-C6.png` (zones D8 to C6)
- `review/PID-603-D6-C4.png` (zones D6 to C4)
- `review/PID-603-D4-C2.png` (zones D4 to C2)
- `review/PID-603-B8-A6.png` (zones B8 to A6)
- `review/PID-603-B6-A4.png` (zones B6 to A4)
- `review/PID-603-B4-A2.png` (zones B4 to A2)

## The set (check_set)

None.

Connector pairs:

- line 6111: TO on P&ID-601 (C2) -> P&ID-603 (A8); FROM on P&ID-603 (A8) -> P&ID-601 (C2)
- line 6201: TO on P&ID-602 (C8) -> P&ID-601 (A8); FROM on P&ID-601 (A8) -> P&ID-602 (C8)
- line 6202: TO on P&ID-602 (C8) -> P&ID-601 (A8); FROM on P&ID-601 (A8) -> P&ID-602 (C8)
- line 6203: TO on P&ID-602 (D8) -> P&ID-601 (A8); FROM on P&ID-601 (A8) -> P&ID-602 (D8)
- line 6230: TO on P&ID-603 (A8) -> P&ID-602 (D2); FROM on P&ID-602 (D2) -> P&ID-603 (A8)
- line 6232: TO on P&ID-602 (A2) -> P&ID-601 (A8); FROM on P&ID-601 (A8) -> P&ID-602 (A2)
- line 6302: TO on P&ID-603 (A8) -> P&ID-601 (D2); FROM on P&ID-601 (D2) -> P&ID-603 (A8)
- signal AIC-641>XV-617: TO on P&ID-602 (B4) -> P&ID-601 (B3); FROM on P&ID-601 (B3) -> P&ID-602 (B4)

## Outputs

```
DEXPI 2.0.1 export: 988 objects, valid (XSD 0 errors, metamodel 0 errors)
Local classes (no DEXPI 2.0.1 class): PipeCap, SpecBreak, UnclassifiedEquipment
Not carried by DEXPI here (design_conditions_as_text): 10: CT-601, F-601, TK-621, TK-622, TK-623, CR-641, PK-640, E-631 ...
Not carried by DEXPI here (final_element_not_represented): 3: T-613: CT-601, A-643: P-622, A-644: P-623
Not carried by DEXPI here (interlock_as_function): 2: I-601, I-602
Not carried by DEXPI here (loop_kind_as_text): 1: A-641 (on-off)
Not carried by DEXPI here (open_end): 9: 6102 (Drain hub), 6104 (Sewer), 6114 (Sewer), 6211 (Atmosphere), 6212 (Atmosphere), 6213 (Atmosphere), 6303 (Drain hub), 6313 (Drain hub) ...
Not carried by DEXPI here (set_pressure): 6: PSV-621 (10 barg), PSV-622 (10 barg), PSV-623 (10 barg), PSV-635 (10 barg), PSV-636 (10 barg), PSV-637 (10 barg)
Not carried by DEXPI here (trip_target_not_represented): 3: I-601: P-601A, I-601: P-601B, I-602: CT-601
Not carried by DEXPI here (valve_position): 2: line 6104 item 0 gate (NC), line 6103B item 0 globe (NC)
```

Lists: `lists/equipment-list.csv`, `lists/line-list.csv`, `lists/instrument-index.csv`, `lists/valve-list.csv`, `lists/connector-list.csv`, `lists/lists.xlsx`

PDF: CT-601-set.pdf: 4 pages, vector

## Assumptions register

- CT-601 (VD-01): Open to atmosphere through the fan stack; no relief device
- CT-601 (TR-01): Basin level controlled by makeup, LIC-610 on LV-610
- F-601 (TR-01): A pressure filter holds no controlled inventory
- TK-621 (VD-01): Tote vented to atmosphere through its cap; no valve may block it
- TK-621 (SYS-01): Supplier-filled returnable tote, swapped when empty; level is watched, not controlled
- TK-621 (TR-02): Diaphragm metering pump runs dry without damage; the low level alarm calls for a tote change
- TK-621 (TR-01): Supplier fills the tote off site and it is never filled in place, so it has no high level; the translucent tote's moulded graduations are the local gauge
- TK-621 (VD-02): Tote is drained through its own bottom valve when it is returned
- TK-622 (VD-01): Tote vented to atmosphere through its cap; no valve may block it
- TK-622 (SYS-01): Supplier-filled returnable tote, swapped when empty; level is watched, not controlled
- TK-622 (TR-02): Diaphragm metering pump runs dry without damage; the low level alarm calls for a tote change
- TK-622 (TR-01): Supplier fills the tote off site and it is never filled in place, so it has no high level; the translucent tote's moulded graduations are the local gauge
- TK-622 (VD-02): Tote is drained through its own bottom valve when it is returned
- TK-623 (VD-01): Tote vented to atmosphere through its cap; no valve may block it
- TK-623 (SYS-01): Supplier-filled returnable tote, swapped when empty; level is watched, not controlled
- TK-623 (TR-02): Diaphragm metering pump runs dry without damage; the low level alarm calls for a tote change
- TK-623 (TR-01): Supplier fills the tote off site and it is never filled in place, so it has no high level; the translucent tote's moulded graduations are the local gauge
- TK-623 (VD-02): Tote is drained through its own bottom valve when it is returned
- CR-641 (TR-01): A flow-through rack holds no inventory
- PK-640 (TR-01): A flow cell holds no inventory
- E-631 (VD-01): High-point vents and low-point drains on both sides per the piping specification (HPV/LPD)
- E-632 (VD-01): High-point vents and low-point drains on both sides per the piping specification (HPV/LPD)
- E-633 (VD-01): High-point vents and low-point drains on both sides per the piping specification (HPV/LPD)
- line 6103 LV-610 (-): Fail open: on air failure the basin keeps its water; the overflow takes any excess
- line 6115 XV-617 (CV-02): On/off blowdown valve opened by the 3D TRASAR on conductivity
- line 6115 XV-617 (-): Fail closed: on air failure water is kept; cycles rise slowly and are alarmed
- line 6302 TV-631 (-): Fail open: full cooling water on air failure keeps the product cool
- line 6302 TV-631 (CV-02): Station style 'none' chosen in the cv_station call
- line 6305 (SYS-06): Not a product of this unit: the stream returns to the unit it came from, which samples it
- line 6315 (SYS-06): Not a product of this unit: the stream returns to the unit it came from, which samples it
- line 6325 (SYS-06): Not a product of this unit: the stream returns to the unit it came from, which samples it

## Holds

- Cycles of concentration, inhibitor dose and biocide program to be set by the water treatment supplier from the makeup water analysis.
- Freeze protection (basin heater, tower bypass to the basin) if the site sees freezing; not shown.
- Exchanger cooling water flows and balancing valve settings from the hydraulic balance.
