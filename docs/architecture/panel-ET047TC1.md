# Panel: E Ink ET047TC1

Source: **E Ink Technical Specification ET047TC1, Version 0.1, issued 2014-03-05 (Preliminary)**, supplied by
Ty 2026-12-01. Confirms and in places corrects the provisional figures used in `stack-up.md`.

> **Confidentiality.** The source document is marked *E Ink Confidential — shall not be distributed,
> reproduced, or disclosed in whole or in part without prior written permission*, and this repo is public.
> This file therefore records **design conclusions and figures already published by resellers**, and
> deliberately does **not** reproduce E Ink's pin-assignment table, DC characteristics table, power-timing
> diagrams or mechanical drawing. Those belong in Karti Ops. **Ty: confirm this split is where you want the
> line.** If in doubt, cut this file back further — the design decisions below stand without the numbers.

---

## 1. Confirmed

| Property | Value | Was |
|---|---|---|
| Resolution | 540 (H) × 960 (V), native portrait | assumed, now confirmed |
| Active area | 58.32 × 103.68 mm | confirmed exactly |
| Module outline | 62.1 × 115.2 × 0.682 mm | confirmed exactly |
| Pixel pitch | 0.108 × 0.108 mm (235 DPI) | derived, now confirmed |
| Gray levels | 16 (monochrome), 1–4 bits depending on controller + waveform | confirmed |
| Interface | **8-bit parallel** source driver | SPI/parallel conflict **resolved: parallel** |
| Logic supply | 3.3 V | confirmed |
| Operating temperature | **0 to +50 °C** | confirmed — **conflicts with R-35** |
| Storage temperature | −25 to +70 °C | confirmed |
| Panel connector | **Panasonic AXE644224** (44-pin A4S header, 0.4 mm pitch) | confirmed |
| Substrate | **Glass** | **was unknown — now confirmed glass** |
| Reliability data | Section 11 is "TBD" in this revision | — |
| Module weight | "TBD" in this revision | — |

### Border split — the number the bezel needed

The 11.52 mm of vertical border is **strongly asymmetric**, not split evenly as `stack-up.md` assumed:

| Edge | Border |
|---|---|
| Left / right | 1.89 mm each (symmetric) |
| Far end (away from FPC) | 1.9 mm |
| **FPC / driver end** | **~9.6 mm** |

The FPC tail exits that wide end, off to one side, and terminates in the AXE644224. (The ~106 mm this
document used to give was short; where J1 goes is in `pcb-constraints.md` §12.) There is a thermistor and a
capacitor region partway along the tail, so the fold path has to clear them.

---

## 2. Three findings that change the design

### 2.1 The panel is glass, and E Ink requires a cover lens

E Ink's own warning: the display glass may break when dropped or bumped on a hard surface. The mounting
precautions go further and **call for a transparent protective plate over the surface, with enough strength
to resist external force**, and for a mounting structure that applies no uneven or twisting stress.

This settles the open question in `ideas.md` #16 the other way: the brief's risk #2 (drop survival of a glass
panel) was **right**, and my speculation that 0.682 mm implied plastic was wrong.

Consequences:
- **Option A gains a cover lens** — it had only a 0.9 mm frame face and a 0.15 mm gap, no structural lens.
  Budget revised in `stack-up.md`; still lands under 12.7 mm.
- The panel must sit on a **flat, non-twisting support**, which raises the priority of Option C's tray idea
  even inside Option A: the back shell alone is not obviously a flat enough datum.
- R-33 (1.8 m drop) is confirmed as the hardest requirement in the product.

### 2.2 The panel's waveform flash is not wired up — and R-01 depends on it

The module carries its own SPI flash on the FPC, holding the waveform for that panel lot, on a dedicated
1.8 V rail with four SPI pins at the connector.

In the current schematic **none of that is connected**: there is no 1.8 V rail anywhere in the design, and
the four SPI pins and the flash supply pin are unconnected or grounded.

