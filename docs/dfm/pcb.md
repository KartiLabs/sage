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

### 1. USB-C receptacle: 0.175 mm from its mounting hole to its ground pads

`USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal` places its NPTH mounting holes
0.175 mm from pads A1, B1, A12 and B12. **This is the manufacturer's own land pattern**, not
a choice this layout made, and it applies to every board that uses the part.

It is under JLCPCB's usual 0.2 mm NPTH-to-copper figure, so it shows as **4 DRC errors** and
they are deliberately left visible rather than suppressed. Three ways out:

1. Confirm with the fab that 0.175 mm NPTH-to-copper is acceptable — it very often is, since
   this is a mainstream part.
2. Move to a receptacle with a looser pattern (`Connector_USB` has Amphenol, CNCTech and
   G-Switch alternatives). This changes the enclosure opening, so it is a mechanical decision
   as well as an electrical one.
3. Accept the risk for EVT only and revisit at DVT.

A narrowly-scoped `.kicad_dru` exception was tried and **rejected**: adding the rule caused
KiCad to mis-apply the via rules and report 72 errors instead of 4. The house rules are left
alone, and this exception is written down here instead.

### 2. U3's exposed pad is unconnected

The W25N01GV's WSON-8 pad has no net. Winbond gives the pinout only as a drawing and rev L
does not say whether it should be grounded. Left unconnected — an unconnected pad is never a
short, a wrongly grounded one can be — and listed in `UNMODELLED_PADS` in the design table.
Read the rev L package section and decide before EVT.

## Accepted, with reasons

- **`lib_footprint_mismatch` (168 warnings).** Every footprint has its silkscreen stripped
  except the pin-1 mark, so none matches its library copy byte-for-byte. That is the point —
  see the silkscreen section below.
- **`via_dangling` (28).** Ground stitching vias on an unrouted board. They connect once the
  pours are filled and the remaining nets are routed.
- **`unconnected_items` (391).** The board is placed and partly routed; 20 nets remain.

## Silkscreen

Reference designators and footprint outlines are on **F.Fab**, which is what the assembly
drawing reads. **F.Silkscreen carries only what someone at the bench needs** with no schematic
open: the button functions, the UART pin-out, the LED meanings, battery polarity, and a
pin-1 or polarity mark on each of the 26 parts that can be fitted the wrong way round. Board
identity is on the back, where there is room for it.

That took silk warnings from 211 to 8.

## Test and bring-up

- 45 test points on 1.5 mm pads, one on every rail and every bus.
- 16 rail jumpers, each verified in the netlist to be genuinely in series.
- UART, EN and BOOT are reachable with the enclosure partly assembled.

## Before ordering

1. `run_drc`: 4 errors, all the USB-C land pattern above — resolve item 1 first.
2. `run_erc`: 0. ✅
3. Schematic parity: 0. ✅
4. Route the remaining 20 nets and fill the pours.
5. Gerbers, drill, pick-and-place and BOM opened in a Gerber viewer.
6. Board STEP checked against the enclosure.
