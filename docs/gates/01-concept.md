# Gate 01 · Concept

Status: **in progress**. Process: [Karti Labs lifecycle](https://github.com/KartiLabs/karti.co/blob/main/docs/LIFECYCLE.md)

## Exit criteria

- [x] Requirements written (`docs/requirements/PRD.md`), with EVT exit criteria
- [x] Operating environment (`docs/requirements/environment.md`)
- [x] Architecture / block diagram and first power budget (`docs/architecture/`). Power budget to be confirmed by EVT measurements
- [x] Key parts selected (`docs/architecture/parts.md`). Alternates and stock check still open
- [x] Schematic captured. Imported from Altium, then **redrawn natively** from a reviewable source (`hardware/design/sheet0*.py` rendered by `tools/gen_schematic.py`)
- [x] Schematic ERC clean — **0 items, 0 errors** (see the 2026-12-01 baseline below). Nothing is suppressed and nothing is left explained-away
- [ ] First-pass COGS estimate under the ceiling (**margin decision needed**)
- [ ] Enclosure concept: frame + magnetic foot, drop strategy (Fusion)
- [x] Add serial NAND storage to the schematic — U3, W25N01GV, 1 Gbit, on sheet `02-mcu`, with its bus verified pin-for-pin against the design table
- [x] Panel part number: ET047TC1
- [ ] Confirm panel temperature range and supply
- [x] Sales channel: direct-to-consumer only at launch

## Baseline: 2026-12-01 (schematic redrawn)

Measured with `kicad-cli` 10.0.8 at the head of `erc/cleanup`. CI re-measures on every push and
`tools/check_gates.py` **fails the build** on any of it.

### Schematic

| | Import (2026-11-30) | Now |
|---|---|---|
| ERC items | 1078 | **0** |
| ERC errors | 37 | **0** |
| Netlist vs the import | — | **0 unexplained differences** |
| Netlist vs the design tables | not checkable | **237/237 connections pin-for-pin** |
| Test points on their declared net | — | **45/45** |
| Rail jumpers genuinely in series | — | **16/16** |
| Sheets | 1 flat sheet, 60,151 lines | root + 3 sheets, 40,601 lines |

The reviewable source is 854 lines of design table (`hardware/design/sheet0*.py`); the KiCad files
are generated from it and are byte-reproducible, so a regeneration with no source change is a no-op.

### Drawing quality

These are the numbers that decide whether someone can work from the sheets, and none of them is
visible to ERC.

| | Start of the redraw | Now |
|---|---|---|
| Overlapping symbol pairs | 105 | **2** |
| Block boxes overlapping another box | — | **0** |
| Sheets whose content runs off the paper | 3 | **0** |
| Longest wire from a part to the pin it serves | 114 mm | **20 mm** |

Every block is titled and bordered; bulk decoupling draws as a comb; each sheet carries a
`SHEET CONNECTIONS` cross-reference and its design notes.

### What ERC did not catch

Five shorts were produced during this work and **not one was an ERC error** — a 0R jumper across
itself, a collapsed thermistor divider, `n_TS` into `n_TS_PANEL`, `n_BOOT` into `GND`, and `GND`
into `ADC_BATT`. Each was invisible to ERC or graded a *warning* under a summary line reading zero
errors. They were found by `tools/verify_netlist.py`, which reads the design tables as truth and the
exported netlist as the thing under test. That check now blocks CI.

### Board — placed, partly routed, DRC down to the connector's own land pattern

Updated 2026-12-02.

| | At the rebuild | Now |
|---|---|---|
| DRC errors | 52 | **4** |
| Schematic parity | 154 | **0** |
| Silkscreen warnings | 211 | **2** |
| Unconnected | 401 | 396 |
| Enclosure fit check | — | **passes** (`tools/check_fit.py`) |

The 4 remaining errors are all the GCT USB4105 receptacle's own land pattern, which places
its NPTH mounting holes 0.175 mm from its ground pads. That is the manufacturer's pattern.
`docs/dfm/pcb.md` has it as the first thing to settle before ordering.

**Open for the design review**

1. **BLOCKING — the right magnet column runs through all three controls.** SW2 overlaps its
   magnet by 6.50 mm, SW1 by 3.50, S3 by 0.40, against a pocket that leaves 2.0 mm. Moving the
   columns inward clears all three and puts six pockets 4 mm over the battery cell, so it was
   implemented and withdrawn. `docs/architecture/pcb-constraints.md` has five options and what
   each costs. **This needs a decision before anything is ordered.**
2. **USB-C hole-to-pad at 0.175 mm** — confirm with the fab, change the receptacle, or accept
   for EVT only.
3. **U3's exposed pad** is unconnected pending a read of the Winbond rev L package section.
4. **396 unconnected items** — placement is done, routing is not.

### Earlier: board rebuilt from the new schematic

The board could not be regenerated at all until 2026-12-01: the 45 test points and 16 rail
jumpers had **no footprint**, so the generator stopped on the first one. With
`TestPoint:TestPoint_Pad_D1.5mm` (karti-pcb-dfm asks for >= 1.0 mm so a probe has something
to land on) and an 0603 for the jumpers, all 176 footprints place.

| Section | Before the rebuild | Now |
|---|---|---|
| Schematic parity | 154 | **46** (footprint/symbol field mismatches) |
| Unconnected items | 401 | 399 |
| DRC violations | 344 | 348 (silk overlaps, silk over copper, dangling vias) |

Routing is the open work: 29 short direct routes exist, 20 nets are left for hand routing.
Silk and courtyard cleanup follows placement, not before it.

## Baseline: 2026-11-30 (after migration into KartiLabs)

Measured with `kicad-cli` 10.0.8. This is the starting worklist; CI re-measures it on every push.

**ERC: 1078 items**

| Count | Severity | Type | Notes |
|---|---|---|---|
| 765 | warning | endpoint_off_grid | Altium import on a different grid; cosmetic |
| 212 | warning | lib_symbol_issues | symbols embedded from the import, not from a library |
| 63 | warning | unconnected_wire_endpoint | check each one |
| 21 | error | power_pin_not_driven | needs power flags or a real fix |
| 15 | error | unresolved_variable | leftover Altium text variables |
| 1 | error | pin_not_connected | check |
| 1 | warning | missing_unit | check |

**DRC: layout in progress**

| Count | Type | Notes |
|---|---|---|
| 313 | unconnected_items | routing not finished |
| 199 | net_conflict (parity) | board nets out of sync with the schematic: update PCB from schematic |
| 111 | lib_footprint_mismatch | footprints differ from the import cache |
| 111 | footprint_symbol_field_mismatch (parity) | fields differ between schematic and board |
| 91 / 63 | silk_over_copper / silk_overlap | cleanup |
| 60 | padstack | review |
| 55 | malformed_courtyard | vendor footprints; fix in the library |
| 43 | solder_mask_bridge | review per part |

## Changes made during migration

- Project flattened into `hardware/`; unused duplicate footprint folder and its absolute-path library entry removed.
- Distributor fields (Mouser / Arrow part numbers and price links) stripped from the schematic. Supplier data lives
  in Karti Ops, not in the public repo. ERC results were identical before and after.
