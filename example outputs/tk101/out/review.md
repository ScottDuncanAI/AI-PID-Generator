# Review: TK-101 Hydrolysate hold tank and transfer pumps

Model: `../../example outputs/tk101/model.json`
**Status: checks clean and every close-up signed off.**


## 1. Engineering practices (check_model)

None.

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

## The set (check_set)

None.

## Outputs

```
DEXPI 2.0.1 export: 525 objects, valid (XSD 0 errors, metamodel 0 errors)
Local classes (no DEXPI 2.0.1 class): PipeCap
Not carried by DEXPI here (design_conditions_as_text): 1: TK-101
Not carried by DEXPI here (insulation_code): 10: 1001 (IH), 2001 (IP), 2003 (IP), 1002 (IH), 1003 (IH), 1005 (IH), 1004 (IH), 1008 (IH) ...
Not carried by DEXPI here (interlock_as_function): 2: I-101, I-102
Not carried by DEXPI here (set_pressure): 1: PSV-101 (3.5 barg)
Not carried by DEXPI here (sis_as_text): 2: LSHH-103, LSLL-104
Not carried by DEXPI here (trip_target_not_represented): 2: I-102: P-101A, I-102: P-101B
Not carried by DEXPI here (valve_position): 4: line 1009 item 0 gate (CSO), line 1009 item 3 gate (CSO), line 2002 item 0 globe (NC), line 1007 item 0 globe (NC)
```

Lists: `lists/equipment-list.csv`, `lists/line-list.csv`, `lists/instrument-index.csv`, `lists/valve-list.csv`, `lists/connector-list.csv`, `lists/lists.xlsx`

PDF: TK-101-set.pdf: 1 pages, vector

## Assumptions register

- TK-101 (SYS-01): The vapour space floats on the nitrogen blanket: blanket pressure is set by the regulator at the nitrogen header, PT-102 alarms high, and PSV-101 relieves
- TK-101 (TR-05): Coil steam is 3.5 barg saturated (about 148 °C), below the 150 °C design temperature, so the coil cannot overheat the tank; TIC-101 alarms high and PSV-101 covers overpressure
- line 1001 XV-103 (CV-02): On/off SIS trip valve; tested and maintained at shutdown, so no block valves or bypass
- line 1005 LV-101 (-): Fail closed holds inventory; on air failure the tank cannot drain the pumps dry, and LSHH-103 trips the feed on high level

## Holds

- PSV-101 set pressure and size pending relief study.
