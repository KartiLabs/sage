# Karti symbol library

Symbols we author and own, for parts KiCad's stock libraries don't carry. Everything else in this
design comes from KiCad stock — see `docs/architecture/schematic-redraw-plan.md` §2.

## The source is `symbols.py`, not the `.kicad_sym`

A 49-pin PMIC symbol is ~700 lines of S-expression. Nobody can check that against a datasheet.
The pin table in `symbols.py` can be checked in a minute, which is the whole point: this library
exists because the Altium import's symbols could not be audited.

```
python3 tools/gen_symbols.py        # symbols.py  ->  Karti.kicad_sym
python3 tools/verify_symbols.py <SYMBOL> <datasheet.pdf>
```

`Karti.kicad_sym` is a normal KiCad library — open it in the symbol editor and it behaves like any
other. But **edits belong in `symbols.py`** and get regenerated, so the reviewable source stays the
source.

## Verification status

Every pin is either auto-confirmed against the datasheet's own pin-function table, or hand-checked
with the reason recorded in `manual_verify`. Nothing is unverified.

| Symbol | Pins | Auto | By hand | Mismatches |
|---|---|---|---|---|
| TPS65185RGZR | 49 | 43 | 6 | 0 |
| BQ24040DSQ | 11 | 10 | 1 | 0 |
| W25N01GV | 8 | 0 | 8 | 0 |
| AXE544127_ET047TC1 | 48 | 0 | 48 | 0 |

The two zero-auto rows are honest, not lazy: Winbond publishes the W25N01GV pinout only as a
drawing, and Panasonic publishes no pin numbering for the AXE544127 at all. `verify_symbols.py`
reports that it cannot parse those rather than returning a meaningless pass — it originally
returned a false mismatch, which is worse than no answer.

## AXE544127 — the open risk

Pins are named for the panel's functions rather than Panasonic's numbering, so a reviewer can see
what each one carries. **Ty decided on 2026-12-01 that the hardware stays public** (`docs/ideas.md`
#27, #40): the same mapping has been in `hardware/EPD-Magnet.kicad_sch` on `main` since the
migration anyway, and a schematic that connects the panel publishes it by construction.

**The pad-1 row convention is unresolved.** Panasonic's drawing carries no pin numbering and their
datasheet states the part has no top-bottom or left-right orientation marking. The imported
schematic's convention and E Ink's disagree by a row swap, which is a *mirror* — and a mirror
cannot be corrected by rotating the part in layout, so one of them is simply wrong. If E Ink's is
right and the board is built to the other, +15 V lands on the panel's −15 V pin on first power-up.

The symbol is drawn to **E Ink's** numbering, because the panel is the part that dies. Managed
rather than solved — see `docs/architecture/schematic-redraw-plan.md` §4 for the rail jumpers and
the bring-up meter check that contain it.

## Design notes carried in the symbols themselves

- **TPS65185**: single unit, deliberately. This design already lost five pins to an unplaced second
  unit. `PBKG` (22) and the thermal pad (49) are grouped with the negative rails, not the grounds,
  because TI says to tie them to VN and explicitly *not* to ground.
- **BQ24040**: pin 6 is marked no-connect. TI: *"Do not make a connection to this terminal … Do not
  route through this terminal."*
