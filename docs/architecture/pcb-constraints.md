# PCB constraints from the enclosure

Where the mechanical and PCB tracks meet. Agreed 2026-12-01 between the stack-up
(`stack-up.md`), the enclosure work (PR #4) and the schematic redraw
(`schematic-redraw-plan.md`). **Changing anything here changes the other track**, so it changes
here first.

Coordinates are enclosure coordinates: origin at the bottom-left of the front face, X across
(±35.0), Y up (0 at the bottom edge, 122.0 at the top), Z into the device from the front face.

**X flips on the board.** KiCad shows the parts side, and the parts face the back (§6), so the board
goes in turned over: **enclosure X = −board x**, and board y = enclosure Y − 2. Left and right in
this document mean seen from the front, unless it says "board". See §11.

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
| J1 position | **Y ≈ 100**, just above the FPC slot. **X not settled, §12** | |
| IC1 position | **top of the board**, antenna end flush with the top edge, centred in X | See §3 |

## 2. Fixed part positions

All openings are on the **bottom edge** and the **left side edge**, seen from the front. The front
face carries only the LED; the right side and the back are unbroken. (Moved from the right on
2026-12-22, §11.)

| Part | Position | Note |
|---|---|---|
| **J3 USB-C** | bottom edge, centred on X | Cable hangs straight down on a fridge; the foot has a channel under it |
| **SW1 / SW2 buttons** | **left side edge** (board +x), pressed toward the middle, centres at Y 42 and Y 58 | Actuator centreline Z ≈ −4.6 from the front face, i.e. behind the panel plane on the component side |
| **S3 ship-mode slide switch** | **left side edge** (board +x), Y 24 | |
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
| 10 | ~CHG and ~PG never reach the MCU | schematic | **closed 2026-12-02 (Ty: option A).** Wired to IO3 and IO46. **One** resistor, not two — the datasheet check changed the design. See §8 |
| 11 | Unplated locating pegs 0.175–0.194 mm from their own GND pads | fab | **accepted for EVT 2026-12-02 (Ty).** Both are the parts' own land patterns. **Revisit at DVT.** Enforced, not just written down: `tools/check_drc.py`. See §9 |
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

## 8. 2026-12-02 — the charger's two status outputs now reach the MCU, on one resistor

**Was:** the note at `sheet01_power.py:120` said the BQ24040's CHG and PG outputs go into MCU
GPIOs. They did not. `CHG_PG` reached IC2.5 and TP12 and nothing else — an open-collector output
with **no pull-up**, so the test point could only float or sit low. `CHG_STAT` drove LED2 through
R19 and reached no MCU pin. Only `ADC_BATT` got to the MCU, so firmware could infer *low battery*
and nothing else. R-17 asks for charging, charged and low battery.

**Ty chose option A** (wire both). The datasheet check that option A was conditional on then
changed what option A is: **one resistor, not two, and the assignment is not arbitrary.**

### Why IO46 must NOT get an external pull-up

The module is an ESP32-S3-WROOM-1-**N16R8**, so IO35/36/37 are its own octal PSRAM
(`sheet02_mcu.py:211`) and the only free GPIOs are **IO3 (pin 15)** and **IO46 (pin 16)** — both
strapping pins. ESP32-S3 datasheet v2.2:

| | Straps | Default | Source |
|---|---|---|---|
| **GPIO46** | **chip boot mode**, and ROM message printing | weak pull-**down**, bit 0 | §3, Table 3-1 |
| **GPIO3** | JTAG signal source | **floating — no internal pull resistor at all** | §3, Table 3-1, §3.4 |

Table 3-3 is the one that matters:

| Boot mode | GPIO0 | GPIO46 |
|---|---|---|
| SPI boot | 1 | **any value** |
| Joint download boot | 0 | **0** |

Joint download boot — UART and USB download, i.e. **how the board gets flashed** — requires
GPIO46 **low**. A 100 kΩ pull-up would hold it high whenever ~PG is released, so pressing BOOT
would no longer put the chip in download mode. The original recommendation would have made
flashing depend on the charger seeing a source.

So `CHG_PG` goes to IO46 with **no external resistor**. GPIO46 sits on its internal weak
pull-down at reset exactly as it does today, boot mode is untouched, and **firmware enables the
internal pull-up after boot** to read ~PG. (~PG also pulls low whenever USB is present, which is
the only time anyone is flashing.)

### Why IO3 gets the resistor

Table 3-5: GPIO3 is **Ignored** while `EFUSE_STRAP_JTAG_SEL` is 0, and §3 states *"The default
values of all the above eFuse parameters are 0"*. So a pull-up there cannot change boot
behaviour. And §3.4 says GPIO3 *"does not have any internal pull resistors and the strapping value
must be controlled by the external circuit that cannot be in a high impedance state"* — so the
resistor does two jobs: it makes ~CHG readable, and it stops the one strapping pin with no
internal pull from floating at reset.

**R41, 10 kΩ, CHG_STAT → 3V3**, on sheet 01 beside IC2 where the rest of that node already is.
It is on the **same rail as LED2's anode**, so when ~CHG is released there is 0 V across the LED
branch — no faint glow — and it costs 33 µA only while charging.

### What firmware now has

| State | ~PG (IO46) | ~CHG (IO3) |
|---|---|---|
| No source | 1 | 1 |
| Charging | 0 | 0 |
| Charge complete | 0 | 1 |

Plus cell voltage on `ADC_BATT`. That is R-17 in full. **TP27 and TP28 went with it**: they were
on the two spare nets, which are now `CHG_STAT` and `CHG_PG`, already probed by TP11 and TP12.
Test points 39 → 37.

### The one thing this costs

**Both spare GPIOs are gone.** Any future signal needs a pin freed somewhere else, and the 3V3
hand-via budget is now used up exactly — R41's pad made it 4 of 4, so the next 3V3 pad that
cannot take an automatic via will stop the build.

---

## 9. 2026-12-02 — two land patterns put unplated pegs inside our house hole clearance

Eight DRC errors, all one class, both from manufacturer-recommended land patterns:

| Part | Pads | Measured | House rule |
|---|---|---|---|
| **J3** GCT USB4105 | A1/B12/A12/B1 (GND) vs its own ⌀0.65 NPTH | **0.1944 mm** | 0.25 mm |
| **SW1/SW2** C&K KMS2xxGP | pad 2 (GND) vs its own ⌀0.90 NPTH locating pegs | **0.1750 mm** | 0.25 mm |

Both are the part's own holes against the part's own pads, so neither can be fixed by moving
anything. A 0.175 mm annular gap to an **unplated** hole is routine at JLCPCB and PCBWay; our
0.25 mm rule was written for *plated* holes.

**Accepted for EVT, 2026-12-02 (Ty). Revisit at DVT**, either by confirming with the chosen fab
or by changing the parts — and changing either one moves an enclosure opening, so that is not
only an electrical decision.

This class was invisible until this PR: `check_footprints.py` compared pads to pads and never
looked at unplated holes. It does now (check 1b), which is how the KMS2xxGP's pegs were found the
same hour the part was chosen rather than after routing.

### Accepting it made DRC a gate for the first time

Until this point **nothing failed the build on DRC.** CI ran `kicad-cli pcb drc`, printed a table
into the job summary and carried on. That was survivable while the errors were four and temporary
and everyone knew what they were. It stops being survivable the moment they are *accepted*: eight
permanent errors are eight places for a ninth to hide.

So the acceptance is written as **data** in `tools/check_drc.py`, and everything else fails:

- **Errors match on type, part and count, exactly.** A *fifth* `hole_clearance` on J3 fails, even
  though four are accepted — a new one of a known kind is still a new one.
- **Warnings match on type only.** `lib_footprint_mismatch` tracks the footprint count and
  `via_dangling` tracks the via count, so exact numbers would cry wolf on every commit. A new
  *kind* of warning still fails.
- **A stale acceptance fails.** An entry matching nothing means the board moved and the reason
  written there now describes something that is not on it — which is exactly how `VIA_BY_HAND`
  stopped describing the board, and how item 3 came to be closed backwards.

The guard was proved to fire before being trusted, on all four paths: a new error type, a fifth
J3 violation, a removed SW2 violation, and a new warning type. Each one exits non-zero.

**The count is still a floor.** The board has no poured copper, so clearance violations cannot
appear where there is nothing to violate. These acceptances get re-read after routing.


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

---

## 11. 2026-12-22 — the openings were on the wrong side of the product

§2 asked for the controls on the right side edge, in coordinates seen from the front. §6 says the
parts face the back. The layout put SW1, SW2 and S3 at board x +30.7, +30.7 and +30.5, which is the
right-hand edge **as KiCad draws it**. Turned over to go into the case, that is the left. The
enclosure had its openings on the right, so none of the three could be reached.

It was found by putting the real board inside the real enclosure for the website's 3D model.
`check_fit.py` passed throughout, because its table of openings was in board coordinates and
nothing converted one to the other.

**Fix (Ty): move the openings, not the parts.** The front shell and the silicone strip are mirrored;
the status light stays at (−26, 2.1). Volume and face count of the shell are unchanged in all three
exports. The board is untouched. `check_fit.py` now turns the board over and reads the openings out
of the enclosure STEP, and it fails on the old one. It also runs in CI now.

What else the flip touches:

| Item | Effect |
|---|---|
| Magnets, battery pocket, boss holes, steel plate, back plate, gasket, foot | None, they are the same left and right |
| USB-C, radio module | None, on the centre line |
| J1 and the FPC slot, board x −20.5 | They sit at **+20.5** seen from the front. The enclosure model folds the tail through a slot at X 0, and the tail is too short to reach sideways. **Blocks routing, see §12** |
| Keying chamfer (6 mm, board top right) | Lands top **left**. The enclosure model has nothing that uses it yet |
| LED1 status, LED2 charge, board x −8 / +8 | They swap sides: status at +8, charge at −8. The window is at −26, so the light pipe is **still open** |

---

## 12. 2026-12-22 — the display ribbon has no length to spare, so J1 must be in line with it

**Do not route the display side until this is closed.** J1 and its slot are at board x −20.5, which is
20.5 mm right of centre seen from the front. The enclosure model brings the tail up the middle. Neither
came from the panel: J1's x was chosen for room on the board, and the model's was a placeholder.

**The tail cannot make up the difference.** Estimated path to J1 where it is now, at Y 101.5:

| Stretch | mm |
|---|---:|
| Down from the glass (Y 4.3) to the turn (Y 1.6) | 2.7 |
| Around the turn | ~1.0 |
| Up behind the display to Y 101.5 | 99.9 |
| Through the board | ~1.5 |
| **Used, of ~106** | **~105** |

A flat ribbon only moves sideways by folding twice at 45°, and every millimetre sideways comes off the
height. Shifting 20.5 mm would bring J1 down to about Y 82, over the battery. Even if the ~106 mm is
measured 6 mm short, that only reaches Y 88. So **J1's x must equal the tail's exit x**, to within a
millimetre or so.

**Every exit position has a layout, but they are different layouts.** From courtyard widths (module
18.6 mm, J1 12.4 mm), not from a trial placement:

| Tail exit, seen from the front | What moves |
|---|---|
| 15.5 to 25.8 mm right of centre | Only J1 and the slot slide to match. Today's 20.5 is right only if the tail is really there |
| 15.5 to 25.8 mm left of centre | J1 and the slot swap sides with U1 and its rail parts |
| Within 15.5 mm of centre, **including dead centre** | The radio module blocks J1. It moves sideways, by up to 18 mm. The steel stays 18 mm and the magnets 20 mm below the antenna. U1 and the rail parts move too |

**What closes it: three facts from the panel's mechanical drawing, or a ruler on a real panel.**

1. The tail's centre, left or right of the glass centre, seen from the front.
2. The distance from the edge of the glass to the middle of the connector along the tail.
3. Which face the connector is on. The tail goes through the slot and lies on the parts side, so the
   connector must be on the face that is **toward the glass** once the tail is folded behind it. If it
   is on the other face, the slot idea does not work and the tail needs another fold.

The thermistor and capacitors partway along the tail also need a clear spot behind the display.

The datasheet is E Ink Confidential, so keep the drawing out of this repo and record only where J1 goes.
Checked on 2026-12-22 and not found: this repo, and the one reseller page that could be read.
