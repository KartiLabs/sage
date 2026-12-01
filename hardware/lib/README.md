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

## AXE544127 — two separate problems

**Pin functions are not published here.** The symbol names its pins `P1`…`P44`. Which panel signal
sits on which pin comes from E Ink's ET047TC1 specification, which is marked *confidential — shall
not be reproduced in whole or in part*, and this repo is public. The mapping lives in Karti Ops and
is applied as net labels on the schematic sheet.

> **This is a holding position, not a solution.** Any schematic that connects this panel shows the
> mapping by construction: a net label on a pin *is* the mapping, and a drawn sheet publishes all
> 44 of them at once. So the same question returns, larger, when sheet `03-epd` is drawn, and it
> bears on whether the hardware can be public at all under CERN-OHL. **It needs Ty's decision and
> probably a conversation with E Ink**, not a workaround in a library file. Tracked in
> `docs/ideas.md` #27.

**The pad-1 row convention is unresolved.** Panasonic's drawing carries no pin numbering and their
datasheet states the part has no top-bottom or left-right orientation marking. The schematic's
convention and E Ink's disagree by a row swap, which is a mirror and so cannot be fixed by rotating
the part in layout. Managed rather than solved — see
`docs/architecture/schematic-redraw-plan.md` §4.

## Design notes carried in the symbols themselves

- **TPS65185**: single unit, deliberately. This design already lost five pins to an unplaced second
  unit. `PBKG` (22) and the thermal pad (49) are grouped with the negative rails, not the grounds,
  because TI says to tie them to VN and explicitly *not* to ground.
- **BQ24040**: pin 6 is marked no-connect. TI: *"Do not make a connection to this terminal … Do not
  route through this terminal."*
