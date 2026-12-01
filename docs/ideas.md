# Ideas, risks and alternatives

Running log. Reviewed at every gate. Each entry: date, one-line cost/benefit, status
(proposed / accepted / parked / rejected + why).

Status counts: **18 proposed**, 0 accepted, 0 parked, 0 rejected.

---

## 2026-12-01 — Concept, stack-up pass

### Blocking / high value

| # | Idea or risk | Cost / benefit | Status |
|---|---|---|---|
| 1 | **P1 (JST S2B-PH-K-S) is ~6.0 mm tall — taller than the entire component cavity.** Replace with keyed solder pads for the cell leads (plus inline fuse). | Removes a part and ~6 mm of z; costs field-replaceability of the battery. Correct for a sealed IP54 5-year DTC product. Keep a DNP JST footprint on EVT boards for bench swaps. | proposed |
| 2 | **J1 (AXE544127) is a board-to-board header, not an FPC socket.** 52 pads, 0.45 mm, two rows. E-paper panels terminate in a bare FPC tail. Either an adapter board is assumed (extra part + height) or the connector is wrong. | Could change board outline and placement. Cannot be resolved without the panel datasheet. **Highest-consequence unknown on the board.** | proposed |
| 3 | **Panel operating temp (0–50 °C listed) conflicts with R-35 (−18 to 38 °C).** A garage in winter is below 0 °C. | Either the environment spec changes, or firmware skips refreshes when cold and the image simply persists (e-paper's own property). The second is nearly free and arguably the honest behaviour. | proposed |
| 4 | **Move the panel datasheet from item 5 to item 0.** It gates the stack-up, the connector, the board outline and the drop strategy, and an official copy probably has to be requested with real lead time. | Costs nothing to start today; costs a re-spin to start late. | proposed |
| 5 | **All 111 footprints are on B.Cu.** The board is already single-sided — on the wrong layer. | Flip to F.Cu before placement work. Cheap now, confusing forever if left (paste stencils, renders, fab notes all read inverted). | proposed |
| 6 | **Two closed outlines on Edge.Cuts** (60 × 126 rounded rect, plus a 44.2 × 68 rect). The second is probably the battery pocket; it may be import debris. | Ambiguous board shape. Must be resolved explicitly rather than inherited. | proposed |

### Worth doing

| # | Idea | Cost / benefit | Status |
|---|---|---|---|
| 7 | **Thin the PCB 1.766 → 1.00 mm.** The imported stackup is an odd asymmetric Altium artifact anyway (0.071 / 1.499 / 0.071). | Free 0.77 mm of drop crush depth; standard 4-layer 1.0 mm is normal pricing at both fabs. | proposed |
| 8 | **Challenge R-20 (1000–2000 mAh).** The budget needs ~1.45 mAh/day; 1100 mAh already gives 3.3× margin on R-21. | Smaller cell = lighter = less drop energy, cheaper, thinner. **But hold until EVT measures sleep current** — that estimate is the one most likely to be wrong by 5–10×. | proposed |
| 9 | **Weighted bezel** (narrow top/sides, deep bottom) instead of a symmetric frame. | Turns the board's 10.8 mm of extra length into the product's look, and gives the buttons and wordmark a home. Free. | proposed |
| 10 | **Magnetic foot = plain ferrous steel, no magnets of its own.** | One part, no magnet cost, cannot be assembled backwards. Matches R-32. | proposed |
| 11 | **Replace S1/S2 (EN/BOOT side-press) with test pads for production.** Already noted in `parts.md`. | Two fewer parts, two fewer enclosure openings (helps IP54), no accidental resets. Keep the buttons on EVT builds. | proposed |
| 12 | **Mid-mount USB-C instead of top-mount.** | Saves ~0.9 mm of z; costs a board cutout and slightly fussier assembly. Not needed if Option A holds at 10.5 mm — park unless the budget tightens. | proposed |
| 13 | **Script the gate numbers.** CI already runs ERC/DRC; have it also diff counts against the baseline table in the gate doc and fail loudly on a regression. | Removes the manual before/after bookkeeping every PR currently needs. | proposed |

### Risks nobody had named

| # | Risk | Why it matters | Status |
|---|---|---|---|
| 14 | **The antenna and the magnets want the same perimeter.** IC1 is at (49.7, 109.1), in a corner; the magnet ring runs around the board edge. The product mounts on a steel door — already the worst Wi-Fi case in the spec. | Steel near a PCB antenna detunes it badly. If setup fails on a fridge, the product fails. Needs settling before routing, not after. | proposed |
| 15 | **The drop budget is a crush-distance problem, not a mass problem.** 120 g at 1.83 m = 2.15 J; stopping in 1.5 mm is 1433 N, in 3.0 mm it is 717 N. | Doubling the corner crush halves the peak force; a 25 % mass cut only removes 25 %. Spend the thickness slack here, not on battery capacity. | proposed |
| 16 | **The brief's risk #2 assumes a glass panel.** The module is 0.682 mm thick, which hints at a thin-glass or plastic substrate. | If it is plastic, the hardest risk in the brief is much smaller than assumed — and the enclosure can be lighter and cheaper. If it is thin glass, it is *more* fragile than a thick one. Either way the premise is currently unverified. | proposed |
| 17 | **~30 footprints sit outside the board outline** (x > 60) from the Altium import. "111 parts placed" overstates the real placement; only ~75 are inside. | Changes the effort estimate for item 3 and the DRC noise floor. | proposed |
| 18 | **Magnet pull force is calculated, not measured.** Every derating in the estimate is a textbook figure and they compound in one direction. | Cutting an enclosure around a calculated pull force is the expensive version of this mistake. A bench fixture is an afternoon. | proposed |
