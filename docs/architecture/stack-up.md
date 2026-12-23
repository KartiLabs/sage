# Mechanical stack-up (Concept)

Status: **Option A agreed by Ty, 2026-12-01.** Revised the same day against the official E Ink datasheet
(`panel-ET047TC1.md`). Fixes the board outline, keep-outs and height zones (item 1) and the enclosure
envelope (item 4).

---

## 1. Inputs

### Panel — ET047TC1 · **confirmed against E Ink Technical Specification v0.1**

| Property | Value |
|---|---|
| Resolution | 540 × 960, native portrait |
| Active area | 58.32 × 103.68 mm |
| Module outline | 62.1 × 115.2 × **0.682** mm |
| Border, left / right | 1.89 mm each |
| Border, far end | 1.9 mm |
| **Border, FPC end** | **~9.6 mm** |
| FPC tail | exits the wide end off to one side, thermistor + capacitor region partway along (`pcb-constraints.md` §12) |
| Substrate | **Glass** — E Ink requires a transparent protective plate over it |
| Interface | 8-bit parallel |
| Operating / storage | 0 to +50 °C / −25 to +70 °C |
| Connector | Panasonic AXE644224 (44-pin A4S header, 0.4 mm pitch) |

Two of these moved the design. The vertical border is **strongly asymmetric** — 1.9 mm at one end against
~9.6 mm at the FPC end — where this document previously assumed an even split. And the panel is **glass with
a mandatory cover lens**, which the first budget did not carry.

### Board (as imported)

| Property | Value |
|---|---|
| Outline | 60.0 × 126.0 mm, 2 mm corner radii, 26.9 × 12.5 mm notch at the bottom |
| Second Edge.Cuts rectangle | 44.2 × 68.0 mm in the upper area — the battery pocket (see §6) |
| Thickness | 1.766 mm (4-layer, asymmetric Altium stackup) |
| Component side | All 111 footprints on B.Cu — single-sided, on the bottom layer |
| Occupied area | x 1.3–60, y 65–112 dense, plus a left strip y 1–43 |
| Off-board parts | ~30 footprints at x > 60, outside the outline |

### Component height drivers (component side)

| Part | Height | Note |
|---|---|---|
| **P1 JST S2B-PH-K-S** | **~6.0 mm** | tallest by 2× — **deleted**, see §5 |
| J3 USB-C (USB4105, top-mount) | ~3.26 mm | sets the cavity once P1 is gone |
| IC1 ESP32-S3-WROOM-1 | 3.10 mm | |
| L1/L2 WE-LQS 4018 | 1.80 mm | |
| J1 AXE544127 | ~1.00 mm mated | correct mating part — confirmed |

---

## 2. The thickness budget is not the binding constraint

R-30 says ≤ 12.7 mm. Option A lands at **9.28 mm** even after adding the cover lens the datasheet requires.

We are not fighting for tenths of a millimetre; we are choosing what to spend ~3.4 mm of slack on.
**Spend it on the drop.** The power budget already beats R-21 by 3–20×, and the panel is now *confirmed
glass*, which makes R-33 the hardest requirement in the product.

### Drop energy, which sets how the slack is spent

1.83 m onto tile → impact velocity 5.99 m/s.

| Device mass | Kinetic energy | Peak force stopping in 1.5 mm | …in 3.0 mm |
|---|---|---|---|
| 160 g | 2.87 J | 1910 N | 955 N |
| 120 g | 2.15 J | 1433 N | 717 N |
| 100 g | 1.79 J | 1194 N | 597 N |

Crush distance is the stronger lever: doubling it halves the peak force, while a 25 % mass cut removes 25 %.
Both point the same way — a smaller battery and deeper corner crush zones.

---

## 3. Option A — co-planar battery · **agreed**

The pouch cell drops into a hole in the PCB, so cell thickness and component height share one z-band.

| Element | mm |
|---|---|
| **Cover lens** (1.0 mm PMMA, or 0.7 mm chemically strengthened glass) | 1.00 |
| Bond / gasket to panel | 0.20 |
| Panel module | 0.68 |
| Panel support pad — flat, non-twisting, also the drop cushion | 0.50 |
| PCB | 1.00 |
| Cavity: max(battery 4.0, USB-C 3.26) + clearance | 4.30 |
| Back shell wall | 1.00 |
| Sub-total | 8.68 |
| Tolerance + assembly stack | 0.60 |
| **Total** | **9.28** |
| **Slack to 12.7** | **3.42** |

