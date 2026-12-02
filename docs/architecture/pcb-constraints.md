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
| Corner chamfers | **10 mm at 45° on all four corners**, except one at **6 mm** | Crush zone. The odd corner is a keying feature so the board cannot be assembled rotated |
| FPC slot | **14 × 3 mm at Y 96 – 99** | The panel's ~106 mm tail folds through here |
| Boss clearance holes | **2 × ⌀5.2 at (X ±20, Y 2.1)** | |
| J1 position | **Y ≈ 100**, just above the FPC slot | |
| IC1 position | **top of the board**, antenna end flush with the top edge, centred in X | See §3 |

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

Settled 2026-12-01 with the enclosure track, after the first placement put the antenna in an
impossible position. Magnet pockets intrude into the cavity from the back shell.

| | Value |
|---|---|
| Magnet columns | **X ±26.0** |
| Magnet rows | **Y 14, 39, 64, 89** |
| Steel yoke plate | **62 × 88 mm, Y 8 – 96** |
| Max component height under a magnet | **2.0 mm** |
| Back-layer copper under a magnet | none |
| Usable component height elsewhere | **4.318 mm** |

### UNRESOLVED 2026-12-02 — the right-hand magnet column runs through all three controls

**This is the blocking item for the design review.** Found by `tools/check_fit.py`, which
checks the placement against this document on every change.

The right magnet column (X 26, rows Y 12 / 37 / 62 / 87) runs the full length of the right
edge, and §2 puts all three user controls on that same edge. Measured body-to-magnet overlap,
along the column:

| Control | Magnet | Overlap |
|---|---|---|
| **SW2** (PREV, Y 40) | (26, 37) | **6.50 mm** |
| **SW1** (NEXT, Y 56) | (26, 62) | **3.50 mm** |
| **S3** (ship switch, Y 22) | (26, 12) | **0.40 mm** |

A pocket leaves 2.0 mm; the buttons are 3.5 mm and the switch 3.0 mm. The two halves of this
document never contradicted each other out loud — §3 lists the parts that must not sit under
a magnet and the controls were simply not among them.

**A fix was proposed, implemented and withdrawn.** Moving the columns inward to X ±22 clears
all three and passes every other check — and puts six magnet pockets **4 mm over the battery
cell**, which occupies X ±20 under the pocket. The pocket leaves 2.0 mm there and the cell is
4.0 mm thick. `check_fit.py` now tests for that too, so it cannot be proposed blind again.

What is left is a judgement about priorities, not a nudge:

1. **Asymmetric magnet rows** — keep the left column at 12 / 37 / 62 / 87 and move the right
   column to the bands the controls leave free. Costs symmetry of pull, and the free bands are
   narrow.
2. **Fewer magnets on the right** — two instead of four. Costs retention on that edge.
3. **Thinner magnets in the control band** — a 1.0 mm magnet leaves ~3.1 mm. Costs pull
   force where it is already asymmetric.
4. **Move the controls to the top or bottom edge** — the bottom carries USB-C, the top is the
   antenna. Costs an enclosure redesign.
5. **Widen the board** so the columns clear both the controls and the cell. The stack-up
   allows up to 66.6 mm against 65.0 today — 1.6 mm, which is not enough on its own.

Nothing here is reversible by one number, which is why it is a review item and not a commit.

The 2.0 mm figure superseded a 3.1 mm one and then came back: the enclosure's own stack-up
resolves to a 4.918 mm cavity, which already contains this document's 0.600 mm tolerance line, so
usable height is 4.318 mm and under a magnet it is ~1.8–2.1 mm. **Use 2.0 mm.**

0603 jumpers and test pads are ~0.55 mm, so they sit happily under magnets. What must **not**:

- **L1 / L2 (WE-LQS 4018)** — N52 biases a power inductor's core and eats usable flux swing.
  These are the TPS65185's boost and inverter; if they saturate, the panel rails collapse.
