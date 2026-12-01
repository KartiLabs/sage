# Mechanical stack-up (Concept)

Status: **proposed, awaiting Ty's decision.** Date: 2026-12-01.
Gates both tracks: the chosen option fixes the board outline, keep-outs and height zones (item 1), and the
enclosure envelope (item 4).

---

## 1. Inputs

### Panel — ET047TC1 (⚠ not yet confirmed against an E Ink datasheet)

| Property | Value | Source / confidence |
|---|---|---|
| Resolution | 540 × 960, native **portrait** | 4 reseller listings agree |
| Active area | 58.32 × 103.68 mm | Reseller listing; **self-consistent** — 0.108 mm/px both axes = 235 DPI, 4.68″ diagonal |
| Module outline | 62.1 × 115.2 × **0.682** mm | Reseller listing; thickness implies thin-glass or plastic substrate |
| Border (outline − active) | 3.78 mm total W, 11.52 mm total H | Derived; **split top/bottom is unknown** |
| Gray levels | 16 | Brief + listings |
| Interface | 8-bit parallel | 2 listings; 1 listing says SPI — **conflict** |
| Operating temp | **0 to 50 °C** | 1 listing — **conflicts with R-35 (−18 to 38 °C)** |
| Storage temp | −25 to 70 °C | 1 listing |
| FPC tail pin count / pitch | **unknown** | blocks the connector decision |

No official E Ink datasheet was reachable. Two of four vendor pages were empty tables; the only page carrying
real numbers is a distributor listing. **Treat every number here as provisional.** Requesting the datasheet is
on the critical path (see §7).

The active-area figures are the strongest evidence we have: they reproduce the 4.7″ diagonal and the quoted
235 DPI to three digits, which a transcription error would not do. The outline figures come from the same
table, so they are probably right too — but "probably" is not what a tool fixture is cut from.

### Board (as imported)

| Property | Value |
|---|---|
| Outline | 60.0 × 126.0 mm, 2 mm corner radii, with a 26.9 × 12.5 mm notch at the bottom |
| Second Edge.Cuts rectangle | 44.2 × 68.0 mm in the upper area — **ambiguous**, see §6 |
| Thickness | 1.766 mm (4-layer, asymmetric: 0.071 / 1.499 / 0.071 dielectrics) |
| Component side | **All 111 footprints are on B.Cu** — already single-sided, but on the bottom layer |
| Occupied area | x 1.3–60, y 65–112 (dense), plus a left strip y 1–43. Upper-middle is empty |
| Off-board parts | ~30 footprints sit at x > 60, outside the outline (import artifact) |

### Component height drivers (back/component side)

| Part | Height | Note |
|---|---|---|
| **P1 JST S2B-PH-K-S** | **~6.0 mm** | **The single tallest part on the board, by 2×.** See §5 |
| J3 USB-C (USB4105, top-mount) | ~3.26 mm | mid-mount saves ~0.9 mm but needs a board cutout |
| IC1 ESP32-S3-WROOM-1 | 3.10 mm | |
| L1/L2 WE-LQS 4018 | 1.80 mm | |
| C25/C7 (1206, 1.8 mm) | 1.80 mm | |
| J1 AXE544127 | ~1.50 mm | board-to-board, **not** an FPC socket — see §6 |

---

## 2. The thickness budget is not the binding constraint

R-30 says ≤ 12.7 mm. Working the stack bottom-up, every option below lands between **9.1 and 11.7 mm**.

That reframes the problem. We are not fighting for tenths of a millimetre. We have 1–3.6 mm of slack, and the
question is **what to spend it on**: battery capacity, drop crush zone, or a thinner product than specified.

**Recommendation: spend it on the drop, not the battery.** The power budget already beats R-21 by 3–20×
(§4), and the drop is the risk the brief itself calls out.

### Drop energy, since it sets how the slack is spent

1.83 m onto tile → impact velocity 5.99 m/s.

| Device mass | Kinetic energy | Peak force if it stops in 1.5 mm | …in 3.0 mm |
|---|---|---|---|
| 160 g | 2.87 J | 1910 N | 955 N |
| 120 g | 2.15 J | 1433 N | 717 N |
| 100 g | 1.79 J | 1194 N | 597 N |

Two levers, and crush distance is the stronger one: doubling the corner crush from 1.5 to 3.0 mm halves the
peak force, while a 25 % mass cut only removes 25 %. **Both point the same way: a smaller battery and deeper
corner crush zones.** A smaller cell is lighter *and* frees the depth to crush into.

---

## 3. Three options

Common to all: panel at the front; PCB behind it; components facing **backward** into the cavity (which is
what the import already does, since every part is on one side); magnets pocketed into the back shell.

### Option A — Co-planar (battery in a PCB cut-out) · **recommended**

The pouch cell drops into a hole in the PCB, so cell thickness and component height share the same z-band
instead of adding.

