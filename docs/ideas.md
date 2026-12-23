# Ideas, risks and alternatives

Running log. Reviewed at every gate. Each entry: date, one-line cost/benefit, status
(proposed / accepted / parked / rejected + why).

Status counts: **25 proposed**, 10 accepted, 2 parked, 2 withdrawn, 2 resolved.

---

## 2026-12-01 — Concept, stack-up pass

### Blocking / high value

| # | Idea or risk | Cost / benefit | Status |
|---|---|---|---|
| 1 | **P1 (JST S2B-PH-K-S) is ~6.0 mm tall — taller than the entire component cavity.** Replace with keyed solder pads for the cell leads (plus inline fuse). | Removes a part and ~6 mm of z; costs field-replaceability of the battery. Correct for a sealed IP54 5-year DTC product. Keep a DNP JST footprint on EVT boards for bench swaps. | accepted (default taken 2026-12-01, not explicitly confirmed) |
| 2 | ~~J1 is the wrong kind of connector~~ | **WITHDRAWN 2026-12-01.** The datasheet confirms the panel terminates in a Panasonic AXE644224 header; AXE544127 is its correct mating socket and the footprint matches Panasonic's drawing. Replaced by #19, which is worse. | withdrawn |
| 3 | **Panel operating temp (0–50 °C listed) conflicts with R-35 (−18 to 38 °C).** A garage in winter is below 0 °C. | Either the environment spec changes, or firmware skips refreshes when cold and the image simply persists (e-paper's own property). The second is nearly free and arguably the honest behaviour. | **accepted** — split into two tiers, `environment.md` updated 2026-12-01 |
| 4 | **Move the panel datasheet from item 5 to item 0.** It gates the stack-up, the connector, the board outline and the drop strategy, and an official copy probably has to be requested with real lead time. | Costs nothing to start today; costs a re-spin to start late. | **done** — Ty supplied it 2026-12-01 |
| 5 | **All 111 footprints are on B.Cu.** The board is already single-sided — on the wrong layer. | Flip to F.Cu before placement work. Cheap now, confusing forever if left (paste stencils, renders, fab notes all read inverted). | proposed |
| 6 | **Two closed outlines on Edge.Cuts** (60 × 126 rounded rect, plus a 44.2 × 68 rect). The second is probably the battery pocket; it may be import debris. | Ambiguous board shape. Must be resolved explicitly rather than inherited. | proposed |

### Worth doing

| # | Idea | Cost / benefit | Status |
|---|---|---|---|
| 7 | **Thin the PCB 1.766 → 1.00 mm.** The imported stackup is an odd asymmetric Altium artifact anyway (0.071 / 1.499 / 0.071). | Free 0.77 mm of drop crush depth; standard 4-layer 1.0 mm is normal pricing at both fabs. | accepted (default taken) |
| 8 | **Challenge R-20 (1000–2000 mAh).** The budget needs ~1.45 mAh/day; 1100 mAh already gives 3.3× margin on R-21. | Smaller cell = lighter = less drop energy, cheaper, thinner. **But hold until EVT measures sleep current** — that estimate is the one most likely to be wrong by 5–10×. | accepted, deferred to EVT measurement |
| 9 | **Weighted bezel** (narrow top/sides, deep bottom) instead of a symmetric frame. | Turns the board's 10.8 mm of extra length into the product's look, and gives the buttons and wordmark a home. Free. | **accepted** — 4.4 top / 5.8 side / 13.9 bottom |
| 10 | **Magnetic foot = plain ferrous steel, no magnets of its own.** | One part, no magnet cost, cannot be assembled backwards. Matches R-32. | proposed |
| 11 | **Replace S1/S2 (EN/BOOT side-press) with test pads for production.** Already noted in `parts.md`. | Two fewer parts, two fewer enclosure openings (helps IP54), no accidental resets. Keep the buttons on EVT builds. | proposed |
| 12 | **Mid-mount USB-C instead of top-mount.** | Saves ~0.9 mm of z; costs a board cutout and slightly fussier assembly. Not needed at 11.3 mm — park unless the budget tightens. | proposed |
| 13 | **Script the gate numbers.** CI already runs ERC/DRC; have it also diff counts against the baseline table in the gate doc and fail loudly on a regression. | Removes the manual before/after bookkeeping every PR currently needs. | proposed |

### Risks nobody had named

| # | Risk | Why it matters | Status |
|---|---|---|---|
| 14 | **The antenna and the magnets want the same perimeter.** IC1 is at (49.7, 109.1), in a corner; the magnet ring runs around the board edge. The product mounts on a steel door — already the worst Wi-Fi case in the spec. | Steel near a PCB antenna detunes it badly. If setup fails on a fridge, the product fails. Needs settling before routing, not after. | proposed |
| 15 | **The drop budget is a crush-distance problem, not a mass problem.** 120 g at 1.83 m = 2.15 J; stopping in 1.5 mm is 1433 N, in 3.0 mm it is 717 N. | Doubling the corner crush halves the peak force; a 25 % mass cut only removes 25 %. Spend the thickness slack here, not on battery capacity. | proposed |
| 16 | ~~The brief's risk #2 may assume a glass panel wrongly~~ | **RESOLVED 2026-12-01: it is glass, and I was wrong to doubt it.** E Ink's own warning says the display glass may break when dropped, and the datasheet *requires* a transparent protective plate over it. The brief's risk #2 stands, and R-33 is the hardest requirement in the product. | resolved |
| 17 | **~30 footprints sit outside the board outline** (x > 60) from the Altium import. "111 parts placed" overstates the real placement; only ~75 are inside. | Changes the effort estimate for item 3 and the DRC noise floor. | proposed |
| 18 | **Magnet pull force is calculated, not measured.** Every derating in the estimate is a textbook figure and they compound in one direction. | Cutting an enclosure around a calculated pull force is the expensive version of this mistake. A bench fixture is an afternoon. | proposed |

---

## 2026-12-01 — after the E Ink datasheet

Ty supplied E Ink Technical Specification ET047TC1 v0.1. Full read-out in
`docs/architecture/panel-ET047TC1.md`.

### Stop-ship

| # | Idea or risk | Cost / benefit | Status |
|---|---|---|---|
| 19 | **J1's pin mapping disagrees with the datasheet.** All 44 pins are offset in a consistent odd/even pair swap. Both readings are self-consistent; they disagree on which physical row is odd. | If the datasheet's convention is right, **+15 V lands on the panel's −15 V pin (abs max +0.3 V)** on first power-up and every data line is swapped. Panel destroyed, and every panel plugged in afterwards. Panasonic's part carries no orientation marking, so it cannot be read off the part. **Fix: compare Panasonic CAD data for AXE544127 against the imported footprint (minutes), and meter VPOS/VNEG at J1 before mating any panel.** | **resolved 2026-12-22**, `panel-ET047TC1.md` §6 |

### High value

| # | Idea or risk | Cost / benefit | Status |
|---|---|---|---|
| 20 | **The panel's onboard SPI waveform flash is not wired up.** No 1.8 V rail exists in the design; the four SPI pins and the flash supply are unconnected or grounded. | The waveform in that flash is matched to the panel lot and temperature, and a generic waveform is exactly how banding and ghosting appear. **This is R-01** — the headline claim. Costs one small LDO, four GPIOs and routing now; costs a board re-spin after EVT. | proposed |
| 21 | **E Ink requires a transparent protective plate over the panel**, with enough strength to resist external force. The first stack-up budget had no structural cover lens. | Added to Option A (1.0 mm + 0.2 mm bond). Still lands at 9.28 mm against the 12.7 mm ceiling, so it costs nothing but needed catching. | accepted |
| 22 | **E Ink requires a flat, non-twisting mount.** A moulded back shell is not obviously a flat enough datum. | Raises the value of the parked Option C tray even inside Option A. If the first drop tests fail, go there rather than rediscovering it. | parked |
| 23 | **The vertical border is strongly asymmetric** — 1.9 mm at one end, ~9.6 mm at the FPC end — where the stack-up had assumed an even split. | Fixed the bezel geometry, and turns out to help: putting electronics at the bottom makes the panel's asymmetry and the weighted-mat look the same thing. | accepted |

### Risks worth naming

| # | Risk | Why it matters | Status |
|---|---|---|---|
| 24 | **Panel sourcing.** ET047TC1 is specified "for mobile phone use only" in a 2014-dated *preliminary* datasheet, and it is already a single source (brief risk #4). | A five-year product life and a 1,000-unit first year resting on a 12-year-old mobile-phone panel is a business risk, not an engineering one — but it should not go unasked. | proposed |
| 25 | **The datasheet is v0.1 Preliminary.** Reliability (section 11), block diagram and module weight are all "TBD". | R-36 (5-year life) has no panel data behind it. Ask whether a later revision exists. | proposed |
| 26 | **The display's tail** folds behind the panel, past a thermistor and a capacitor region. | Needs a defined fold path and retention, or it chafes, buzzes, or causes intermittent faults. Easy to design in now, awkward to retrofit. | fold path settled 2026-12-22, `pcb-constraints.md` §12; retention still open |
| 27 | ~~Confidentiality vs a public repo~~ **DECIDED 2026-12-01: hardware stays public.** The ET047TC1 specification is marked E Ink Confidential; `sage` is public. | Docs avoid E Ink's tables, and the panel connector symbol now names pins `P1..P44` with the mapping held in Karti Ops. **But that is a holding position, not a solution:** a drawn schematic publishes all 44 pin-to-signal pairs at once, so the question returns when sheet `03-epd` is drawn, and it bears on whether the hardware can be public at all under CERN-OHL. A push was blocked on exactly this, which is how it surfaced. Ty's call: accept the existing disclosure, keep E Ink's own document and its tables out of the repo, and treat the mapping in our own schematic as our design output. The panel connector symbol is back to real pin names and sheet `03-epd` is unblocked. | **accepted** |

---

## 2026-12-01 — schematic review 01

Full review in `docs/dfm/schematic-review.md`. Four defects found that no checker reports.

### Stop-ship

| # | Idea or risk | Cost / benefit | Status |
|---|---|---|---|
| 28 | ~~Only unit 1 of the TPS65185 symbol is placed~~ | **WITHDRAWN 2026-12-01.** TI's pin table lists 11, 13, 20, 38, 39 as N/C. The absent unit holds only no-connects; the schematic is functionally complete. Raised as stop-ship before the datasheet was read — it should not have been. | withdrawn |
| 29 | **R-24 (charge only within the cell's safe temperature) is not implemented.** P1 is a 2-pin connector with no NTC pin; the MCP73831 has no thermistor input and no enable. | A safety gap, not a feature gap: the product is specified to −18 °C and charging Li-ion below 0 °C plates lithium. Recommended fix is a 3-pin connector, an NTC in the pack and a BQ24040-class charger. | proposed |

### Worth doing

| # | Idea | Cost / benefit | Status |
|---|---|---|---|
| 30 | **Two thermistors in parallel on the PMIC's TS pin.** The panel's sensor reaches TS through jumper R29; R18, a 10k NTC on the board, is on the same net. | Parallel 10k NTCs read ~5k, so the PMIC sees a far hotter panel than reality and mis-compensates VCOM and the waveform — the mechanism behind the banding R-01 forbids, and nearly undiagnosable from the symptom. Fix: R18 DNP. **This finding was stated wrongly twice before the net was traced.** | proposed |
| 31 | **IC4 (USBLC6-2SC6) pin 6 floats** — D+ does not flow through the clamp. | Weaker ESD performance on D+. Trivial fix, and it clears the last `pin_not_connected` error. | proposed |
| 32 | ~~Verify U1's exposed pad belongs on the negative rail~~ | **RESOLVED 2026-12-01: correct as drawn.** TI explicitly says do NOT connect the thermal pad to ground; tie it and PBKG to VN with a short wide trace. Now a hard layout constraint. | resolved |
| 33 | **Set R-22's brown-out threshold from LDO headroom, not the cell datasheet.** Two series P-FETs plus RT9080 dropout put the practical floor near a 3.4 V cell. | Costs the bottom 10-15 % of capacity, which the 3.3× margin on R-21 can afford — but it should be a decision, not an EVT discovery. | proposed |

### The big one

| # | Risk | Why it matters | Status |
|---|---|---|---|
| 34 | **The Altium import cannot support a 99 % confidence bar.** All 212 symbols are embedded with no library backing, 63 wire endpoints dangle in space, 765 endpoints are off-grid. | The J1 swap was found only because the panel datasheet forced a check; the same class of error could sit in any of the other 211 symbols and no checker would see it. Three options priced in the review; **Option 1, verify in place, 3-4 days** is recommended. | proposed |
| 35 | **ERC count is a hygiene metric, not evidence.** This pass cut errors 37 → 22 while finding four defects ERC never reports. | Reporting "ERC clean" as gate evidence would be misleading. The gate doc should cite the pin-map audit instead. | proposed |
| 36 | **Do not auto-place PWR_FLAGs on IC pins.** The tool is written and works; running it would drop 15 flags onto the TPS65185's pins with no wires. | A lower ERC number bought with a less readable schematic is exactly the technical debt we have agreed not to create. Held until the Option 1/2 decision. | parked |

### 2026-12-01 — after the TI TPS65185 datasheet

| # | Idea or risk | Cost / benefit | Status |
|---|---|---|---|
| 37 | **R26 and R27 are 0 Ω jumpers where TI specifies resistors** (VEE_DIS→VEE, VPOS_DIS→VPOS). | Unlimited discharge current through those pins. R25/R28 are fine — TI asks only for a connection there. Fit real values in the redraw. | proposed |
| 38 | **The TPS65185 circuit is a faithful TI reference implementation.** Every required decoupling cap present at the right value; feedback and thermistor networks match TI's recommended parts, NTC part number included. | Raises confidence in the rest of the import considerably, and reframes the redraw: the circuit is good, the *file* is the problem. Worth saying out loud so the redraw does not "improve" a correct circuit. | accepted |
| 39 | **Lesson: do not escalate to stop-ship before the datasheet is read.** S1 was called stop-ship on a pin-count gap; the pins were N/C. | Two of five review findings were withdrawn after one datasheet. Cheap to check first, expensive in credibility to retract. Read the datasheet before assigning severity. | accepted |

### 2026-12-01 — the panel interface is already public

| # | Risk | Why it matters | Status |
|---|---|---|---|
| 40 | **The panel pin mapping is already published.** `hardware/EPD-Magnet.kicad_sch` on `main` carries named nets on **35 of 48** J1 pins, and `KartiLabs/sage` is a public GitHub repository. It has been there since the Altium migration. | Ty's decision to keep the interface private is the right policy, but it governs what we *add*, not what is already out. Anyone can derive the panel interface from the repo today. Two paths: accept the existing disclosure, keep E Ink's own document and tables out, and carry on — which is ordinary open-hardware practice; or make `hardware/` private, which ends the repo as open hardware in any real sense. Scrubbing history is a third option and a poor one: it needs a force-push to `main`, which the lifecycle rules forbid, and it does not reach anyone who already cloned. **Small mercy: the published mapping is the Altium convention, which is pairwise swapped from E Ink's, so what is public may well be wrong.** Resolved with #27 — hardware stays public. | **accepted** |

### 2026-12-01 — J1 resolved

| # | Finding | Why it matters | Status |
|---|---|---|---|
| 41 | **WITHDRAWN 2026-12-22: the import was right and this change was the mistake** (`panel-ET047TC1.md` §6). ~~The imported AXE544127 footprint was wrong, and the stop-ship is resolved against us. Panasonic numbers the A4S family sequentially along each row (1-22, 23-44, pin 1 facing pin 23); the import used odd/even alternating.~~ | Not a row swap — a scramble. Built as imported, the panel would have seen supplies on arbitrary pins and would not have survived first power-up. Found from an Ultra Librarian package for the 40-pin AXE540127 and cross-checked against two numbers in Panasonic's own catalogue. **This is the single clearest vindication of redrawing rather than patching: no checker would ever have reported it.** | **withdrawn** |
| 42 | Keep JR10-JR16 and the bring-up meter check anyway. | The convention now comes from E Ink's own drawing, and we have been wrong about it once. The jumpers cost one 0402 each and the meter check costs a minute. This is the connector that destroys panels. | accepted |

### 2026-12-01 — tooling trust

| # | Finding | Why it matters | Status |
|---|---|---|---|
| 43 | **Fusion's interference analysis reported zero overlaps while eight 9.5 mm tubes passed through the panel and the PCB.** The magnet bosses were two-sided extrudes starting at the sketch plane instead of the parting line. Caught by a bounding-box dump, not by the interference tool. | A clean checker result is evidence that *that check* passed, nothing more. For any 3D fit check against the enclosure, compare bounding-box separation per body: nothing in the back-plate group forward of the parting line, nothing in the front group behind it. | **accepted** |
| 44 | The same defect was visible in two rounds of renders as rings over the image, and was twice written off as a transparency artefact. | When something looks wrong in a render, check the geometry before blaming the renderer. | **accepted** |
| 45 | The board was built from the numbers in `pcb-constraints.md` rather than from the enclosure STEP, so it was unaffected. | Working from agreed numbers rather than a binary model kept the two tracks independent when one of them was wrong. Worth keeping as the interface. | **accepted** |

### 2026-12-01 — schematic readability review (Ty)

| # | Finding | Why it matters | Status |
|---|---|---|---|
| 46 | **The generated schematic is not readable by a human.** Every pin carries a net label; components and labels overlap; nothing shows which discrete serves which IC. | Correct netlist, unusable drawing. For the person at the bench the schematic *is* the design. Standard written as `docs/dfm/schematic-style.md`; the sheets must be redrawn to it. **The limitation was foreseen and written down at the time and shipped anyway — that is a choice, not a constraint.** | proposed |
| 47 | **IC1 had 14 pads hanging over the battery cut-out.** Fixed parts were added as obstacles for the packer but never checked against the keep-outs themselves. | Unassemblable board. Fixed and now caught by a pad validator in `gen_pcb.py`. | **resolved** |
| 48 | **S1 and R39 had pads outside the bottom-left chamfer.** The packing regions are rectangles, so the four corner cuts were invisible to them. | Same class: a check that did not exist. The packer now tests every candidate against the real outline polygon. | **resolved** |
| 49 | Both layout defects were visible in a screenshot and invisible to DRC, which reported neither. | Third instance on this project of a checker passing something real. Ty found these by looking. | **accepted** |
| 50 | **Turning the frame off still drains the battery a little.** With the ship switch off, about 12 µA typical is still drawn: the USB diode leaking back through R21, the battery-voltage divider, and the charger. | R-16 asks for under 1 µA. A 1000 mAh cell would still last years on a shelf, so relaxing R-16 to about 20 µA typical is one answer; moving the switch to the battery lead is the other. `docs/dfm/schematic-review.md` §8 | **Ty decides** |
| 51 | **Battery fuse.** #1 accepted "keyed solder pads plus an inline fuse", and there is no fuse in the schematic. | Either a fuse on the board at the battery pads, or a cell pack specified with its own protection. For a sealed product on a kitchen wall we would do both. | **Ty decides** |
| 52 | **About 0.8 mm more depth behind the display**, for the capacitors on the display's own tail. | 10.5 → 11.3 mm against a 12.7 mm limit. `docs/architecture/enclosure-functional.md` §12 | **Done** 2026-12-22 (Ty) |
| 53 | **No 32 kHz crystal**, so the clock drifts between Wi-Fi syncs. | Fine if the frame syncs daily, which it does. Revisit only if it has to turn over at an exact time offline. | proposed |
| 54 | **No voltage rating or dielectric on any capacitor in the schematic.** The panel rails run past ±20 V, and a small X5R part loses much of its value near its rating. | Add rating, dielectric and part number to each before a BOM goes out. | proposed |
| 55 | **A window in the steel plate for the battery**, plus the ribs, snaps and pocket walls that overlap other parts. | `docs/architecture/enclosure-functional.md` §13 | **Done** 2026-12-22 (Ty) |
| 56 | **Foam behind the board and the battery.** | Nothing holds either from behind, so the display is not pressed flat. `docs/architecture/enclosure-functional.md` §13 | **Ty decides** |