- **Any ferrite-cored part**, including the beads added for the EVT filtering provisions.
- **J3 (USB-C, 3.26 mm)** and **IC1 (ESP32-S3 module, 3.10 mm)** — both over the height limit.

### Antenna — resolved by moving the module, not by dropping a magnet

| | Distance to antenna |
|---|---|
| Nearest magnets (Y 89) | 25.2 mm |
| **Steel yoke plate top edge (Y 96)** | **18.0 mm** ← binding |
| Requirement | 15 mm → 3.0 mm margin |

**IC1 sits at the top of the board, antenna end flush with the board's top edge, centred in X.**
Antenna region X ±9, Y 114 – 120.

With the module level with the magnet band instead, the nearest magnet is 12–14 mm and the antenna
would be forced to |X| ≤ 6 mm — mid-board, the worst place for it. The earlier yoke edge at Y 101
gave 13.0 mm and would have failed outright.

Worth keeping in proportion: the device mounts flat against a steel fridge door, so there is a
large steel plane ~10 mm behind the antenna in normal use. That dominates anything the yoke does
at 18 mm, and no placement fixes it — it is why `environment.md` already calls for RSSI measured
on steel versus free air. The yoke work buys back the part we control.

## 4. Open against this document

| # | Item | Owner | State |
|---|---|---|---|
| 1 | Antenna keep-out vs magnet columns | mechanical | **closed** — module moved to the board's top edge, 18.0 mm to the yoke, no magnet dropped |
| 2 | The 0.4 mm between the two stack-ups | mechanical | **closed** — a 1.0 mm front bezel wall this document never carried, plus the lens thickening 1.0 → 1.2 mm. Nothing came out of the lens or the tolerance |
| 3 | SW1/SW2 actuation axis for a side-edge mount | schematic | **RE-OPENED 2026-12-02 — the closing note had it backwards.** See §5 |
| 4 | Press force vs magnet shear | mechanical | **RE-OPENED 2026-12-02** — the 0.25 mm travel and ≤2.0 N here are **TL3330's** figures, and the board carries TL3342. The analysis and the BOM were done against different parts. See §5 |
| 5 | IP54 cost of a second opened face | mechanical | **closed** — stated in PR #4: one silicone part and two sealing washers, ~11 s of a 179 s build |
| 6 | Magnet pull measured on a real door | mechanical | **open** — every holding figure here is still calculated |
| 7 | R26/R27 discharge resistor values | schematic | **open** — 1 kΩ placeholder pending a sizing against the DIS pin rating |
| 8 | TXB0104 auto-direction on SPI | schematic | **open** |

Item 6 underwrites items 4 and 5: the 4.3× shear margin and the whole magnet band rest on a 45 N
pull figure that nobody has measured.


---

## 5. 2026-12-02 — the user controls cannot be operated, and this document is why

Found when Ty looked at the layout and said the ship switch faces inward. It does. So do the
buttons, and the USB-C mouth sits inside the board outline. All three trace back to this
document rather than to the layout, which implemented what it says.

### What was verified, from manufacturer drawings and not from inference

| Part | Drawing | Finding |
|---|---|---|
| **TL3342** (on SW1, SW2, S1, S2 today) | E-Switch catalogue p.22 | **TOP-actuated.** ⌀2.00 mm round actuator in the centre of the top face, 1.54 mm high, 5.10 × 5.10 body. It cannot be pressed through a side wall |
| **TL3330** | E-Switch catalogue p.20 | **"TACT SWITCHES SMT - RIGHT ANGLE".** Actuator "L" = 3.50 mm protruding horizontally, body 2.50 mm high, travel **0.25 mm ± 0.15**, force 130/260 gf |
| **JS102011SAQN** (S3) | KiCad F.Fab, C&K | Right-angle slide switch — correct *type*. Actuator tab protrudes 2.0 mm at footprint local +y |
| **GCT USB4105** (J3) | gct.co/files/drawings/usb4105.pdf | Body 7.35 mm deep, mouth opposite the 16 solder pads. The drawing carries an explicit **"PCB Edge"** datum on its recommended layout |

