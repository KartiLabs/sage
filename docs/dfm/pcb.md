# PCB DFM — Sage (EPD-Magnet)

Checked against the house rules in `hardware/EPD-Magnet.kicad_dru`. Fab capability figures
were read from the JLCPCB and PCBWay pages on 2026-11-30 and **must be re-checked at the
EVT gate**.

## Stack-up and class

| | |
|---|---|
| Size | 65.0 × 118.0 mm, four layers |
| Thickness | **1.0 mm** (down from the import's 1.766 mm; set by the enclosure stack-up) |
| Finish | HASL lead-free is adequate; ENIG if the 0.4 mm-pitch panel FPC needs it |
| Track / space | 0.25 mm tracks used, 0.127 mm floor |
| Via | 0.6 mm pad / 0.3 mm drill throughout |

Everything sits in the cheapest standard tier at both fabs, with one exception below.

## Settled, and now enforced

### 1. Two land patterns put an unplated hole inside our 0.25 mm house rule — accepted for EVT

**8 DRC errors, one class, neither of our making.** Both are a part's own NPTH against that
part's own pads, so no amount of moving anything fixes either:

| Part | Pads | Hole | Measured |
|---|---|---|---|
| **J3** `USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal` | A1, B1, A12, B12 (GND) | ⌀0.65 mounting | **0.194 mm** |
| **SW1, SW2** `SW_SPST_CK_KMS2xxGP` | pad 2 (GND), both ends | ⌀0.90 locating pegs | **0.175 mm** |

(`check_footprints.py` measures drill edge to pad edge and reports 0.175 mm for J3 too, and
also flags its VBUS_RAW pads A4/B9, which KiCad's rule does not reach. The two conventions
differ by the hole's tolerance allowance; neither changes the decision.)

Both are under JLCPCB's usual 0.2 mm NPTH-to-copper figure. **Accepted for EVT by Ty,
2026-12-02**, and left visible rather than suppressed — our 0.25 mm rule was written for *plated*
holes, and 0.175–0.2 mm to an unplated hole is routine at both fabs.

**Revisit at DVT**, by confirming with the chosen fab or by changing the parts. The receptacle has
looser alternatives in `Connector_USB` (Amphenol, CNCTech, G-Switch) and the switch has Omron
B3U-3100P and Alps SKRTLAE010 — but either change moves an enclosure opening, so neither is only
an electrical decision.

**The acceptance is enforced, not just recorded.** Until now nothing failed the build on DRC: CI
printed a table and moved on. `tools/check_drc.py` now fails on any violation that is not accepted
in writing — errors matched on type, part **and count** (a fifth J3 violation fails), warnings
matched on type (counts drift with the part count; kinds do not), and a **stale** acceptance fails
too, so an entry can never quietly stop describing the board. Run it locally with:

```
kicad-cli pcb drc --severity-all --schematic-parity --format json -o out/drc.json hardware/EPD-Magnet.kicad_pcb
python3 -I tools/check_drc.py out/drc.json
```

A narrowly-scoped `.kicad_dru` exception was tried and **rejected**: adding the rule caused
KiCad to mis-apply the via rules and report 72 errors instead of 4. The house rules are left
alone, and this exception is written down here instead.

The switch half of this was found **the same hour the part was chosen**, because
`check_footprints.py` now compares unplated holes against pads (check 1b). Before this PR it
compared pads to pads only, and the USB-C pair had been in the board for two revisions.

### 2. ~~The charger's two status outputs do not reach the MCU~~ — closed

Closed 2026-12-02 (Ty: option A). `~CHG` → IO3 with **R41, 10 kΩ** pulling it up; `~PG` → IO46
with **no external resistor**, on the ESP32-S3's internal pull-up, because GPIO46 straps chip boot
mode and a pull-up there would stop the BOOT button reaching download mode (datasheet v2.2 Table
3-3). Full reasoning in `docs/architecture/pcb-constraints.md` §8. R-17 is met.

**One thing to carry forward:** both spare GPIOs are now spent, and R41's 3V3 pad used the last
slot in the hand-via budget — 4 of 4. The next 3V3 pad that cannot take an automatic via stops
the build, by design.

**Firmware must enable the internal pull-up on IO46.** There is no external one, on purpose.

## Accepted, with reasons

- **`lib_footprint_mismatch` (161 warnings).** Every footprint has its silkscreen stripped
  except the pin-1 mark, so none matches its library copy byte-for-byte. That is the point —
  see the silkscreen section below.
- **`via_dangling` (51).** 28 ground stitching vias and 23 3V3 vias on a board whose copper
  pours are not yet filled. They connect once the zones are poured.
- **`unconnected_items` (398).** The board is **placed, not routed**: 17 short direct routes
  and no poured copper, against ~398 pad connections on 138 nets. GND and 3V3 go to the
  planes; 20 nets are left for interactive routing. Treat the DRC error count as a floor, not
  a result — **clearance violations cannot appear where there is no copper**, so this number
  can only rise as the board is routed.

## 3V3 pads that take their via by hand

23 of the 27 pads on 3V3 get a via to the In2 plane placed automatically. Four cannot: a via
beside the pad has nowhere legal to go, and each needs a fan-out track into open copper
first. They are listed in `hardware/design/placement.py` as `VIA_BY_HAND` with the reason,
and the generator stops if any pad **not** on that list cannot be served.

| Pad | Why |
|---|---|
| U1.45 | a 0.25 × 0.875 mm pin on the TPS65185 QFN, boxed in by U1's own exposed pad and L1 |
| R1.2 | congestion — fan out into open copper, then via |
| R3.2 | congestion — fan out into open copper, then via |
| R4.2 | congestion — fan out into open copper, then via |

Which three pads these are is **not** fixed in the design table, and deliberately: an earlier
version named them by reference and one regeneration moved the wedged pad from R7 to R4, so
the list silently stopped describing the board. The table now carries a **budget** (four) and
a reason per pad where one is worth writing down; the generator stops if more pads than the
budget cannot be served.

## Silkscreen

Reference designators and footprint outlines are on **F.Fab**, which is what the assembly
drawing reads. **F.Silkscreen carries only what someone at the bench needs** with no schematic
open: the button functions, the UART pin-out, the LED meanings, battery polarity, and a
pin-1 or polarity mark on each of the 26 parts that can be fitted the wrong way round. Board
identity is on the back, where there is room for it.

That took silk warnings from 211 to **0**.

The last four went this PR, and the way they went matters more than the number. A label that
cannot be nudged clear used to be printed on top of whatever was there and **return silently**
— the only witness was a `silk_over_copper` warning in a report nobody reads line by line, and
`OFF`, `BOOT` and the battery `−` sat on pads for two revisions. The generator now names every
label it could not place, **and every label it moves more than 2 mm**, so the fix lands in the
table rather than in the search.

That second report is what mattered. Five labels were drifting silently — `SHIP` **8.5 mm** from
its own switch, `BOOT` 5.5 mm, `UART` 2.5 mm — because the placer only complained when it
*failed*, never when it succeeded badly. Every position in the `SILK` table is now the final
position and the placer moves nothing. Three labels changed on purpose:

- `+` and `−` **deleted.** P1 is a three-pad connector whose pads run along *x*; the two marks
  were stacked vertically, clear of all three, naming nothing — and the thermistor pad in the
  middle, the one a 2-wire cell gets wrong, was never marked. There is no room for a correct
  legend at this placement (nothing clear within 15 mm of the `+` pad), so it waits for the
  bottom strip to be routed. `pcb-constraints.md` §10.
- `BOOT` outboard of S2 instead of inboard, where the 1V8 parts are. **`EN` is not printed
  at all**: its position sat *inside S1's body*, which the 3D render showed and no check did,
  and with bodies and chamfers both honoured there is no clear spot within 7.5 mm.
- Two gaps in the placer closed on the way: it did not know about **part bodies** (a label can
  be clear of every pad and still be under the part), and it treated the board as a
  **rectangle**, ignoring the four corner chamfers — the same approximation that put two parts
  over a corner earlier in this project. It now tests against `outline_poly()`, the boss holes
  and the FPC slot.
- `ON` / `OFF` **deleted**. See `pcb-constraints.md` §7 — the circuit is known, the slider
  direction is not, and a ship switch labelled backwards ships every unit dead.

## Test and bring-up

- **37** test points on 1.5 mm pads, one on every rail and every bus. Down from 45: TP8, TP10,
  TP15, TP16, TP17 and TP18 were duplicates, and TP27/TP28 went when the two spare GPIOs became
  CHG_STAT and CHG_PG — nets TP11 and TP12 already probe. Each removal was duplicates of a net already probed elsewhere, or sat on a
  static level reachable at the part's own pad. The rule they were culled against is written
  at the head of `TEST_POINTS` in `sheet01_power.py`, so the next one added has a test to
  pass: *a test point earns its place if the net is not already probed and the pad is not
  reachable at the part.*
- 16 rail jumpers, each verified in the netlist to be genuinely in series.
- UART, EN and BOOT are reachable with the enclosure partly assembled.

## Before ordering

1. `run_drc`: **8 errors**, all the unplated-hole class in item 1 — resolve item 1 first.
2. `run_erc`: 0. ✅
3. Schematic parity: 0. ✅
4. Route the remaining 20 nets and fill the pours.
5. Gerbers, drill, pick-and-place and BOM opened in a Gerber viewer.
6. Board STEP checked against the enclosure.