> **2026-12-22: the case is now 11.3 mm (Ty).** The 0.50 mm between the display and the board did not clear
> the capacitors on the display's own tail, so it is 1.30 mm. 1.4 mm is left to the limit.
> `enclosure-functional.md` §12.

**Landing point: 10.5 mm**, spending 1.2 mm on a thicker lens and deeper corner crush. Still 2.2 mm under
spec, which is a line on the box.

Magnet pockets intrude 2.0 mm into the 4.3 mm cavity from the back shell, so they must sit over PCB regions
with ≤ 2.0 mm of component height.

### Rejected and parked

- **Option B (battery behind a full-area PCB)** — 11.73 mm, no crush zone, and battery and magnets both want
  the back plane. Rejected on R-33.
- **Option C (L-shaped PCB on a structural tray)** — 9.53 mm, biggest battery, and the tray is a real
  structural answer to the drop. **Parked as the named fallback**, and now more attractive than it was:
  E Ink requires a flat, non-twisting mount, and a moulded back shell is not obviously a flat enough datum.
  If the first drop tests fail, go here rather than rediscovering it.

---

## 4. R-20's battery size is over-specified

R-20 asks for 1000–2000 mAh. The power budget says 1.45 mAh/day.

| Cell | Capacity | Usable (80 %) | Life | vs R-21 |
|---|---|---|---|---|
| 303040 (3.0 mm) | ~400 mAh | 320 | 220 d | 1.2× |
| **404060 (4.0 mm)** | **~1100 mAh** | 880 | 600 d | **3.3×** |
| 504060 (5.0 mm) | ~1400 mAh | 1120 | 770 d | 4.2× |
| 455065 (4.5 mm) | ~2000 mAh | 1600 | 1100 d | 6.0× |

A 4.0 mm / ~1100 mAh cell clears R-21 by 3.3× at ~22 g instead of ~40 g. **Proposal: R-20 becomes
"700–1200 mAh, ≤ 4.5 mm thick"** — but **hold at 1100 mAh until EVT measures sleep current**, which is the
estimate most likely to be wrong by 5–10×. Take the margin once it is measured, not before.

---

## 5. Changes this forces on the board

| # | Change | Why | Risk if not done |
|---|---|---|---|
| 1 | **Verify the J1 pad-1 row convention against Panasonic CAD data** | The schematic's J1 nets are pairwise swapped vs the datasheet | **Panel destroyed on first power-up.** Stop-ship — see `panel-ET047TC1.md` §2.3 |
| 2 | **Add a 1.8 V rail and wire the panel's SPI waveform flash** | The correct waveform is the one in that flash | **R-01** — banding and ghosting, the claim the product is sold on |
| 3 | **Delete P1 (JST S2B-PH-K-S); solder cell leads to keyed pads** | 6.0 mm tall against a 4.3 mm cavity | Option A impossible |
| 4 | Flip all 111 footprints to **F.Cu** | Import put everything on the bottom layer | Stencil and assembly errors at EVT |
| 5 | Resolve the second Edge.Cuts rectangle as the battery pocket | Two closed outlines = ambiguous board shape | Fab builds the wrong outline |
| 6 | Pull ~30 off-board footprints (x > 60) inside the outline | Import artifact | DRC noise; unroutable |
| 7 | Thin the PCB 1.766 → **1.00 mm** | Buys 0.77 mm of crush depth at no cost | Cheapest millimetre on the table, lost |
| 8 | **Reduce the board outline to ≤ 118 mm tall** | Lets the enclosure come down to 122 mm and gives a clean weighted bezel | A 130 mm frame with a 21 mm bottom bezel |
| 9 | Add magnet keep-outs: no parts > 2.0 mm, no back-layer copper | Magnet pockets intrude 2.0 mm into a 4.3 mm cavity | Magnets collide with components |
| 10 | **No magnet or steel within 15 mm of the IC1 antenna** | The product mounts on a steel door — the worst Wi-Fi case in the spec | Setup failures on the fridge, which is the product |
| 11 | Retain the FPC tail on a defined fold path | It folds behind the panel and runs most of its height, past a thermistor and capacitor region | Chafing, buzz, intermittent panel faults |