| Element | mm |
|---|---|
| Front frame face over the panel | 0.90 |
| Panel-to-frame gap / optical adhesive | 0.15 |
| Panel module | 0.68 |
| Panel support pad (PSA foam — also the drop cushion) | 0.50 |
| PCB | 1.00 |
| Cavity: max(battery 4.0, USB-C 3.26) + clearance | 4.30 |
| Back shell wall | 1.00 |
| Sub-total | 8.53 |
| Tolerance + assembly stack | 0.60 |
| **Total** | **9.13** |
| **Slack to 12.7** | **3.57** |

**Proposed landing point: 10.5 mm**, spending 1.4 mm of the slack on a 1.6 mm front face and a deeper corner
crush zone. Still 2.2 mm under spec, which is a line on the box.

- **Pro** — thinnest practical build; battery and components share z; keeps the full-area PCB for grounding;
  magnets fit in the band around the cut-out; matches what the Altium outline already seems to assume.
- **Con** — the cut-out splits the ground plane into a C; the cell is held by the back shell, so shell
  stiffness becomes a battery-retention question; cell size is capped by the cut-out.

### Option B — Stacked (battery behind a full-area PCB)

| Element | mm |
|---|---|
| Front face / gap / panel / support | 2.23 |
| PCB | 1.00 |
| Component cavity | 3.60 |
| Battery (3.0 mm) + cushion | 3.30 |
| Back shell wall | 1.00 |
| Sub-total | 11.13 |
| Tolerance | 0.60 |
| **Total** | **11.73** |
| **Slack to 12.7** | **0.97** |

- **Pro** — simplest outline, uninterrupted ground plane, easiest routing.
- **Con** — almost no slack, so no crush zone. Battery capped at ~3 mm / ~800 mAh. Worst of all, **the battery
  and the magnets both want the back plane** and there is only one of it. Rejected on the drop requirement.

### Option C — L-shaped PCB on a structural tray

PCB occupies only the bottom third plus a left strip (where the parts already are). The battery sits in the
upper area directly behind the panel, on an internal tray that also carries the panel.

| Element | mm |
|---|---|
| Front face / gap / panel | 1.73 |
| Structural tray (carries panel + battery) | 1.20 |
| Tallest zone: max(battery 5.0, PCB 1.0 + parts 3.26) | 5.00 |
| Back shell wall | 1.00 |
| Sub-total | 8.93 |
| Tolerance | 0.60 |
| **Total** | **9.53** |

- **Pro** — thinnest *with* the biggest battery (5 × 50 × 95 ≈ 2300 mAh). The tray is a genuine structural
  answer to the drop: the panel is carried on a stiff member rather than on the shell.
- **Con** — an extra moulded part (cost, tooling, DFA). Smaller PCB means denser routing. The panel FPC has
  to reach further. Most schedule risk of the three.

### Recommendation

**Option A**, landing at **10.5 mm**. It is the least change from the design that already exists, it leaves
real drop margin, and it needs no new structural part. Option C is the better product if the drop test fails
— keep it as the named fallback rather than a rediscovery.

---

## 4. Challenge: R-20's battery size is wrong

R-20 asks for 1000–2000 mAh. The power budget says 1.45 mAh/day.

| Cell | Capacity | Usable (80 %) | Life | vs R-21 (6 months) |
|---|---|---|---|---|
| 303040 (3.0 mm) | ~400 mAh | 320 | 220 d | **1.2×** |
| 404060 (4.0 mm) | ~1100 mAh | 880 | 600 d | **3.3×** |
| 504060 (5.0 mm) | ~1400 mAh | 1120 | 770 d | 4.2× |
| 455065 (4.5 mm) | ~2000 mAh | 1600 | 1100 d | 6.0× |

A 4.0 mm / ~1100 mAh cell clears R-21 by 3.3× *and* is ~22 g instead of ~40 g. **Proposal: change R-20 to
"700–1200 mAh, ≤ 4.5 mm thick".** The capacity is not buying battery life we need; it is buying drop energy
we do not want and cost we do not want.

Caveat before this is locked: the power budget is an estimate, and the number it hinges on — deep-sleep
current — is the one most likely to be wrong by 5–10× on first silicon (leakage through the PMIC, the
expander's pull-ups, the charger's reverse path). **Hold R-20 at 1100 mAh until EVT measures sleep current**,
then take the margin. That is the honest version of this recommendation.

---

## 5. Changes this stack-up forces on the board

| # | Change | Why | Risk if not done |
|---|---|---|---|
| 1 | **Delete P1 (JST S2B-PH-K-S); solder cell leads to keyed pads** | 6.0 mm tall — 1.7 mm taller than the whole cavity in Option A | **Option A is impossible.** Blocks the stack-up |
| 2 | Flip all 111 footprints to **F.Cu** | Import put everything on the bottom layer; fab/paste/render outputs will all read inverted | Stencil and assembly errors at EVT |
| 3 | Resolve the second Edge.Cuts rectangle (§6) | Two closed outlines = ambiguous board shape | Fab builds the wrong outline |
| 4 | Pull ~30 off-board footprints (x > 60) inside the outline | Import artifact | DRC noise; unroutable |
| 5 | Thin the PCB 1.766 → **1.00 mm** | Buys 0.77 mm of crush depth at no cost | Loses the cheapest millimetre on the table |
| 6 | Add magnet keep-outs (no parts, no back-layer copper) | Magnet pockets intrude 2.0 mm into a 4.3 mm cavity | Magnets collide with components |
| 7 | **No magnet or steel within 15 mm of the IC1 antenna** | The device already mounts on a steel door — the worst Wi-Fi case in the spec (R-40, environment "Radio") | Setup failures on the fridge, which is the product |

