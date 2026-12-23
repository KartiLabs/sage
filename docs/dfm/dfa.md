# DFA review — Karti Frame

Date: 2026-12-01. Against the stage-2 functional model
([`enclosure-functional.md`](../architecture/enclosure-functional.md)). Method:
`karti-dfa-review`. Times are relative seconds, not measured on a line.

**Result: T = 179 s, N_min = 18, E = 30.3 %.** Above the EVT target (20 %) and at the DVT target (30 %).
The headline is misleading on its own — see §4.

---

## 1. Assembly list

Order is front shell face down, everything inserted from one direction. "Min?" is the
theoretical-necessity test: moves relative to assembled parts, or must be a different material, or must
be separate for assembly or service.

| # | Part / operation | Qty | Function | Min? | Handling | Insertion | Est. s |
|---|---|---:|---|---|---:|---:|---:|
| 1 | Front shell | 1 | frame, bezel, all openings | **Y** | 1.5 | 0 | 1.5 |
| 2 | LED light pipe | 1 | R-17 status indicator | N | 2.5 | 3.0 | 5.5 |
| 3 | Cover lens | 1 | E Ink protective plate | **Y** | 2.5 | 4.0 | 6.5 |
| 4 | OCA bond film | 1 | lens-to-panel | N | 2.0 | 3.0 | 5.0 |
| 5 | Panel ET047TC1 | 1 | the display | **Y** | 3.0 | 4.0 | 7.0 |
| 6 | PORON support pad | 1 | flat, non-twisting panel support | **Y** | 2.0 | 3.0 | 5.0 |
| 7 | *route + fold the FPC* | — | panel interconnect | — | 0 | 10.0 | 10.0 |
| 8 | PCB assembly | 1 | all electronics | **Y** | 2.0 | 2.5 | 4.5 |
| 9 | *mate FPC to J1* | — | 0.4 mm pitch, 44-way | — | 0 | 4.0 | 4.0 |
| 10 | Pouch cell | 1 | energy | **Y** | 2.5 | 4.0 | 6.5 |
| 11 | *solder 3 cell leads (B+, NTC, B−)* | — | no connector, height-limited | — | 0 | 25.0 | **25.0** |
| 12 | Steel yoke / stiffener | 1 | magnet keeper, flat datum, stiffener | **Y** | 1.5 | 2.0 | 3.5 |
| 13 | Magnet ⌀10 × 2 N52 | **8** | R-31 retention | **Y** ×8 | 3.5 | 4.0 | **60.0** |
| 14 | Back plate | 1 | closes, carries magnets | **Y** | 1.5 | 3.0 | 4.5 |
| 15 | Perimeter gasket | 1 | IP54 seam | **Y** | 2.0 | 4.0 | 6.0 |
| 16 | Side actuator, silicone | 1 | 2 buttons + switch + seal | **Y** | 2.0 | 3.0 | 5.0 |
| 17 | M2 × 6 screw | 2 | retention, service | N | 1.5 | 6.0 | **15.0** |
| 19 | Foam pads and strips (added 2026-12-22, not in the totals below) | 7 | hold the board and cell from behind | N | 1.5 | 1.5 | 21.0 |
| 18 | Rating label | 1 | markings, compliance | N | 1.5 | 2.5 | 4.0 |

Magnets are scored 3.5 s handling because they attract each other, attract steel tooling, and **polarity
matters** — every one must go in the same way round or the frame will not hold.

## 2. Score

```
N_min = 18      (1 shell + lens + panel + pad + PCB + cell + yoke + 8 magnets + back plate + gasket + actuator)
T     = 179 s
E     = 3 x 18 / 179 = 30.3 %
```

Counting all 8 magnets toward `N_min` is what the method says — each is a necessary different-material
item — but it flatters the result. Treating the magnet set as one functional item gives N_min = 11 and
**E = 18.5 %**, which is the more honest read of where this design actually is. Both are recorded so the
number cannot be quoted selectively later.

