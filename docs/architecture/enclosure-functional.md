# Enclosure — functional model (stage 2)

Status: **functional model, 2026-12-01; side controls moved to the left edge 2026-12-22 (§7).** Supersedes the geometry in
[`enclosure-concept.md`](enclosure-concept.md), which remains the record of the form study.

CAD: `mechanical/export/karti-frame-enclosure-assembly.step` (assembly and mechanical datum),
`…-MOULD-NO-DRAFT.step`, `…-PRINT.{step,3mf}`. Renders in [`mechanical/render/`](../../mechanical/render/).

Measured mass, from the model: **frame 116.9 g** (104.9 g modelled + 12 g estimated PCB components),
**foot 118.3 g**. The 120 g used in the stack-up and in the stage-1 foot calculation was right.

---

## 1. The stack-up, line by line

`stack-up.md` §3 budgets to 9.282 mm and names 10.5 mm as the landing point, leaving 1.218 mm to spend
"on a thicker lens and deeper corner crush". Here is where it actually went.

> **2026-12-22: now 11.3 mm (Ty).** 0.8 mm was added between the display and the board, nowhere else, so the
> table below is the old 10.500 plus 0.800 on one line. Everything behind the display moved back by 0.8 mm
> unchanged: the cavity, magnets, wall openings, back plate and foot. See §12.

| Item | `stack-up.md` | This model | Δ | Why |
|---|---:|---:|---:|---|
| **Front bezel wall** | — | **1.000** | **+1.000** | New item. The stack-up had no front wall at all |
| Cover lens | 1.000 | **1.200** | +0.200 | Spent as the stack-up intended |
| Bond / OCA | 0.200 | 0.200 | — | |
| Panel module | 0.682 | 0.682 | — | |
| Panel support pad | 0.500 | **1.300** | +0.800 | Clears the capacitors on the display's ribbon |
| PCB | 1.000 | 1.000 | — | |
| **Component cavity** | 4.300 | **4.918** | +0.618 | The 0.600 tolerance line now lives inside this number |
| Back wall | 1.000 | 1.000 | — | |
| Tolerance / assembly | 0.600 | *(inside cavity)* | −0.600 | |
| **Total** | **9.282** | **11.300** | | |
| Left to the 12.7 limit | 3.418 | 1.400 | | |

**Nothing was taken from the lens or from the tolerance stack.** The lens got *thicker*. The 1.218 mm of
spare went to the front bezel wall (1.000) and the lens (0.200), and the cavity's apparent growth is the
0.600 tolerance allowance being folded into one number rather than carried separately. Usable component
height is therefore **4.318 mm**, not 4.918.

> **Correction to an earlier figure.** I told the PCB track the cavity was 5.918 mm and that components
> under the magnets could be 3.1 mm. That was computed for a *flush* lens — the lens sitting proud in a
> rebate with no bezel wall over it. That construction does not close: the bezel cannot be simultaneously
> thin enough to let the lens sit flush and thick enough to support it. The lens is now **recessed 1.0 mm
> behind the bezel**, which is both simpler to seal and the correct look for a picture mat.
> **The real numbers are cavity 4.918 mm and ≤ 2.1 mm under the magnet columns** — i.e. essentially the
> 2.0 mm the stack-up already specified. Use 2.0 mm.

Why a front wall at all: the panel+lens laminate has to bond to something, that bond is the front IP54
seal, and the aperture edge is what hides the panel's active-area boundary. A flush lens would make the
lens itself the outer surface of the product, with no bezel to form the mat.

## 2. Verification 1 — can the board reach 118 mm?

**Yes, but only if it widens from 60 mm to 65 mm.** That is the finding; the height alone is not the
problem.

Measured from `hardware/EPD-Magnet.kicad_pcb` (read only — no hardware file was modified):

