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
| Component side | one side only, **F.Cu, facing back into the cavity — away from the viewer** | See §6. The panel is on the *other* side of the board from the parts |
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
| 3 | SW1/SW2 actuation axis for a side-edge mount | schematic | **closed 2026-12-02** — SW1/SW2 are now **C&K KMS2xxGP**, side-actuated, `SW_SPST_CK_KMS2xxGP`. Actuator points board **+x**, reaches 0.35 mm past the outline. See §5 and §6 |
| 4 | Press force vs magnet shear | mechanical | **re-opened, now narrowed** — the earlier figures were TL3330's and the board carried TL3342. The board now carries KMS2xxGP, so **both** old analyses are void. Needs redoing against the KMS2xxGP's own force and travel. Blocks nothing in routing |
| 5 | IP54 cost of a second opened face | mechanical | **closed** — stated in PR #4: one silicone part and two sealing washers, ~11 s of a 179 s build |
| 6 | Magnet pull measured on a real door | mechanical | **open** — every holding figure here is still calculated |
| 7 | R26/R27 discharge resistor values | schematic | **open** — 1 kΩ placeholder pending a sizing against the DIS pin rating |
| 8 | TXB0104 auto-direction on SPI | schematic | **open** |
| 9 | S3 ON/OFF silkscreen direction | schematic + ID | **open — see §7.** The circuit is known; which end of the slider's travel makes it is not |
| 10 | ~CHG and ~PG never reach the MCU | schematic | **open — see §8.** Needs Ty's call before routing: it is two resistors and two of the last two GPIOs |
| 11 | Unplated locating pegs 0.175–0.194 mm from their own GND pads | fab | **open — see §9.** Two manufacturer land patterns against our 0.25 mm house rule |
| 12 | P1's battery legend and the `EN` label have nowhere to print | layout | **open — see §10.** Both need room found when the bottom strip is routed |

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

---

## 6. 2026-12-02 — which side of the board the panel is on

Ty asked: every part on this board is top-facing, so is the panel mounted on the back of the
board? Yes, and the design already depended on it in three places without ever writing it down.

**The board has a parts side and a panel side, and they are opposite faces.**

```
  front of product                                          back of product
  ───────────────────────────────────────────────────────────────────────────▶  +Z
   lens │ ET047TC1 panel │  PCB: B.Cu (bare)  ...  F.Cu (every part)  │ cavity │ back shell
                            ▲ panel lies on this face      ▲ parts stand up into the cavity
```

- **B.Cu faces the viewer** and carries no components. A 4.7" glass panel has to lie on something
  flat; a face with 170 parts on it is not flat.
- **F.Cu faces away from the viewer**, into the cavity, which is where the height is. The tallest
  parts (J3 at 3.26 mm, the module, the electrolytics) have somewhere to go.
- The panel's tail folds through the **FPC slot** (§1, 14 × 3 mm at Y 96–99) from the panel side
  to the parts side, to reach J1. That slot only makes sense with the panel on the far face —
  which is the first of the three places this was already assumed.

The other two are in `placement.py`'s `OPEN` list and both are consequences of this, not separate
problems:

- **LED light pipe** — the LEDs are on F.Cu, facing into the cavity. The window is on the front
  face. The pipe has to get round the board edge or through it.
- **LED window X** — the enclosure wants the window at X 0; the USB-C body owns the bottom centre
  of the board, so the LEDs are at x ±8 and the window has to move with them.

"Top-facing" in KiCad means F.Cu. It does not mean facing the user. On this product the user sees
the board's **bottom**, and sees nothing of it, because the panel covers it.

---

## 7. 2026-12-02 — the ship switch's ON end is not known, so the silkscreen no longer claims one

The board used to print `OFF` and `ON` at the two ends of S3. Those two labels were a guess and
they are now removed; `SHIP` stays.

**What is known.** The circuit, exactly: S3 pin 1 = VSYS, pin 2 = SYS_ON (common), pin 3 = GND.
The board is live when the common is on pin 1 and dead when it is on pin 3.