Items 1 and 2 are new since the datasheet and are the two that matter most. Item 10 remains the constraint
most likely to force a re-place: IC1 sits at (49.7, 109.1), in a corner, and its antenna keep-out competes
with the magnet ring for the same perimeter. Settle it before routing, not after.

---

## 6. One open question closed, one still open

**The 44.2 × 68.0 mm Edge.Cuts rectangle** is the Option A battery pocket. It sits in the empty upper region,
contains no footprints, and is almost exactly a 40 × 60 pouch cell plus clearance. Treat it as the pocket,
but redraw it deliberately — KiCad currently sees two closed outlines and that must be resolved explicitly.

**J1 was not the wrong connector.** AXE544127 is the correct 44-pin A4S socket for the panel's AXE644224
header, and the footprint matches Panasonic's drawing exactly (11.30 mm overall, 22 columns at 0.4 mm =
8.40 mm). The earlier concern in this document is **withdrawn**. What replaced it is worse and is tracked as
change #1 above.

---

## 7. Enclosure envelope (Option A)

A picture mat is **weighted** — narrow at top and sides, deeper at the bottom. The panel's own 9.6 mm border
sits at the FPC end, so putting the electronics at the bottom makes the panel's asymmetry and the product's
look the same thing, and gives the two buttons and a wordmark a natural home.

| Dimension | Value |
|---|---|
| Outer | **70.0 × 122.0 × 11.3 mm** (10.5 until 2026-12-22) |
| Top bezel (outer face to active area) | 4.4 mm |
| Side bezel | 5.8 mm |
| Bottom bezel | 13.9 mm |
| Panel position | centred in X; top edge 2.5 mm from the outer top |
| Max PCB outline | 66.6 × 118.6 mm |
| Wall thickness | 1.2 mm nominal, 1.6 mm front face |
| Corner radius | 3.0 mm outer |

122 mm is **contingent on board change #8**. If the PCB stays 126 mm tall the enclosure must grow to 130 mm
and the bottom bezel becomes 21.4 mm — still usable, but the proportions get heavy. The board has ~30 parts
outside the outline today, so there should be room to come down.

### Magnets — sized, **not yet proven**

Target: 8 × ⌀8–10 × 2.0 mm N52 discs with steel yokes, in the band around the battery pocket and the bottom
bezel zone.

At ~120 g, holding needs shear > 1.2 N statically; a door slam wants ~10× margin, so ~12 N shear, which at
μ ≈ 0.3 through a 0.6 mm plastic face needs **~40 N total normal force**. Eight ⌀10 × 2 N52 discs give
roughly 3.5 N each through that gap on 0.8 mm painted door steel — ~28 N, **short**. Steel yokes add 60–80 %,
reaching ~45–50 N.

Every number there is a textbook derating rather than a measurement, and they compound in one direction.
**Measure it before the outline is frozen**: magnets, a yoke, a 0.6 mm shim and a luggage scale against a
real fridge door is an afternoon, and it either confirms the band or moves it.

### R-32 magnetic foot

Plain ferrous steel, **no magnets of its own**, held by the frame's magnets: one part, no magnet cost, cannot
be assembled wrong. Matches R-32's "one part".

---

## 8. Still to measure or confirm

| # | Item | Blocks | How |
|---|---|---|---|
| 1 | ~~J1 pin numbering~~ settled 2026-12-22, `panel-ET047TC1.md` §6 | | |
| 1b | **Room for the capacitors on the display tail: ~0.8 mm more depth** | enclosure depth | Ty decides, `pcb-constraints.md` §12 |
| 2 | Magnet pull through 0.6 mm plastic on a real door | magnet count, outline | Bench fixture — an afternoon |
| 3 | Cover lens material and bonding | drop, optics | Trade study |
| 4 | Deep-sleep current | battery size, R-20 | EVT measurement |
| 5 | PCB fits in ≤ 118 mm tall after re-placement | enclosure height | Item 3 placement |
| 6 | Thermal at the hot end (50 °C panel limit, sealed frame, sunlight) | R-35 | Sanity check before DVT |
