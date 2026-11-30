# Gate 01 · Concept

Status: **in progress**. Process: [Karti Labs lifecycle](https://github.com/KartiLabs/karti.co/blob/main/docs/LIFECYCLE.md)

## Exit criteria

- [ ] Requirements written (`docs/requirements/PRD.md`)
- [ ] Architecture / block diagram and power budget (`docs/architecture/`)
- [x] Key parts selected (see README)
- [x] Schematic captured (imported from Altium into KiCad 10)
- [ ] Schematic ERC clean, or every remaining item explained
- [ ] First-pass COGS estimate under the ceiling
- [ ] Enclosure concept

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