**What is not known.** Which end of the slider's 2.0 mm travel puts the common on pin 1. Nothing
in the schematic, the KiCad symbol or `SW_SPDT_CK_JS102011SAQN.kicad_mod` carries it — this is
the same class as §5's actuation direction: **a footprint does not model switch behaviour.** The
C&K JS drawing that would settle it notes only "C: Common Pin, Shown in Position B", and the
position letters are not defined on the page we can read (the datasheet is behind a 403 at
Littelfuse; the embedded viewer will not render at a legible zoom).

**Why it is not worth a guess.** A ship switch labelled backwards ships every unit in the wrong
state, or has the owner "switch it off" and flatten the cell. The silk costs nothing to add later
and the enclosure marking has not been cut yet.

**How to close it:** ohm out pins 1–2 against slider position on one sample at EVT bring-up, or
read the JS-series mechanical drawing. One minute of work, and it also settles the enclosure
marking, which needs the same fact.

---

## 8. 2026-12-02 — the charger's two status outputs do not reach the MCU

Found while checking R-17 against the netlist. The note at `sheet01_power.py:120` says the
BQ24040's CHG and PG outputs go into MCU GPIOs. They do not.

| Net | Nodes in `out/sage.net` | State |
|---|---|---|
| `CHG_PG` | IC2.5 (~PG, **open collector**), TP12 | **dead.** No MCU pin and **no pull-up** — an open-collector output that can only ever pull low, into a test point that floats |
| `CHG_STAT` | IC2.8 (~CHG, open collector), R19 → LED2, TP11 | **drives the LED, and stops there.** The MCU cannot read it |
| `ADC_BATT` | IC1.39 (IO1) + divider | **works.** The MCU can read cell voltage |

So firmware can infer *low battery* from the ADC and the user can see *charging* on the LED, but
nothing can distinguish **charging from charged**, and nothing can tell whether a source is
present at all. R-17 asks for all three.

**The pin budget is why this is a decision and not a fix.** The ESP32-S3-WROOM-1-**N16R8**'s
IO35/36/37 are wired to its own octal PSRAM (already noted at `sheet02_mcu.py:211`). The only two
free GPIOs on IC1 are **IO3 (pin 15)** and **IO46 (pin 16)** — and on the ESP32-S3 both of those
are **strapping pins**. They are the last two, and they are the awkward two.

| | Cost | Gets |
|---|---|---|
| **A. Wire both** — ~CHG → IO3, ~PG → IO46, 100 k pull-up each | 2 × 0402, **both remaining GPIOs**, and a strapping-pin level check at boot | R-17 in full |
| **B. Wire ~PG only** | 1 × 0402, one GPIO | Source present / absent. Charging vs charged still invisible |
| **C. Pull-up on CHG_PG, no MCU pin** | 1 × 0402, no GPIO | TP12 reads a real level on the bench instead of floating. Firmware learns nothing |
| **D. Leave it** | nothing | TP12 stays a floating probe pad. R-17 partly unmet |

**Recommendation: A**, with the boot levels checked against the ESP32-S3 strapping table before
committing. ~CHG and ~PG are both inactive-high through their pull-ups, so the strap levels differ
with USB plugged or not, and that has to be deliberate rather than discovered at bring-up. If the
strapping check rules out IO46, fall back to **B** on IO3.

**This is not recorded here as done.** It is a functional change to the schematic and it spends
the last two GPIOs on the part, so it is Ty's call. It needs making **before routing**: adding two
resistors to a routed board is a respin.

---

## 9. 2026-12-02 — two land patterns put unplated pegs inside our house hole clearance

Eight DRC errors, all one class, both from manufacturer-recommended land patterns:

| Part | Pads | Measured | House rule |
|---|---|---|---|
| **J3** GCT USB4105 | A1/B12/A12/B1 (GND) vs its own ⌀0.65 NPTH | **0.1944 mm** | 0.25 mm |
| **SW1/SW2** C&K KMS2xxGP | pad 2 (GND) vs its own ⌀0.90 NPTH locating pegs | **0.1750 mm** | 0.25 mm |

