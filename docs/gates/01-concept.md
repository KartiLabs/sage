# Gate 01 · Concept

Status: **in progress**. Process: [Karti Labs lifecycle](https://github.com/KartiLabs/karti.co/blob/main/docs/LIFECYCLE.md)

## Exit criteria

- [x] Requirements written (`docs/requirements/PRD.md`), with EVT exit criteria
- [x] Operating environment (`docs/requirements/environment.md`)
- [x] Architecture / block diagram and first power budget (`docs/architecture/`). Power budget to be confirmed by EVT measurements
- [x] Key parts selected (`docs/architecture/parts.md`). Alternates and stock check still open
- [x] Schematic captured. Imported from Altium, then **redrawn natively** from a reviewable source (`hardware/design/sheet0*.py` rendered by `tools/gen_schematic.py`)
- [x] Schematic ERC clean — **0 items, 0 errors** (see the 2026-12-01 baseline below). Nothing is
  suppressed by us. Four checks sit at KiCad 10's own defaults of `ignore` — `single_global_label`,
  `four_way_junction`, `simulation_model_issue`, `footprint_filter` — proved to be stock by running
  ERC on a blank project, which ignores the same four. Turning the three relevant ones on finds
  **2 + 2 items and no connectivity defect**: global labels `3V3_NAND` and `EPD_3V3` are each used
  once (both nets are complete — `3V3`→JR8→U3's VCC, and U1's V3P3 pin 46→JR15→J1.7 — so they
  should be local labels, which is a naming fix, not a wiring one), and two footprint filters do not
  match our own footprints (`batt_pads_3p_keyed`, `tssop-24_4.4x7.8mm_p0.65mm`). Recorded here
  rather than turned on, because turning a check on is a decision and this line previously implied
  there was nothing to decide
- [x] Every user control reaches its opening through the enclosure wall — SW1/SW2/S3/J3, modelled as `EDGE_MOUNT` in `placement.py` and checked by `tools/check_fit.py`, not asserted in prose. **Was ticked and untrue until 2026-12-22:** the openings were on the opposite side from the controls once the board is turned over. Openings moved to the left; the check now reads them from the enclosure STEP (`pcb-constraints.md` §11)
- [x] U3's WSON-8 exposed pad: **left floating** (Ty, 2026-12-02). Nothing in the rev L datasheet asks for it to be grounded
- [x] The charger's CHG and PG outputs reach MCU GPIOs, so firmware can tell charging from charged — **R-17 met** (was asserted and untrue until 2026-12-02)
- [x] Which side of the board the panel sits on: **opposite the parts** — written down in `pcb-constraints.md` §6 after being assumed in three places and stated in none
- [ ] First-pass COGS estimate under the ceiling. **Estimated 2026-12-29 and over it:** BOM about $50 ($35 to $69), landed
  about $59, against $30 to $35 (`docs/cost/estimate.md`). **Ty decides** price, display, or accept the gap
- [ ] Enclosure concept: frame + magnetic foot, drop strategy (Fusion)
- [x] Add serial NAND storage to the schematic — U3, W25N01GV, 1 Gbit, on sheet `02-mcu`, with its bus verified pin-for-pin against the design table
- [x] Panel part number: ET047TC1
- [x] Display ribbon: J1 in line with where the tail leaves the glass, before routing (`pcb-constraints.md` §12). Settled from E Ink's drawing and checked by `tools/check_fit.py`
- [x] Schematic proofed a second time against the panel and part datasheets, 2026-12-22 (`docs/dfm/schematic-review.md` §8). Eleven findings fixed
- [ ] **Ty decides:** off current against R-16, and a battery fuse (`docs/ideas.md` #50, #51)
- [x] Case 0.8 mm deeper for the parts on the display's tail, 11.3 mm (Ty, 2026-12-22): `enclosure-functional.md` §12
- [x] No two parts of the enclosure share space and all six snaps hold (2026-12-22): `enclosure-functional.md` §13, checked by `tools/check_overlaps.py`
- [x] Foam holds the board and the battery from behind (Ty, 2026-12-22): `enclosure-functional.md` §14. Foam grade not picked
- [ ] Confirm panel temperature range and supply
- [x] Sales channel: direct-to-consumer only at launch

## Baseline: 2026-12-22 (schematic proof and display connector)

| | Before | Now | |
|---|---|---|---|
| ERC items | 0 | **0** | |
| DRC errors | 8 | **8** | the same accepted eight |
| DRC warnings | 212 | 219 | all footprint-library or loose-via, from the new placement |
| Unconnected | 398 | 408 | not routed; D6 and the two new control nets |
| Schematic parity | 0 | **0** | |
| Footprints | 169 | 170 | D6 |
| Pads of J1 where the display's plug needs them | **2 of 44** | **44 of 44** | |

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

### Board — placed, not routed; every control now reaches its opening

Updated 2026-12-02 (PR #8).

| | At the rebuild | PR #7 | Now |
|---|---|---|---|
| DRC errors | 52 | 4 | **8** |
| Schematic parity | 154 | 0 | **0** |
| Silkscreen warnings | 211 | 2 | **0** |
| Unconnected | 401 | 396 | 398 |
| Netlist vs the design tables | — | 237/237 | **247/247** |
| Test points on their declared net | — | 45/45 | **37/37** |
| Footprints matching the design tables | — | 176/176 | **169/169** |
| Land patterns clearing their own holes | not checked | not checked | **checked, 2 parts flagged** |
| DRC failing the build | **never** | **never** | **yes** (`tools/check_drc.py`) |
| Edge-mounted parts reaching their opening | not checked | not checked | **4/4 pass** |
| Enclosure fit check | — | passes | **passes** |

**All 8 DRC errors are accepted in writing and enforced.** `tools/check_drc.py` fails the build
on any violation that is not in its accepted list — and on an accepted entry that stops matching.
Proved to fire on all four paths before being trusted.

**DRC errors went 4 → 8 on purpose.** Four are the USB-C land pattern as before. The other four
are the new C&K KMS2xxGP switch's own unplated locating pegs, 0.175 mm from its own GND pads —
the *same class*, found by a check that did not exist a day ago, in the hour the part was chosen
rather than after routing. Both are in `docs/dfm/pcb.md` item 1 as one fab question.

**Treat the DRC number as a floor, not a result.** The board has 17 short direct routes and no
poured copper. Clearance violations cannot appear where there is no copper, so this number can
only rise as routing proceeds.

**Open for the design review**

1. ~~**BLOCKING** — the right magnet column runs through all three controls.~~ **Closed, and
   not by moving a magnet.** SW1/SW2 are now the C&K KMS2xxGP at **1.42 mm**, which fits under
   a magnet pocket within the 2.0 mm it leaves. The same part change is what made the buttons
   side-actuated, so one decision closed two items. `check_fit.py` now prints *placement agrees
   with pcb-constraints.md*.
2. ~~**DECISION NEEDED** — the charger's status outputs do not reach the MCU.~~ **Closed
   2026-12-02 (Ty: option A).** `~CHG` → IO3 with a 10 kΩ pull-up (R41); `~PG` → IO46 with
   **no** external resistor. The datasheet check the recommendation was conditional on changed
   the answer: GPIO46 straps **chip boot mode**, and Table 3-3 needs it **low** for download
   boot, so a pull-up there would have stopped the BOOT button flashing the board. One resistor,
   not two. **R-17 is now met.** Carried forward: both spare GPIOs are spent, and the 3V3
   hand-via budget is used up exactly at 4 of 4.
3. ~~**Unplated hole to pad at 0.175–0.194 mm on J3 and SW1/SW2.**~~ **Accepted for EVT
   2026-12-02 (Ty); revisit at DVT.** Our 0.25 mm house rule was written for *plated* holes.
   Accepting it is what made **DRC a gate for the first time**: nothing had ever failed the
   build on DRC, and eight permanent errors are eight places for a ninth to hide. The
   acceptance now lives as data in `tools/check_drc.py`, which fails on anything else —
   errors by type, part **and count**, warnings by type, and a stale acceptance too.
4. **S3's ON/OFF silkscreen is removed, not fixed.** The circuit is known; which end of the
   slider makes it is not, and the C&K drawing is behind a 403. One minute with a meter at
   bring-up settles it and the enclosure marking together. `pcb-constraints.md` §7. (2026-12-22: which
   contact is ON was documented backwards; corrected there.)
5. **398 unconnected items** — placement is done and checked, routing is not started.
7. **`EN` and P1's battery legend are not printed** — no room at this placement once part bodies
   and the board's chamfers are honoured. Open item 12; find the room when the bottom strip is
   routed.
6. Press force vs magnet shear needs redoing: both earlier analyses were against parts the
   board no longer carries.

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