That matters more than it looks. R-01 — "no visible banding or ghosting", the product's headline claim and
the thing the brief says must beat the market — is largely a *waveform* problem, and the correct waveform is
the one shipped in that flash, matched to the panel lot and temperature. A generic waveform is precisely how
banding and ghosting appear.

**Recommendation:** add a 1.8 V supply and wire the four SPI lines to the ESP32-S3 before EVT. Cost is one
small LDO, four GPIOs and some routing. Doing it after EVT means re-spinning the board to fix the one
requirement the product is sold on.

### 2.3 The J1 pin mapping disagrees with the datasheet — treat as stop-ship

> **Settled 2026-12-22, see §6.** Kept because it explains why the check at the bench stays.

I was **wrong** in `stack-up.md` §6 to call J1 the wrong kind of connector. It is right: AXE544127 is the
44-pin A4S socket that mates the panel's AXE644224 header, and the footprint geometry matches Panasonic's
drawing exactly (11.30 mm overall, 22 columns at 0.4 mm = 8.40 mm). That risk is closed.

A worse one is open in its place. Comparing the schematic's J1 nets against the datasheet pin assignment,
**every pin is offset by one position in a consistent odd/even pair swap** — all 44, with no exceptions.
Both readings are internally self-consistent: each puts duplicated supply pins in a single row, as you would
expect. They simply disagree about **which physical row is odd**.

The two cases are not equally survivable:

- If the schematic's convention is right, the board is fine.
- If the datasheet's convention is right, then on first power-up **+15 V lands on the panel's −15 V pin**,
  whose absolute maximum is +0.3 V, and every data line is swapped with its neighbour. The panel dies
  instantly, and so does every panel plugged into that board afterwards.

What I could establish: the mating pair is correct, the footprint is dimensionally correct, and Panasonic
guarantees socket pin *N* mates header pin *N*. What I could **not** establish: which row Panasonic numbers
odd. Their datasheet states the part carries **no top-bottom or left-right orientation marking**, so it
cannot be inferred from the part itself, and the packaging drawing does not settle it.

**Recommendation — two steps, both cheap:**
1. Download Panasonic's CAD/STEP data for AXE544127 and compare pad 1's position against the imported
   footprint. This is the definitive answer and takes minutes.
2. Regardless of the outcome, add a bring-up gate: on every EVT board, **meter VPOS and VNEG polarity at J1
   before a panel is ever mated.** This is the cheapest insurance in the project.

Until step 1 is done, treat the panel interface as unverified and do not order panels against this board.

---

## 3. Temperature: R-35 cannot be met as written

| | Required (R-35) | Panel |
|---|---|---|
| Operating | −18 to 38 °C | **0 to +50 °C** |
| Storage | −20 to 60 °C (proposed) | −25 to +70 °C ✓ |

Storage is fine. The cold end of *operating* is not, and no choice of e-paper panel in this class fixes it —
0 °C is the normal commercial limit. The brief explicitly wants garages and toolboxes, so narrowing the
requirement to 0–38 °C would quietly drop a named use case.

**Recommended resolution — split the requirement in two**, which matches how the technology actually behaves:

| Tier | Range | Behaviour |
|---|---|---|
| Full function | 0 to +38 °C | Refreshes normally |
| Image retained | **−18 to +38 °C** | Holds the last image indefinitely at zero power; defers refreshes until it warms, then updates |
| Storage | −20 to +60 °C | No damage |

E-paper is bistable, so a cold frame still *shows its picture* — it just stops changing. That is a defensible
product behaviour rather than a failure, and it is honest to state it on the box.

**Correction, twice over (schematic review).** An earlier draft said no hardware change was needed
because the panel has a thermistor and the TPS65185 has a thermistor input. A second draft said the
two were not connected. Both were wrong. The panel's thermistor reaches the PMIC's TS pin through
jumper R29 — **but so does R18, a 10 kΩ NTC on the board, and two in parallel read about 5 kΩ.** The
PMIC therefore sees a much hotter panel than reality and mis-compensates VCOM and the waveform,
which is how banding appears.

