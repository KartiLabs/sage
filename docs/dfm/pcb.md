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

## Open — needs a decision before ordering

### 1. Two land patterns put an unplated hole inside our 0.25 mm house rule

**8 DRC errors, one class, neither of our making.** Both are a part's own NPTH against that
part's own pads, so no amount of moving anything fixes either:

| Part | Pads | Hole | Measured |
|---|---|---|---|
| **J3** `USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal` | A1, B1, A12, B12 (GND) | ⌀0.65 mounting | **0.194 mm** |
| **SW1, SW2** `SW_SPST_CK_KMS2xxGP` | pad 2 (GND), both ends | ⌀0.90 locating pegs | **0.175 mm** |

(`check_footprints.py` measures drill edge to pad edge and reports 0.175 mm for J3 too, and
also flags its VBUS_RAW pads A4/B9, which KiCad's rule does not reach. The two conventions
differ by the hole's tolerance allowance; neither changes the decision.)

Both are under JLCPCB's usual 0.2 mm NPTH-to-copper figure. They are left visible rather than
suppressed. Three ways out, the same for both:

1. Confirm with the fab that 0.175 mm **unplated**-hole-to-copper is acceptable — it very
   often is, and both are mainstream parts. Our 0.25 mm rule was written for plated holes.
2. Change the parts. The receptacle has looser alternatives in `Connector_USB` (Amphenol,
   CNCTech, G-Switch) and the switch has Omron B3U-3100P and Alps SKRTLAE010 — but both
   changes move an enclosure opening, so neither is only an electrical decision.
3. Accept for EVT and revisit at DVT.

A narrowly-scoped `.kicad_dru` exception was tried and **rejected**: adding the rule caused
KiCad to mis-apply the via rules and report 72 errors instead of 4. The house rules are left
alone, and this exception is written down here instead.

The switch half of this was found **the same hour the part was chosen**, because
`check_footprints.py` now compares unplated holes against pads (check 1b). Before this PR it
compared pads to pads only, and the USB-C pair had been in the board for two revisions.

### 2. The charger's two status outputs do not reach the MCU

`CHG_PG` reaches IC2.5 and TP12 and nothing else — an open-collector output with **no
pull-up**, so the test point floats. `CHG_STAT` reaches the LED but no MCU pin. Firmware
therefore cannot tell charging from charged, which R-17 asks for. Fixing it costs the last
two free GPIOs on the module, both ESP32-S3 strapping pins. Four options and a recommendation
are in `docs/architecture/pcb-constraints.md` §8. **Decide before routing** — it is two
resistors now and a respin later.

## Accepted, with reasons

- **`lib_footprint_mismatch` (162 warnings).** Every footprint has its silkscreen stripped
  except the pin-1 mark, so none matches its library copy byte-for-byte. That is the point —
  see the silkscreen section below.
- **`via_dangling` (51).** 28 ground stitching vias and 23 3V3 vias on a board whose copper
  pours are not yet filled. They connect once the zones are poured.
- **`unconnected_items` (394).** The board is **placed, not routed**: 19 short direct routes
  and no poured copper, against ~394 pad connections on 140 nets. GND and 3V3 go to the
  planes; 20 nets are left for interactive routing. Treat the DRC error count as a floor, not
  a result — **clearance violations cannot appear where there is no copper**, so this number
  can only rise as the board is routed.

## 3V3 pads that take their via by hand

23 of the 26 pads on 3V3 get a via to the In2 plane placed automatically. Three cannot: a via
beside the pad has nowhere legal to go, and each needs a fan-out track into open copper
first. They are listed in `hardware/design/placement.py` as `VIA_BY_HAND` with the reason,
and the generator stops if any pad **not** on that list cannot be served.

| Pad | Why |
|---|---|
| U1.45 | a 0.25 × 0.875 mm pin on the TPS65185 QFN, boxed in by U1's own exposed pad and L1 |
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
label it could not place, and suggests the nearest clear spot, so the fix lands in the table
rather than in the nudge. All three were then moved on purpose:

- `−` down 1.7 mm, off TP33's VCOM pad. A polarity mark outranks a probe pad's neighbourhood.
- `EN` and `BOOT` outboard of S1/S2 instead of inboard, where the 1V8 parts are. **Both**
  moved, not just the one that collided: two identical switches labelled on opposite sides of
  their parts is how a bench tech presses the wrong one.
- `ON` / `OFF` **deleted**. See `pcb-constraints.md` §7 — the circuit is known, the slider
  direction is not, and a ship switch labelled backwards ships every unit dead.

## Test and bring-up

- **39** test points on 1.5 mm pads, one on every rail and every bus. Down from 45: TP8, TP10,
  TP15, TP16, TP17 and TP18 were duplicates of a net already probed elsewhere, or sat on a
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
4. Resolve item 2 (`CHG_PG`) — it is a schematic change, so it comes **before** routing.
5. Route the remaining 20 nets and fill the pours.
6. Gerbers, drill, pick-and-place and BOM opened in a Gerber viewer.
7. Board STEP checked against the enclosure.