Item 7 deserves a flag of its own: IC1 sits at (49.7, 109.1), in the bottom-right corner. Its antenna
keep-out and the magnet ring are competing for the same perimeter. This is the constraint most likely to
force a re-place, and it should be settled before routing starts, not after.

---

## 6. Two open questions I could not close from the files

**The 44.2 × 68.0 mm rectangle on Edge.Cuts.** It sits in the empty upper region, contains no footprints, and
is almost exactly a 40 × 60 pouch cell plus clearance. Read as a cutout it is the Option A battery pocket,
already drawn. Read as a leftover it is import debris. **I believe it is the battery pocket** — the geometry
is too convenient to be an accident — but KiCad currently sees two closed outlines and that has to be
resolved explicitly, not inherited.

**J1 is the wrong kind of connector.** The footprint is 52 pads at 0.45 mm pitch in two rows — a Panasonic
board-to-board stacking header. E-paper panels terminate in a bare FPC tail, which needs a ZIF socket. So
either the design assumes a **separate adapter board** between panel and PCB — which adds a part, a stack-up
layer and height that Option A does not have — or the connector is simply wrong. Pin count cannot be checked
without the panel datasheet. **This is the item most likely to change the board outline after it is agreed**,
which is why §7 puts the datasheet first.

---

## 7. What this means for sequencing

The panel datasheet is listed as punch-list item 5, but it gates items 1, 2, 3 and 4:

- **Item 1** — panel outline sets the enclosure envelope; glass vs plastic substrate sets the drop strategy.
- **Item 2/3** — FPC pin count and pitch set J1, which sets board placement.
- **Item 4** — a 0.682 mm plastic panel is a very different drop problem from 0.682 mm glass.

**It should be started today**, because the official datasheet probably has to be requested from E Ink or a
distributor and that has lead time we do not control.

---

## 8. Proposed enclosure envelope (Option A)

A classic picture mat is **weighted**: narrow at the top and sides, deeper at the bottom. The board is
126 mm tall against a 115.2 mm panel, so there is 10.8 mm of extra length to put somewhere — and the weighted
mat turns that constraint into the product's look, with a natural home for the two buttons and a wordmark.

| Dimension | Value |
|---|---|
| Outer | **70.0 × 130.0 × 10.5 mm** |
| Top bezel (face to active area) | 10.3 mm |
| Side bezel | 5.8 mm |
| Bottom bezel | 16.1 mm |
| Panel position | centred in X; top edge 4.5 mm from the outer top face |
| Wall thickness | 1.2 mm nominal, 1.6 mm at the front face |
| Corner radius | 3.0 mm outer |

### Magnets — sized, but **not yet proven**

Target: 8 × ⌀8–10 × 2.0 mm N52 discs with steel yokes, in the band around the battery cut-out.

Rough check at ~120 g: holding needs shear > 1.2 N statically; a door slam wants ~10× margin, so ~12 N shear,
which at μ ≈ 0.3 through a 0.6 mm plastic face needs **~40 N total normal force**. Eight ⌀10 × 2 N52 discs
give roughly 3.5 N each through that gap on 0.8 mm painted door steel — ~28 N, **short of target**. Steel
yokes add 60–80 %, bringing it to ~45–50 N, which clears it.

Every number in that paragraph is a textbook derating, not a measurement, and they compound in the same
direction. **Before the outline is frozen, measure it**: magnets, a yoke, a 0.6 mm plastic shim and a luggage
scale against a real fridge door is an afternoon and it either confirms the band or moves it. The one thing
that must not happen is cutting an enclosure around a calculated pull force.

### R-32 magnetic foot

The foot should be **plain ferrous steel with no magnets of its own**, held by the frame's own magnets — one
part, no magnet cost, and it cannot be assembled wrong. This matches R-32's "one part" and should be
confirmed as the intent.

---

## 9. Still to measure or confirm

| # | Item | Blocks | How |
|---|---|---|---|
| 1 | ET047TC1 official datasheet | everything | Request from E Ink / distributor — **start today** |
| 2 | Panel substrate: glass or plastic | drop strategy | Datasheet; 0.682 mm hints plastic |
| 3 | Panel operating temp vs R-35 | environment spec | Datasheet; 0–50 °C listing conflicts with −18 °C |
| 4 | FPC tail pin count, pitch, exit edge | J1, board placement | Datasheet |
| 5 | Panel internal border split (top vs bottom) | bezel geometry | Datasheet |
| 6 | Magnet pull force through 0.6 mm plastic on a real door | magnet count, outline | Bench fixture — an afternoon |
| 7 | Deep-sleep current | battery size, R-20 | EVT measurement |