The change needed is small: make R18 DNP and keep the panel's sensor, which measures the glass
rather than the inside of a sealed enclosure. See `docs/dfm/schematic-review.md` C2.

At the hot end, E Ink asks for a "radiation structure" to hold the temperature spec. A sealed IP54 plastic
frame on a sunny windowsill is worth a thermal sanity check before DVT.

---

## 4. Confirmed good

- **TPS65185 is the right PMIC.** The panel's rail set — positive and negative source supplies, positive and
  negative gate supplies, VCOM and a border supply — is exactly what the TPS65185 generates, and the panel's
  required values sit inside its range. Punch-list item 2's "confirm the PMIC" question is closed.
- **J1 is the correct mating connector** (see §2.3) — the earlier concern is withdrawn.
- **Dimensions and resolution** used in the stack-up were correct.
- The panel exposes a thermistor, which the TPS65185 can use for temperature-compensated waveforms.

---

## 5. Open

| # | Item | Blocks | How |
|---|---|---|---|
| 1 | ~~Pin numbering at J1~~ | **Settled 2026-12-22, §6.** Still buzz it out before mating the first panel | §6 |
| 2 | Is a newer datasheet revision available? This is 0.1 Preliminary from 2014, with reliability and weight TBD | lifetime budget (R-36) | Ask E Ink / the supplier |
| 3 | Panel lifetime and refresh-count data | R-36 (5 years) | Section 11 is TBD in this revision |
| 4 | Cover lens material and bonding (PMMA vs chemically strengthened glass; OCA vs air gap) | drop, optics | DVT trade study |
| 5 | Supply and lead time — this is a 2014 mobile-phone panel | **the whole programme** | Ty, with the supplier |

Item 5 deserves attention beyond this document. A panel specified as *"for mobile phone use only"* in a
2014-dated preliminary datasheet is a sourcing risk for a product with a five-year life and a 1,000-unit
first year. That is a business question, not an engineering one, but it should not go unasked.

---

## 6. J1's pin numbering, settled 2026-12-22

**E Ink numbers the connector side to side: odd pins down one row, even pins down the other.** The
footprint now does the same. On 2026-12-01 we changed it to run down each row in turn, 1–22 then 23–44,
from a library drawing of a different Panasonic part. **That change was the mistake. The original
import was right.** Built that way, the panel would have seen supplies on the wrong pins and died.

What settles it:

1. **E Ink's own mechanical drawing** marks the first and last pins at opposite corners of the
   connector. That only happens when the numbers run side to side.
2. **The duplicated supply pins pair up** across the connector when it is read that way.
3. **The original import agrees pin for pin**, including the mirror flip between a plug and the socket
   it lands on. It was drawn by someone else, from the same drawing.
4. **LilyGo's T5 S3 Pro**, a board on sale that drives a sister panel with the same connector, draws it
   the same way.

Panasonic prints no pin numbers on this part, so what counts is the numbering used by whoever wrote the
pin table, and that is E Ink.

**The check at the bench stays, because this connector kills panels:** with the board unpowered, buzz
out the panel's ground pins against J1's ground pads. Then, with no panel fitted, meter VPOS and VNEG at
J1. Only then mate a panel.

## 7. The rest of J1 against the datasheet, 2026-12-22

- All 44 nets match E Ink's table, and the TPS65185's rails sit inside the panel's limits.
- **XOE and MODE1 were tied high.** They now go to spare outputs on U2 with 10 kΩ pull-downs, so both
  are low until firmware is running.
- **BORDER follows the panel side of the VCOM jumper**, so opening that jumper isolates both.
- **Order of the rails is firmware's job:** panel logic comes up first and goes off last, the others
  follow in the PMIC's sequence registers, and XOE, MODE1 and the data lines go low before panel power
  goes off.
- If a panel turns out to have no thermistor, TS1 to AGND will not read about 10 kΩ. Fit R18 then.