## 3. Ranked simplifications

| # | Change | Saves | Decision |
|---|---|---:|---|
| 1 | **Ship the 8 magnets pre-bonded to the yoke plate** as one sub-assembly. The back plate's pockets become locating features only | **−55.5 s**, −8 line items, removes every polarity error | **Accepted** |
| 2 | **Hot-bar the 3 cell leads** against a fixture instead of hand soldering, with pre-tinned cell tabs | −17 s | **Accepted**, needs a fixture at PVT |
| 3 | **Delete the two M2 screws.** 6 snaps plus ~96 N of magnet-to-yoke clamping (calculated) already hold the plate | −15 s, −2 parts, −2 holes to seal | **Accepted, conditional on the drop test.** Keep the bosses in the tool so they can be reinstated |
| 4 | **Merge the perimeter gasket and the side actuator into one silicone part** | −5 s, −1 part, **and no side-action slide in the front-shell tool** | **Accepted** — see below |
| 5 | **Delete the separate LED light pipe**: extend the lens down to Y 1.0 with a printed opaque border and a clear ⌀1.6 window | −5.5 s, −1 part | **Accepted, conditional on #3** — the lens cannot extend past the screw bosses while they exist |
| 6 | Moulded FPC channel with a pre-formed fold crease and a lead-in chamfer at J1 | −5 s | Accepted |
| 7 | Laser-mark the rating label instead of applying one | −4 s, −1 part | Accepted |

**Why #4 matters beyond its 5 seconds.** The three side openings sit at Z −2.9 to −6.3, above the
parting line at −7.5, so as modelled they need a **side-action slide** in the front-shell tool. Running
them down to the parting line instead lets the two tool halves form them for free, and the merged
silicone part's flange covers the resulting notch in the seam — which is the part that has to be there
anyway. At 1 000 units in the first year, one avoided slide is real money against a $30–35 landed cost.

### After the accepted changes

```
T     ~= 81 s     (-55 %)
N_min = 9
E     = 3 x 9 / 81 = 33.3 %
```

E barely moves — from 30.3 % to 33.3 % — because consolidation removes "necessary" parts from the
numerator as fast as it removes seconds from the denominator. **The assembly time halving is the real
result**; E is a weak signal once a design is already mostly necessary parts. Recorded here so the gate
doc does not read the small E change as "no improvement".

## 4. Rules checked

| Rule | Status |
|---|---|
| Assembly from one direction | **Pass.** Everything drops into the front shell face-down; the product is never flipped |
| One fastener type and size | **Pass**, and after #3 there are no fasteners at all |
| Self-locating | **Pass.** PCB located by 5 side ribs and the end walls; yoke located by the magnet bosses; back plate by 6 snaps |
| Poka-yoke | **Partial.** The PCB's 10 mm corner chamfers are symmetric, so it can go in rotated 180°. **Action: make one chamfer 6 mm** so the board only fits one way. Magnet polarity is fixed by simplification #1 |
| No cable routing in final assembly | **Fail — the FPC route and the three soldered cell leads are 39 s, 22 % of the build.** Inherent to a phone panel with a 106 mm tail and a connector deleted for height. #2 and #6 reduce it; nothing removes it |
| Service access | **Pass.** Back plate releases with a thin tool at the seam. ~96 N of magnet clamping to overcome — firm but intended |
| Fragile parts late | **Fail.** The glass panel goes in at step 5 of 18 and is exposed for the rest of the build. Unavoidable given face-down assembly; needs a protective film until final test |

## 5. Carried to the gate doc

- EVT target E ≥ 20 %: **met** (30.3 %, or 18.5 % on the conservative count — the conservative count is
  marginal and simplification #1 fixes it).
- DVT target E ≥ 30 %: met on paper; re-score after the accepted changes are modelled.
- Biggest single risk to assembly cost: **the FPC and the soldered cell leads**, not the enclosure.