| | |
|---|---:|
| Board outline today | 60.0 × 126.0 mm |
| Footprints | 111, all on one side; 77 inside the outline, **34 outside it** (import artefacts, change #6) |
| Courtyard area, all 111 | 2 013 mm² |
| New from the PCB track (NAND 8×6, BQ24040 −, ~28 test pads, 12 × 0603 jumpers) | **+194 mm²** |
| **Total courtyard demand** | **2 207 mm²** |

Usable copper area is gross area minus the battery pocket:

| Outline | Gross | − pocket 42 × 62 | Usable | Courtyard density |
|---|---:|---:|---:|---:|
| 60 × 126 | 7 560 | 2 604 | 4 956 | 44.5 % |
| 60 × 118 | 7 080 | 2 604 | 4 476 | **49.3 %** |
| **65 × 118** (with corner chamfers and the FPC slot) | 7 670 | 2 604 + 264 | **4 802** | **46.0 %** |

49.3 % courtyard density on a **single-sided** placement is not realistic — normally you would use both
sides to get there, and this board cannot. The length also does not close end to end: the battery pocket
(62 mm) plus the ESP32-S3 module (28 mm courtyard) plus the dense power cluster (~30 mm at full width)
is 120 mm in a 118 mm board, because a 42 mm pocket in a 60 mm board leaves only a 9 mm strip either
side — too narrow to put anything in.

At **65 mm wide** the strips either side of the pocket become 11.5 mm, which absorbs the power cluster,
and density drops to 46 %. `stack-up.md` §7 already permits up to 66.6 mm; 65 mm leaves 1.3 mm per side
for the locating ribs. **The envelope does not have to grow to 130 mm.**

What the board must accept in exchange: 10 mm 45° chamfers on all four corners (for the corner crush
zone, §5), a 9 × 3 mm FPC pass-through slot at X −23.7, Y 101.8–104.8, two ⌀5.2 mm boss clearance holes at
(±20, 2.1), and J3 on the bottom edge.

## 3. Verification 2 — can 8 magnets be placed?

**Yes. All eight fit, with the closest ferrous item 18.0 mm from the antenna against a 15 mm
requirement.** No magnet has to be dropped. See
[`functional-06-magnet-antenna-keepout.png`](../../mechanical/render/functional-06-magnet-antenna-keepout.png).

Layout: 8 × ⌀10 × 2.0 N52, two columns of four, at **X ±26.0, Y 14 / 39 / 64 / 89**. The columns occupy
X 21.0–31.0 on each side. Steel yoke / stiffener plate: 62 × 88 × 0.5, **Y 8–96**.

| Ferrous or magnetic item | Distance to the antenna region | |
|---|---:|---|
| magnets at Y 89 (nearest pair) | 25.2 mm | OK |
| magnets at Y 64 | 47.8 mm | OK |
| magnets at Y 39 / 14 | 71.9 / 96.4 mm | OK |
| **steel yoke plate, top edge Y 96** | **18.0 mm** | **OK — this is the binding one** |
| magnetic foot riser (on the stand), top at frame Y 78 | 36 mm | OK |

The conflict the PCB track described is real **if the antenna sits level with the magnet band**: with
columns starting at X 21.0 and a 15 mm keep-out, the antenna would be forced to |X| ≤ 6.0 mm — the middle
of the board, the worst place for a PCB antenna. The resolution is that **the module goes at the top of
the board, above the magnet band, not between the columns**: ESP32-S3-WROOM-1 centred in X with its
antenna end flush with the board's top edge, antenna region X ±9, Y 114–120.

This is what moved the magnet rows from Y 14/41/68/95 to **14/39/64/89** and the yoke's top edge from
Y 101 to Y 96. At the old positions the yoke was 13.0 mm from the antenna and would have failed.

### Keeping the 18 mm in proportion

The 18 mm figure is about the steel *we control*, and it should not be read as "the radio is fine". The
product mounts flat on a steel door, so in normal use there is a large steel plane **about 5.7 mm behind
the antenna** — the PCB back face at Z −4.582, then 5.9 mm of cavity and back wall to the outer face,
then the door. That dominates anything the yoke does at 18 mm.

Moving the module was still the right call: the alternative genuinely failed the 15 mm rule, and it buys
back the one variable we own. But **the mechanical levers are now exhausted** — the PCB is already as far
forward as the panel stack allows, so 5.7 mm is the most antenna-to-door distance this envelope can give.
If setup over Wi-Fi is marginal at EVT, the fixes are antenna orientation, a different antenna, or
accepting reduced range on steel. Not magnet placement.

Two things mechanical design can still do, and both are in the model: the rating label sits at Y 48–72,
well clear of the antenna (a metallised label there would be worse than the yoke), and the back wall over
the antenna is plain 1.0 mm plastic with no rib, boss or paint. `environment.md` already calls for RSSI
on steel versus free air — that measurement should not be crowded out by the drop and slam fixtures.

### Constraints this puts on the PCB

1. Under the magnet columns (X 21.0–31.0 both sides, Y 9–94): **no component taller than 2.0 mm.**
   0603 jumpers (~0.55 mm) and test pads are ideal there and do **not** conflict — the competition is for
   area, not height.
2. **L1 and L2 (WE-LQS 4018) must stay out of the magnet columns.** N52 next to a power inductor biases
   the core and eats usable flux swing; these two are the TPS65185's boost and inverter, and if they
   saturate the panel rails collapse. The same applies to **any ferrite bead** added for the EVT
   filtering provisions, and to any other ferrite-cored part.
3. ESP32-S3 module at the top, antenna at the board's top edge, centred in X.
4. J1 (panel FPC) at X −23.6, Y 94, just **below** the FPC pass-through slot (`pcb-constraints.md` §12).

## 4. What carries the panel flat

E Ink require two things: a transparent protective plate, **and** a mounting structure that applies no
uneven or twisting stress. The second is the one that is easy to skip, so here it is explicitly.

**The flat datum is the steel yoke plate, not the moulded front shell.** A 70 × 122 injection-moulded
part with a 1.0–1.2 mm wall will warp 0.3–0.5 mm over its length; that is normal and not worth fighting.
A moulded surface is not a flatness datum and the front shell is not treated as one.

The load path is:

```
stamped steel yoke plate (0.5 mm, flat to ~0.1 mm)   <- the datum
   ^ held flat by 8 magnets pulling it onto the back plate's pocket bosses
PCB, resting on the yoke
   ^
PORON pad, 1.3 mm, over the panel area, cut away over the display's tail and its capacitors
   ^
panel, bearing on the pad over its full area
   ^
cover lens, bonded to the panel (laminate)
   ^
front shell bezel — bonded to the laminate at its PERIMETER ONLY
```

Three things follow, and each is a deliberate feature:

- **No rib, boss or pad touches the panel anywhere except through the continuous PORON layer.** There are
  no discrete supports behind the glass. That is what "no uneven stress" means in practice.
- **The laminate bonds to the shell only around its perimeter**, with a compliant acrylic bead. The
  shell's warp is taken up by the bead, not transferred as a bending moment into the glass. The bead is
  also the front IP54 seal, so it earns its place twice.
- **One part does three jobs** — the yoke plate is the magnet keeper, the flatness datum and the drop
  stiffener. It had to exist for the magnets anyway.

Residual risk, stated plainly: the PCB sits between the yoke and the pad, and a PCB is not flat either
(±0.5 mm bow over 118 mm is within IPC). The PORON absorbs it. If drop testing shows the panel cracking
anyway, the next move is Option C from `stack-up.md` — a structural tray — which is still the named
fallback.

## 5. Drop strategy — 1.8 m onto tile (R-33)

At the modelled 117 g, 1.83 m gives 5.99 m/s and **2.10 J**. Peak force is set entirely by how far the
impact is allowed to travel:

| Case | Crush available | Peak force |
|---|---:|---:|
| Corner | ~7.0 mm | **300 N** |
| End edge | 3.0 mm | 699 N |
| Side edge | 2.5 mm | 839 N |
| Flat face | 1.5 mm | 1 399 N |

### Features that exist only for the drop

| Feature | What it does |
|---|---|
| Lens + panel laminate (1.2 mm PMMA, 0.2 mm OCA) | PMMA carries the tension, glass stays in compression. A bare 0.682 mm panel in bending is the failure mode E Ink warns about |
| 1.3 mm PORON pad over the panel area, cut away over the display's tail | Spreads face-drop load instead of concentrating it on ribs |
| Perimeter-only compliant bond | Keeps shell warp and impact ring-down out of the glass |
| **10 mm 45° corner chamfers on the PCB**, 10 mm corner radii on the yoke | Clears the corners so nothing hard sits inside the crush zone |
| **0.8 mm sacrificial diagonal crush ribs**, one per cavity corner | Buckle progressively instead of transmitting the hit |
| **No boss or stiff feature within 24 mm of any corner** | The screw bosses sit at (±20, 2.1), inboard and low |
| Bottom-wall ribs either side of the USB-C opening | The bottom wall is the weakest section and carries the port. Only 0.5 mm tall beside the board since §13, so they do less |
| 6 snap hooks (reshaped 2026-12-22, §13) + ~96 N of magnet-to-yoke clamping (calculated) | Keeps the halves from gapping on impact, so the stack stays preloaded |

The side-edge case is the weakest at 2.5 mm, which is the direct cost of widening the board to 65 mm.
That is an accepted trade: side-edge drops load the PCB edge and the wall, not the glass, and the board
width is what makes 118 mm reachable at all.

### What I expect to fail first

1. **A bottom-corner drop.** The USB-C opening removes 9 × 3.2 mm from the bottom wall exactly where the
   corner crush zone wants continuity. I expect the first crack to start at the opening's corner and run
   outward. This is the test to run first, and the reason the bottom-wall ribs are there.
2. **Lens debond at a corner.** The acrylic bead peels before the glass breaks. The panel survives but
   rattles and IP54 is gone — a warranty failure rather than a dead unit.
3. **Back-face drop onto a magnet pocket boss.** Each boss is a local stiff point that transmits straight
   through the yoke into the PCB. This is the real reason for the ≤ 2.0 mm component rule under the
   columns, beyond simple clearance.
4. **Least likely: the glass itself**, because of the laminate and the full-area pad. If it does break,
   the laminate should hold the fragments.

None of this is tested. These are predictions from the geometry and the energy, and the ranking is the
useful part — it says which test to run first.

## 6. IP54 — and it got more expensive

**Stating this plainly because stage 1 claimed the opposite.** Stage 1 argued that putting every opening
on one face was "the cheapest IP54 story: one sealed face instead of three". That sentence no longer
holds. Moving the controls to a side edge (§7) means **two faces and three moving-part
penetrations** where there were none. It is still the right call against a 129.7 mm envelope, but it is a
real regression and it costs parts and assembly time.

Target: IP5X (dust protected) + IPX4 (splashing water from any direction).

| Penetration | Seal | Parts |
|---|---|---|
| Lens perimeter (front) | Continuous acrylic bond bead, laminate to bezel back face | 0 (adhesive) |
| LED light pipe, (−26, 2.1) | Clear PC pin with a ⌀2.5 flange, bonded behind the bezel | 1 |
| USB-C, bottom edge | Sealed (IPX7-class) receptacle + die-cut foam collar around the opening | 1 |
| 2 buttons + ship switch, left edge | **One** silicone strip, perimeter flange trapped at the parting land | 1 |
| Back plate seam | Die-cut closed-cell foam gasket, 1.2 × 0.6 compressed to ~0.4, on the 1.2 mm land | 1 |
| 2 × M2 service screws | Counterbored in the back face; needs bonded sealing washers | 2 washers |

Cost of the regression versus stage 1: **one silicone part and two sealing washers that did not exist,
and three moving penetrations to validate.** Assembly cost of sealing is ~11 s of the 179 s build.

Two changes remove most of it, both in the DFA list:
- **Merge the perimeter gasket and the side actuator into one moulded silicone part.** Saves a part and
  ~5 s, and — more importantly — lets the three side openings run down to the parting line so they are
  formed by the two tool halves meeting, with **no side-action slide in the front-shell tool.**
- **Delete the two screws** (the snaps plus magnet clamping already retain the plate). That deletes two
  holes to seal and the washers with them.

Not yet answered: IPX4 is splashing, not immersion, and the bottom-edge USB-C faces down, which helps.
A spray test is the only way to know, and it belongs at DVT.

## 7. Controls moved to the side edge — and why

> **2026-12-22: they are on the left edge, seen from the front, not the right.** The board goes in
> with its parts facing the back, so its right-hand edge ends up on the left. The openings and the
> silicone strip were mirrored to match
> ([render](../../mechanical/render/functional-07-controls-left.png), [why](pcb-constraints.md)). Renders 01 to 06 show the old side.

Stage 1 put two ⌀5 buttons and the LED on the front face at Y 8.6. **That is geometrically impossible.**
The panel module occupies Y 4.30–119.50 across X ±31.05; the front face is panel-free only below
Y 4.30 (a 4.30 mm strip) and outside |X| 31.05 (3.95 mm strips). Those buttons sat squarely behind the
glass. Keeping front-face buttons needs the panel's bottom edge at Y ≥ 12, which means a **129.7 mm
envelope and a 21.6 mm bottom bezel** — the 130 mm fallback.

Taking 122 mm instead:

| Control | Position | Notes |
|---|---|---|
| Button 1 | left edge, Y 42 | 9.0 × 3.4 opening, actuator centreline Z −4.6 |
| Button 2 | left edge, Y 58 | |
| Ship-mode switch | left edge, Y 24 | 6.0 × 2.4 |
| USB-C | bottom edge, centred | 9.0 × 3.2, J3 at the board's bottom edge |
| Status LED | **front face (0 → −26, 2.1)** | ⌀1.6 in the 4.30 mm panel-free strip — the LED does fit |
| Wordmark | front, bottom bezel | 0.25 mm deboss, no penetration, so it can sit over the panel |

The front face is now completely clean, which is a better picture frame than stage 1 was.

**Switch parts:** all three side controls need **side-actuated (right-angle)** tact switches. TL3342 is
right-angle and suits; **TL3330 is top-actuated and does not** — SW1/SW2 need to change part, or the
silicone needs a 90° cam, which is worse. Flagged to the PCB track.

### Press force and the magnets

A side-pressed button loads the magnets in **shear**, which is their weak direction. Worth noting that
this is not specific to side buttons: *any* control not on the front face does the same, and a
bottom-edge button would be no better. The front face is unavailable, so the answer is margin, not
geometry.

| | |
|---|---:|
| Magnet normal force, 8 × ⌀10 × 2 N52 with yokes (`stack-up.md`, calculated) | 45 N |
| Shear capacity at μ ≈ 0.3 through the 0.6 mm back wall | **13.5 N** |
| Switch, TL3342 at 160 gf | 1.57 N |
| Silicone actuator web, design budget | 0.50 N |
| Demand: frame weight 1.15 N + press 2.07 N | **3.22 N** |
| Margin | **4.2×** |

**TL3342 suits.** Its 160 gf is 1.57 N, and the part is already on the board for S1/S2, so this costs no
new part number. The silicone diaphragm adds to it, which is the thing worth being careful about: at
1.57 N the switch leaves only 0.43 N before my original "≤ 2.0 N" round number breaks. That number was
mine, not a requirement — what the design actually has to satisfy is the shear margin, and 2.07 N gives
4.2× against 4.3× at 2.0 N. **The budget is therefore ≤ 2.1 N total press force, of which the silicone
contributes ≤ 0.5 N.**

Design requirements that follow, and they are requirements, not preferences:
- Switch actuation force **≤ 1.6 N**, travel ≥ 0.25 mm, snap ratio ≥ 40 % so the user feels the click
  early and stops pushing.
- Silicone actuator web **≤ 0.5 N** — a 0.4–0.5 mm annular diaphragm, 1.5 mm wide, around each pad. A
  thicker web is the easy way to blow the budget.
- The silicone pad **bottoms on a rib at 0.5 mm of travel**, so any over-push goes into the shell
  structure rather than further into the switch.

Every number in that table is calculated and leans the same way, like the rest of the magnet chain.
**Measure press-induced slip on the same bench fixture as the magnet pull** — one afternoon, and it
settles both.

## 8. Magnetic foot

Reclined **20°, not 15°**, and that is the whole change. Stage 1's forward tipping margin was 18.4°
against R-32's 15° — 3.4°, which does not survive a mass error.

| | 15° (stage 1) | **20° (this model)** | R-32 |
|---|---:|---:|---:|
| Forward (onto its face) | 18.4° | **23.1°** | 15° |
| Backward | 41.0° | 39.8° | 15° |
| Sideways | 33.5° | 34.7° | 15° |

The 20° figures are computed from the modelled solids and their real centres of mass, not by hand.
Combined CoM sits 47.6 mm above the desk.

**I did not take the 10 mm forward steel lip.** It is not buildable as one part: a single bent sheet can
only have base material on one side of the fold, and the base must be behind the riser for a frame that
leans back. Getting a lip in front would need a T-shaped blank with the riser tongue cut out of the base,
which leaves the front strip as two 1 mm rails. Reclining 5° more buys more margin (+4.7° versus the
lip's +9.7° in my stage-1 estimate, which assumed a part that cannot be made), costs nothing, adds no
parts, and 20° is a better viewing angle on a desk anyway.

Geometry: 1.5 mm plain ferrous steel, one 105° bend, 118.3 g. Base 66 × 60 entirely behind the fold.
Riser **64 × 90** — widened from 56 and lengthened from 80 so it spans the magnet columns (X ±31) and
covers frame Y 0–78, engaging **6 of the 8 magnets**. Two 14 × 6 locating tabs at X ±(16–30) hold the
frame 12 mm above the base, leaving a 32 mm cable channel between them for the USB-C plug.

## 9. The parametric model

Driven by **56 user parameters**. These are live — changing them rebuilds the geometry:

| | |
|---|---|
| Walls | `wall` 1.2, `wall_front` 1.0, `wall_back` 1.0 |
| Stack | `lens_t` 1.2, `bond_t` 0.2, `panel_t` 0.682, `pad_t` 1.3, `pcb_t` 1.0 |
| Cavity | `cavity_d` = `env_t − wall_front − lens_t − bond_t − panel_t − pad_t − pcb_t − wall_back` — **derived, so the stack can never silently stop adding up** |
| Magnets | `mag_dia` 10, `mag_t` 2.0, `mag_clear` 0.15, `mag_wall` 1.0, `mag_x` 26 |
| Clearances | `pcb_clear` 0.4, `print_clear` 0/0.25 |
| Envelope | `env_w` 70, `env_h` 122, `env_t` 11.3, `corner_r` 3, `front_shell_d` 8.3 |

Verified live by changing each and re-measuring: `wall_front` 1.0 → 1.4 moves the front shell
7 470 → 8 129 mm³; `wall` 1.2 → 1.6 moves it to 7 770; `mag_dia` 10 → 12 moves the back plate
9 510 → 9 619; `lens_t` 1.2 → 1.5 moves the front shell to 7 657.

**Honest limits.** XY *positions* (magnet row spacing, control positions, the foot's fold geometry) are
numeric sketch coordinates, not parameter-driven; moving them means editing the sketch, which is a
minute's work but not a parameter change. `foot_lean` is recorded but the foot's section was generated at
build time, so changing it does not move the steel.

### Print-ready and mould-ready

One design, two configurations, driven by `print_clear`:

| | `print_clear` | Export |
|---|---|---|
| Mould-ready geometry | 0 mm | `…-MOULD-NO-DRAFT.step` — named so it cannot be mistaken for tooling-ready by anyone who finds the file without this document |
| Print-ready (EVT fit checks, SLA/MJF) | 0.25 mm | `…-PRINT.3mf`, `…-PRINT.step` |

`print_clear` opens the magnet pockets, the magnet bosses, the screw pilot and clearance holes and the
cavity width, which is where an SLA or MJF part actually binds.

### DFM status, including one gap

- Nominal wall 1.2 mm, front 1.0, back 1.0. **This is below the 2 mm `karti-mechanical` nominal** and is a
  deliberate exception: the 11.3 mm stack does not allow 2 mm, and 1.0–1.2 mm PC/ABS over 70 × 122 is
  ordinary for this class of part. Needs two gates and a flow check with the moulder.
- Ribs 0.8 mm = **67 % of the 1.2 mm wall**, against the 50–60 % guideline. Sink risk where the crush ribs
  meet the visible side wall. **Action: take ribs to 0.7 mm before tooling.** Not yet done.
- Internal corners radiused; outer corners R3; back edge R1.5; front aperture R1.0.
- Parting line at Z −8.3, on the straight side wall 1.5 mm forward of the back radius tangent, with a
  0.2 mm chamfer each side. Gate: edge gate on the bottom end wall, inside the USB-C recess. Ejectors on
  the internal rib faces and the magnet bosses, never on a visible face.
- **Gap: 1° draft is specified but is not in the CAD.** Fusion's draft feature refused the cavity faces
  (they are bounded by fillets and ribs) and two-sided extrudes expose no taper angle. 1° over the 7.3 mm
  draw adds 0.13 mm, which the clearances absorb, so it does not change the stack — but **the file must
  not be sent to a toolmaker as-is.** This is the single outstanding item on the mould version, and it is
  why the export is called `karti-frame-enclosure-MOULD-NO-DRAFT.step`: a file named `MOULD` reads as
  tooling-ready to anyone who finds it without this document, which is exactly how a no-draft model
  reaches a toolmaker. The name carries the warning so the document does not have to be present.

## 10. Interference

> **Wrong, found 2026-12-22.** There were real overlaps in this model all along. They are listed and fixed in §13.

All 33 bodies checked with Fusion's interference analysis: **12 contact pairs, 0 of them real overlaps**
(every one is a touching face at 0.000 mm³). One real clash was found and fixed during modelling — the
panel FPC ran 0.18 mm off the cell's front face, which a swelling pouch would close. The cell was then set
back 0.4 mm into its pocket (`batt_setback`), giving 0.58 mm.

## 11. Open

| # | Item | Blocks |
|---|---|---|
| 1 | Magnet pull and **press-induced slip** on a real door | magnet count, button force, R-31 — **and items 4 and 5 below**: the 45 N pull is a calculated number with textbook deratings that all lean one way, and the drop strategy's closure preload, the side-button margin and the magnet count all rest on it. This one line carries more than it looks |
| 2 | 1° draft into the CAD | tooling |
| 3 | Ribs 0.8 → 0.7 mm | cosmetic sink |
| 4 | Drop test, bottom corner first | R-33 |
| 5 | IPX4 spray test | R-34 |
| 6 | Cover lens material and bonding (PMMA vs chemically strengthened glass) | drop, optics |
| 7 | ~~SW1/SW2 part change to side-actuated~~ — **closed**, changed to TL3342 by the PCB track | — |
| 9 | RSSI on steel versus free air, per `environment.md`, kept separate from the drop and slam fixtures | R-31 setup over Wi-Fi |
| 8 | Whether the PCB can actually be placed at 65 × 118 at 46 % density | the whole envelope |

## 12. 2026-12-22 — 0.8 mm deeper, and room for the ribbon

![Before and after, cut through the ribbon](../../mechanical/render/functional-08-deeper-case.png)

The parts on the display's ribbon stand about 1.1 mm tall and had 0.5 mm. Ty chose the extra depth over a
second hole in the board (`pcb-constraints.md` §12). Checking the case against the display's drawing turned
up two more things that would have stopped the display going in, so they are fixed in the same change.

| | Was | Now |
|---|---|---|
| Display to board | 0.5 mm | **1.3 mm**, 0.2 mm more than the tallest part |
| Shell behind the bottom bezel | Solid right up to the display's edge, where the ribbon has to fold round it | **A pocket for the fold**, X −17 to 18.2, Y 2.4 to 4.6. The bezel wall there is 2.4 mm |
| Foam pad cut-out | Down the middle, X ±7.5 | **Where the ribbon really is**: up the left side seen from the front, and across the bottom |
| Slot and ribbon in the model | X 0 | X −23.7, as on the board |

Checked: shell volume is up by its own cross-section × 0.8 mm, less the pocket; the ribbon, foam and display
overlap nothing. `tools/check_fit.py` reads the gap out of the STEP and fails on the old case.

**What it costs, estimated:** about 2 g (119 g), so 2.13 J in the drop. Forward tipping margin on the foot
drops by about half a degree from 23.1°, against 15° needed. The hold on the fridge does not change.

**Watch in the drop test:** 0.2 mm is not much. A flat landing on the face squeezes the foam, and the board
could then touch those capacitors.

The edit was made on the three STEP files. The native Fusion file is still the old one.

## 13. 2026-12-22 — every overlap fixed, and snaps that hold

![Before and after, cut through a snap](../../mechanical/render/functional-09-snaps-and-plate.png)

§10 said there were no real overlaps. There were, and they are older than the extra depth. Ty asked for all of
them to be fixed.

| What was wrong | Now |
|---|---|
| **The steel plate ran through the battery** | A 41 × 61 mm window, 0.5 mm clear of the battery all round. The magnets sit outside it. 9.8 g lighter |
| **None of the six snaps held.** Each hook stopped behind its catch | Hooks 0.7 mm thick grow from the floor of the back plate and catch by 0.35 mm. Pull the plate 0.3 mm and all six hold |
| In the print file, four catches and a piece of rib were not attached to the shell | All one piece |
| Ribs beside the USB-C stuck 1 mm into the board | Cut to 0.5 mm tall beside the board |
| Magnet pocket walls touched the battery | 0.35 mm clear. The wall is 0.5 mm thick there, 0.4 mm in the print file |
| The gasket sat inside the back plate | The plate's edge is 0.4 mm lower. **The gasket shows as a 0.4 mm line round the case** |
| The button strip was a solid bar through the wall | Three pads through the openings on one sheet behind the wall. The left rib at Y 51 to 59 is gone to make room |
| The light pipe ran into solid plastic | Its hole goes right through |

`tools/check_overlaps.py` measures this in CI from the print file: no two parts may share space, and all six
snaps must hold. The old case fails it 12 ways.

Snap centres are Y 32, 75 and 106. Bending a hook by 0.35 mm strains it about 2.7 %, near the limit for PC/ABS.
Fine for a few openings, not for daily use, and SLA resin may crack. Print the snaps in MJF nylon.

The frame should now weigh about 109 g, estimated, so 2.0 J in the drop.

### Still open

- **The plate is about a third as stiff** beside the window. It is the flat reference in §4, so measure it.
- **Magnet pull with the window** is not known. The bench test in §11 needs the real plate.
- **The ship switch slides, and its pad does not.** There is a hollow for the knob, no design for the movement.
- The light pipe still has no LED behind it.

## 14. 2026-12-22 — foam behind the board and battery, and round gasket corners

Ty's call on the foam. Ty also spotted the gasket: its corners were square and the case's are round, so all four
stuck out. The gasket now follows the case at a constant 1.2 mm wide, and the shell and back plate have matching
round inside corners for it to sit on.

| Foam | Where, seen from the front | Gap it fills | Buy it at |
|---|---|---:|---:|
| 4 pads on the steel plate, pressing on bare board | X −28 to −21.5, Y 32 to 48 · X 27.3 to 30.7, Y 31 to 48 · X −27.5 to −16.5, Y 8.5 to 14 · X 10.5 to 17, Y 14 to 19 | 2.42 mm | 3.0 mm |
| 1 pad on the back plate, pressing on the radio's metal can | X −7 to 7, Y 97 to 108, clear of the antenna | 1.72 mm | 2.0 mm |
| 2 strips on the back plate, behind the battery | X ±5 to ±15, Y 38 to 82 | 1.92 mm | 2.0 mm |

All of it is soft open-cell foam with glue on one side, stuck to the plate or the back plate so the case still
opens. The battery now rests lightly on the display's foam instead of floating 0.4 mm behind it. If it swells it
squeezes its own foam, not the glass.

`tools/check_overlaps.py` now also fails if a part sticks out of the case. The old gasket fails it.

**Not proven:** how hard the foam presses. It should be a few newtons in all, which is a guess until the foam is
picked. **If the board is laid out again, check the four spots are still bare.**
