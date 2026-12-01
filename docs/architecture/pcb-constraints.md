# PCB constraints from the enclosure

Where the mechanical and PCB tracks meet. Agreed 2026-12-01 between the stack-up
(`stack-up.md`), the enclosure work (PR #4) and the schematic redraw
(`schematic-redraw-plan.md`). **Changing anything here changes the other track**, so it changes
here first.

Coordinates are enclosure coordinates: origin at the bottom-left of the front face, X across
(±35.0), Y up (0 at the bottom edge, 122.0 at the top), Z into the device from the front face.

---

## 1. Board outline

| | Value | Why |
|---|---|---|
| Outline | **65.0 × 118.0 mm** | 60 mm was too tight: at 60 × 118 the courtyard density with the NAND, test pads and jumpers is 49.3 %, and the battery pocket, module and dense cluster do not fit end to end. 65 mm drops it to 43.6 % and gives a 12.5 mm strip either side of the battery pocket. The stack-up allows up to 66.6 |
| Thickness | 1.00 mm, 4 layers | Down from the imported 1.766. Buys 0.77 mm of crush depth at no cost |
| Battery pocket | ~42 × 62 mm cut-out | 40 × 60 × 4.0 mm pouch cell, co-planar (Option A) |
| Component side | one side only, facing back into the cavity | Already true of the import, but on the wrong layer — flip to F.Cu |
| Height ≤ 118 mm | **hard** | This is what keeps the envelope at 122 mm. At 126 mm the enclosure goes to 130 mm and the bottom bezel to 21.4 mm |

## 2. Fixed part positions

All openings are on the **bottom edge** and the **right side edge**. The front face carries only
the LED; the left side and the back are unbroken.

| Part | Position | Note |
|---|---|---|
| **J3 USB-C** | bottom edge, centred on X | Cable hangs straight down on a fridge; the foot has a channel under it |
| **SW1 / SW2 buttons** | **right side edge**, actuating in −X, centres at Y 42 and Y 58 | Actuator centreline Z ≈ −4.6 from the front face, i.e. behind the panel plane on the component side |
| **S3 ship-mode slide switch** | **right side edge**, Y 24 | |
| **Status LED** | **front face**, (X 0, Y 2.2), ⌀1.6 window | Must sit *below* the panel, not behind it |
| S1 / S2 (EN / BOOT) | no enclosure opening | EVT-only, DNP for production |

### Why the buttons are not on the front face

The panel **module** is 115.2 mm tall and spans Y 4.30 – 119.50. The *active area* spans
Y 13.92 – 117.60, so the band at **Y 4.30 – 13.92 is opaque bezel but still glass**. A front-face
actuator there would have to pass through it. The front face is panel-free only below Y 4.30 — a
4.30 mm strip, too small for a ⌀5.0 button but fine for a ⌀1.6 LED window.

Keeping front-face buttons would need the panel's bottom edge at Y ≥ 12, which means a 129.7 mm
envelope and a 21.6 mm bottom bezel. Rejected: 122 mm is worth more than front buttons.

**Open:** side-actuated buttons push the frame along the fridge door, which is the direction magnet
retention is weakest (friction-limited, ≈0.3 × normal force). Press force and travel stop are being
worked in the mechanical track; this may need measuring alongside the magnet pull.

## 3. Magnet keep-outs

Magnet pockets intrude into the cavity from the back shell. Eight magnets, 2.0 mm + 0.5 mm steel
yoke + 0.3 mm clearance.

| | Value |
|---|---|
| Magnet columns | X 21.5 – 31.5, **both sides** |
| Magnet rows | Y 14, 41, 68, 95 |
| Max component height under a magnet | **3.1 mm** |
| Back-layer copper under a magnet | none |

0603 jumpers and test pads are ~0.55 mm, so they are ideal under magnets. What must **not** sit in
a magnet column:

- **L1 / L2 (WE-LQS 4018)** — N52 next to a power inductor biases the core and eats usable flux
  swing. These two are the TPS65185's boost and inverter; if they saturate, the panel rails
  collapse.
- Any **ferrite bead** added for the EVT filtering provisions, for the same reason.
- **J3 (USB-C, 3.26 mm)** and **IC1 (ESP32-S3 module, 3.10 mm)** are at or over the height limit.

### The antenna conflict is not yet resolved

IC1's antenna needs ~15 mm clear of magnets and steel. With magnet columns at X 21.5 – 31.5 both
sides running Y 14 – 95, that pushes the antenna toward |X| < 6.5 — the middle of the board, which
is the worst place for a PCB antenna. The product already mounts on a steel door, which is the
worst case in the spec, and setup happens over Wi-Fi.

**If the two genuinely conflict, drop or move a magnet.** Fewer magnets with a working radio beats
eight magnets and a product that cannot finish setup on a fridge door.

## 4. Open against this document

| # | Item | Owner |
|---|---|---|
| 1 | Antenna keep-out drawn against the magnet columns | mechanical |
| 2 | 0.4 mm unaccounted for between this stack-up's cavity (5.52 mm) and the enclosure model's (5.92 mm) | mechanical |
| 3 | Whether SW1/SW2 (TL3330) actuate on the right axis for a side-edge mount | schematic |
| 4 | Press force and travel stop for side buttons vs magnet shear | mechanical |
| 5 | IP54 cost now that the right side edge has three penetrations | mechanical |