Both are the part's own holes against the part's own pads, so neither can be fixed by moving
anything. The choices are the same for both: ask the fab to accept it, change the receptacle and
the switch, or accept it for EVT and revisit at DVT. A 0.175 mm annular gap to an **unplated**
hole is routine at JLCPCB and PCBWay; our 0.25 mm rule was written for plated holes.

This class was invisible until this PR: `check_footprints.py` compared pads to pads and never
looked at unplated holes. It does now (check 1b), which is how the KMS2xxGP's pegs were found the
same hour the part was chosen rather than after routing.


---

## 10. 2026-12-02 — the battery marking named nothing, and now names nothing on purpose

P1 is a **three**-pad connector and its pads run along **X**, all at y 25.0:

| Pad | Board x | Net |
|---|---|---|
| 1 | **−1.0** | VBATT_CELL (+) |
| 2 | **2.0** | BATT_TS (thermistor) |
| 3 | **5.0** | GND (−) |

The silkscreen carried a `+` at (8.5, 27.0) and a `−` at (8.5, 23.0): two marks stacked
**vertically**, both clear of all three pads, on a connector whose pads run horizontally. They
marked nothing. And the pad somebody would actually get wrong — the **thermistor in the middle**,
between the two a 2-wire cell would be soldered to — was not marked at all.

Both are removed. Nothing replaces them yet, and that is deliberate: above the pads is inside the
battery pocket, and below them the bottom strip is the densest part of the board, with nothing
clear within **15 mm** of the `+` pad. A `+` printed 10 mm away names the part next to it — the
same failure the old marking already had, and worse for being believable. The back silkscreen is
empty but useless here: `B.SilkS` renders mirrored, so `+ T -` laid out left-to-right in board x
reads `- T +` from the back, which is how a cell gets soldered in reverse.

**To close:** find the room when the bottom strip is laid out for routing, and print one label per
pad directly beneath the pad it names. Until then the pad order lives in the design table and on
`F.Fab`, which the assembly drawing reads.

### `EN` is not printed either, for the same reason

`EN` was at (−19.5, 10.0), then at (−25.5, 13.5) — and the second of those is **inside S1's
5.1 × 5.1 body**. Ink under a switch. The 3D render showed it; no check did, because every check
looked at pads, and a label beside a pad can still be under the part that owns it. With part
bodies and the board's chamfers both honoured, the nearest clear spot is **7.5 mm inboard**, where
it reads as some other part's label.

`BOOT` alone still works — a tech sees BOOT by the upper switch, so the lower one is EN. Weaker
than two labels, and better than one label in the wrong place.

### How it stayed invisible

The placer moved labels off copper and said nothing when it moved them **far**. Five were drifting
— `SHIP` by 8.5 mm from its own switch, `BOOT` by 5.5 mm, `UART` by 2.5 mm — and the only report
fired when the search *failed*, never when it succeeded badly. It now names any label it moves more
than 2 mm as well as any it cannot place, and every position in the `SILK` table is now the final
position, nudged by nothing. That is what made the P1 defect visible: the `+` had been moving for
two revisions.


### Two gaps in the placer, closed

Both were the same shape as the defects in §5 and §9 — a test that looked at the easy thing:

1. **It did not know about part bodies.** `clear_of_pads` checked pads. `EN` sat inside S1's
   courtyard and passed. It now rejects any label overlapping an `F.CrtYd` box, with no margin:
   touching a courtyard edge is fine, overlapping it is a label nobody will ever read.
2. **It treated the board as a rectangle.** `abs(cx) + w/2 > BOARD_W/2 - EDGE` ignores the four
   corner chamfers — the *exact* approximation that put two parts over a corner earlier in this
   project. The only spot it could find for `EN` was (−28.5, 5.5), which is **0.5 mm outside the
   bottom-left chamfer**, and it would have printed there and said nothing. It now tests the label
   box plus its edge clearance against `outline_poly()`, the boss holes and the FPC slot.
