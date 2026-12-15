# Review: C-201 Depropanizer

Model: `../../example outputs/c201/model.json`
**Status: checks clean and every close-up signed off.**


## 1. Engineering practices (check_model)

None.

## P&ID-000 (legend)

Sheet: `PID-000.svg`

No findings.

## P&ID-101

Sheet: `PID-101.svg`

### Builder (what it could not place well)

None.

### Drawing against model (check_drawing)

None.

### Layout (check_layout)

None.

### Visual review

Look at `PID-101.png` whole, then at each close-up, against `references/review-checklist.md`:

- `review/PID-101-D8-C6.png` (zones D8 to C6)
- `review/PID-101-D6-C4.png` (zones D6 to C4)
- `review/PID-101-D4-C2.png` (zones D4 to C2)
- `review/PID-101-B8-A6.png` (zones B8 to A6)
- `review/PID-101-B6-A4.png` (zones B6 to A4)
- `review/PID-101-B4-A2.png` (zones B4 to A2)

## P&ID-102

Sheet: `PID-102.svg`

### Builder (what it could not place well)

None.

### Drawing against model (check_drawing)

None.

### Layout (check_layout)

None.

### Visual review

Look at `PID-102.png` whole, then at each close-up, against `references/review-checklist.md`:

- `review/PID-102-D8-C6.png` (zones D8 to C6)
- `review/PID-102-D6-C4.png` (zones D6 to C4)
- `review/PID-102-D4-C2.png` (zones D4 to C2)
- `review/PID-102-B8-A6.png` (zones B8 to A6)
- `review/PID-102-B6-A4.png` (zones B6 to A4)
- `review/PID-102-B4-A2.png` (zones B4 to A2)

## P&ID-103

Sheet: `PID-103.svg`

### Builder (what it could not place well)

None.

### Drawing against model (check_drawing)

None.

### Layout (check_layout)

None.

### Visual review

Look at `PID-103.png` whole, then at each close-up, against `references/review-checklist.md`:

- `review/PID-103-D8-C6.png` (zones D8 to C6)
- `review/PID-103-D6-C4.png` (zones D6 to C4)
- `review/PID-103-D4-C2.png` (zones D4 to C2)
- `review/PID-103-B8-A6.png` (zones B8 to A6)
- `review/PID-103-B6-A4.png` (zones B6 to A4)
- `review/PID-103-B4-A2.png` (zones B4 to A2)

## The set (check_set)

None.

Connector pairs:

- line 2010: TO on P&ID-101 (D2) -> P&ID-102 (D8); FROM on P&ID-102 (D8) -> P&ID-101 (D2)
- line 2030: TO on P&ID-102 (B2) -> P&ID-101 (C8); FROM on P&ID-101 (C8) -> P&ID-102 (B2)
- line 2050: TO on P&ID-101 (A2) -> P&ID-103 (B8); FROM on P&ID-103 (B8) -> P&ID-101 (A2)
- line 2051: TO on P&ID-103 (D8) -> P&ID-101 (B2); FROM on P&ID-101 (B2) -> P&ID-103 (D8)
- line 2095: TO on P&ID-103 (C2) -> P&ID-101 (B2); FROM on P&ID-101 (B2) -> P&ID-103 (C2)
- signal I-203>XV-213: TO on P&ID-101 (C6) -> P&ID-103 (C8); FROM on P&ID-103 (C8) -> P&ID-101 (C6)
- signal PIC-201>PV-201: TO on P&ID-101 (C4) -> P&ID-102 (C5); FROM on P&ID-102 (C5) -> P&ID-101 (C4)
- signal TIC-203>FIC-202: TO on P&ID-101 (B3) -> P&ID-102 (B3); FROM on P&ID-102 (B3) -> P&ID-101 (B3)
- signal TIC-207>FIC-203: TO on P&ID-101 (B3) -> P&ID-103 (C7); FROM on P&ID-103 (C7) -> P&ID-101 (B3)

## Outputs

```
DEXPI 2.0.1 export: 1322 objects, valid (XSD 0 errors, metamodel 0 errors)
Local classes (no DEXPI 2.0.1 class): PipeCap
Not carried by DEXPI here (design_conditions_as_text): 4: C-201, E-201, V-202, E-203
Not carried by DEXPI here (insulation_code): 8: 2010 (IH), 2050 (IH), 2051 (IH), 2012 (IH), 2012B (IH), 5001 (IP), 5002 (IP), 5001B (IP)
Not carried by DEXPI here (interlock_as_function): 3: I-201, I-202, I-203
Not carried by DEXPI here (open_end): 1: 4003 (Safe location)
Not carried by DEXPI here (set_pressure): 2: PSV-201 (20 barg), PSV-202 (10 barg)
Not carried by DEXPI here (sis_as_text): 3: LSLL-209, LSLL-211, PT-214
Not carried by DEXPI here (trip_target_not_represented): 4: I-201: P-202A, I-201: P-202B, I-202: P-203A, I-202: P-203B
Not carried by DEXPI here (valve_position): 9: line 2060 item 0 gate (CSO), line 2060 item 3 gate (CSO), line 2001B item 0 globe (NC), line 4003 item 0 ball (CSO), line 2040B item 0 globe (NC), line 2012B item 0 globe (NC), line 2030B item 0 globe (NC), line 5001B item 0 globe (NC) ...
```

Lists: `lists/equipment-list.csv`, `lists/line-list.csv`, `lists/instrument-index.csv`, `lists/valve-list.csv`, `lists/connector-list.csv`, `lists/lists.xlsx`

PDF: C-201-set.pdf: 4 pages, vector

## Assumptions register

- C-201 (SYS-01): Column sump level floats: liquid overflows by gravity to the E-203 kettle, whose overflow-side level LIC-204 holds the bottoms inventory (HX-02). LT-201 shows the sump level with high and low alarms
- E-201 (REL-01): Shell side has no isolation from C-201, so PSV-201 protects it
- E-203 (TR-07): Tube (steam) side designed for the shell's 20 barg, so a tube rupture cannot overpressure it; the condensate system downstream is a hold
- line 2001 FV-201 (-): Fail closed stops feed to the column on air failure
- line 2040 LV-202 (-): Fail closed holds the reflux drum inventory for the reflux pumps
- line 5001 XV-213 (CV-02): On/off SIS trip valve; tested and maintained at shutdown, so no block valves or bypass
- line 5001 XV-213 (CV-03): Trip valve with no block valves; the steam line is drained at the trap station downstream
- line 2012 PV-201 (-): Fail closed sends all vapour through the condenser, so pressure falls on air failure and the relief valve is not challenged
- line 2030 FV-202 (-): Fail open keeps reflux on the column on air failure, so the column does not lose its overhead control
- line 2090 LV-204 (-): Fail closed holds the kettle inventory; the reboiler bundle stays covered and the bottoms pumps keep suction

## Holds

- PSV-201 set pressure and size pending relief study.
- Reflux pump minimum flow to be confirmed with vendor.
- Hot vapour bypass PV-201 and line 2012 sizing pending column pressure control study.
- E-203 condensate handling (trap station or level-controlled condensate pot, HX-03) to be confirmed with the steam duty turndown.
- V-202 water boot (VSL-04): confirm the LPG feed is dried upstream.
- Non-condensable vent from V-202 to flare (HX-04): confirm need from the feed analysis.
- Safety trips I-201, I-202 and I-203 are proposals for the safety review; SIL by LOPA.