### The two errors, and why no check caught either

**Item 3 was closed backwards.** It reads "TL3330 is top-actuated and will not work; changed to
TL3342". TL3330 is the right-angle part and TL3342 is the top-actuated one. The swap replaced a
part that would have worked with one that cannot.

**Item 4 then analysed the part we did not fit.** Its 0.25 mm travel and ≤2.0 N actuation are
TL3330's published figures. So the mechanical track sized ribs, travel and shear margin against
TL3330 while the schematic and the BOM carried TL3342 — four rows apart in this same table, for
a day, with both tracks reporting "closed".

**Nothing geometric could have caught it.** `SW_SPST_TL3342.kicad_mod`'s F.Fab is symmetric in
both axes: a KiCad footprint does not model which way a switch actuates. `check_fit.py` tested
height under a magnet and position against an opening, and both passed, because an inward-facing
button is in exactly the right place and exactly the right height. **Actuation direction is
design data, not geometry, and this repository held it nowhere.**

### Measured state of the three controls

Board coordinates, x from the centre line, y up from the bottom edge. Board edge x = ±32.5,
y = 0. The enclosure's outer surface is **2.5 mm beyond the board edge in X** and **2.0 mm in Y**
(envelope X ±35.0, and board_y = enclosure_Y − 2).

| Part | Now | Actuator points | Reaches |
|---|---|---|---|
| S3 | (27.0, 22.0) rot 270 | board **−x — inward** | actuator tip at x 22.75, **9.75 mm short** of the edge |
| SW1 / SW2 | (27.5, 56.0) / (27.5, 40.0) rot 270 | nowhere — TL3342 actuates **up** | body ends 1.0 mm short of the edge |
| J3 | (0.0, 4.2) rot 0 | mouth toward −y | mouth at y **+0.525**, i.e. 0.5 mm **inside** the outline, 2.5 mm short of the enclosure face |

### Candidate replacements for SW1 / SW2, with verified KiCad land patterns

KiCad ships no TL3330 footprint, so using it means hand-authoring a land pattern from a drawing —
the one class of error `check_footprints.py` cannot catch, because it compares a footprint to a
symbol and not to a real part. These are side-actuated and already have library footprints:

| Part | Footprint | Size | Height | Note |
|---|---|---|---|---|
| **C&K KMS2xxGP** | `SW_SPST_CK_KMS2xxGP` | 4.2 × 2.8 mm | **1.42 mm** | **under the 2.0 mm magnet limit**, and has locating pegs |
| Omron B3U-3100P | `SW_SPST_B3U-3100P` | ~3.0 × 2.5 mm | ~1.7 mm | ground terminal |
| Alps SKRTLAE010 | `SW_Push_1P1T-MP_NO_Horizontal_Alps_SKRTLAE010` | ~4.5 × 3.4 mm | ~2.0 mm | |

**This is also the answer to §3's blocking magnet conflict.** At 1.42 mm the C&K part sits under a
magnet pocket within the 2.0 mm the pocket leaves, so SW1 and SW2 stop fighting the right-hand
magnet column instead of the column having to move. The slide switch S3 still has to be checked
against the magnet at (26, 12) on its own merits.

### What this document was missing

A part on a board edge has an **actuation axis** and a **reach**, and neither is in the footprint.
Both now live in `hardware/design/placement.py` as `EDGE_MOUNT`, checked by `check_fit.py`:

- which board edge the part serves,
- which way its actuator or mating face points, in board coordinates,
- how far that face must reach — past the board edge, and not past the enclosure's outer surface,
- that every **pad** stays inside the outline while the **body** overhangs.

Pads on the board and body off it are different constraints. Conflating them is what put a USB-C
mouth 0.5 mm inside the outline and called it correct.
