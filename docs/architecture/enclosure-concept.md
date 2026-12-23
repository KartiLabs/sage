# Enclosure concept — Karti Frame (stage 1)

Status: **concept form only, 2026-12-01.** Built in Fusion to the envelope agreed in
[`stack-up.md`](stack-up.md) (Option A, co-planar battery) with the panel figures confirmed in
[`panel-ET047TC1.md`](panel-ET047TC1.md).

> **This is a concept render. It is not evidence that anything fits.**
> The model is an outer envelope and a magnetic foot. There is no PCB in it, no panel, no battery, no
> cover lens, no FPC, no magnets, no ribs and no wall sections. Nothing here has been checked against a
> real part, and the renders cannot tell you whether the electronics fit, whether the panel is supported
> the way E Ink requires, or whether the thing survives a drop. Its only job is to let Ty judge the look
> and the proportions before the functional model is built. The two open verification items at the end of
> this document (board height, magnet placement) are **not answered** by this stage.

---

## 1. What is modelled

| Modelled | Not modelled |
|---|---|
| Outer envelope 70.0 × 122.0 × 10.5 mm, R3 corners | PCB, panel, battery, cover lens, FPC |
| Image opening at the panel's true active area, in its true position | Magnets, yokes, magnet pockets |
| Front shell / back plate split and its seam | Ribs, bosses, screw columns, snap features |
| Two buttons, one LED light pipe, USB-C and slide-switch openings | Gaskets, seals, light-pipe internals |
| Wordmark, back label panel, repo mark | Wall thickness, draft, any mouldable detail |
| Magnetic foot, as one bent steel part | Button mechanism, switch actuator |

Files: [`mechanical/concept/karti-frame-concept.f3d`](../../mechanical/concept/karti-frame-concept.f3d)
and `.step`. Renders in [`mechanical/render/`](../../mechanical/render/).

---

## 2. Proportion — the weighted picture mat

The envelope comes straight from the stack-up; the bezel split is the panel's own asymmetry turned into
the product's face.

| | Value | Where it comes from |
|---|---|---|
| Outer | 70.0 × 122.0 × 10.5 mm (11.3 since 2026-12-22) | `stack-up.md` §7 |
| Active area | 58.32 × 103.68 mm | ET047TC1 datasheet |
| Top bezel | 4.40 mm | panel's 1.9 mm far border + 2.5 mm to the outer face |
| Side bezel | **5.84 mm** | exact centring, (70 − 58.32)/2 |
| Bottom bezel | **13.92 mm** | the remainder; carries the panel's ~9.6 mm FPC border |
| Outer corner radius | 3.0 mm | |
| Front face edge | R0.6 mm | crisp, so the face reads as a mat |
| Back edge | R1.5 mm | soft against a fridge door |

`stack-up.md` quotes 5.8 and 13.9; the model uses the exact 5.84 / 13.92 that fall out of centring the
panel. The difference is bookkeeping, not a design change.

The deep bottom bezel is the whole idea: it is where the panel's wide driver border already had to go, so
the controls and the wordmark live there instead of intruding on the image. Head-on the frame reads as a
mat, not as a tablet.

## 3. Parting line and shell split

The split is at **7.5 mm from the front face** — a deep front shell (the frame proper) closed by a 3.0 mm
back plate. Consequences, all deliberate:

- The seam lands 1.5 mm forward of the back radius tangent, on the straight part of the side wall. It is a
  crisp line low on the side, not a feature across a visible face (`karti-industrial-design`).
- Both halves get a 0.2 mm chamfer at the seam, so it reads as a 0.4 mm shadow line rather than a gap.
- **Assembly is single-direction:** lens, panel, PCB and battery all drop into the front shell from behind,
  then the back plate closes it. That is the right answer for DFA and it is why the split is here.
- The back plate carries the magnets, and is the part that can be a flat datum for the panel if the moulded
  front shell turns out not to be flat enough (the risk `panel-ET047TC1.md` §2.1 raises).

## 4. Controls, ports and markings

All openings are on **one face — the bottom edge**. That keeps the sides and back unbroken, which is both
the minimalist read and the cheapest IP54 story: one sealed face instead of three.

| Feature | Size | Position |
|---|---|---|
| Buttons ×2 | ⌀5.0 mm, 0.4 mm proud, R0.3 top | front, X ±9.0, 8.6 mm above the bottom |
| LED light pipe | ⌀1.6 mm, flush (−0.05 mm) | front, centred between the buttons |
| USB-C opening | 9.0 × 3.2 mm | bottom edge, centred |
| Ship-mode slide switch | 6.0 × 2.2 mm | bottom edge, X +21.0 |
| Wordmark `KARTI` | 2.4 mm cap, 0.25 mm deboss | front, bottom bezel, centred |
| Label panel | 44 × 24 mm, 0.3 mm deboss | back, for ratings / FCC / WEEE / serial |
| `karti.co/frame` | 2.5 mm, 0.25 mm deboss | back, below the label panel |

Buttons are proud rather than recessed so they are findable by touch on a fridge door, which is how the
product is actually used. The light pipe is flush rather than proud, because it is the only opening on the
front face and flush is easier to seal.

**The USB-C position is a real decision, not a default.** Bottom-edge means the cable hangs straight down
on a fridge and the sides stay clean, but it collides with the desk stand — solved here by raising the
frame 12 mm on the foot and putting a cable channel through it (§5). The alternative is a right-side port,
which removes the stand conflict entirely but breaks the clean side and gives IP54 a second face to seal.
**Recommendation: keep it on the bottom edge.** It constrains the PCB — J3 must sit on the board's bottom
edge — so the PCB track should know now.

## 5. Magnetic foot (R-32)

One part, plain ferrous steel, no magnets of its own, held by the frame's own magnets — as agreed.

| | Value |
|---|---|
| Material | 1.5 mm plain ferrous steel, one 105° bend |
| Base | 66 × 60 mm, entirely behind the fold |
| Riser | 56 × 80 mm, leaning 15° back, R10 top corners |
| Locating shelf | two 14 × 6 mm tabs at X ±(14–28), 12 mm above the base |
| Cable channel | 28 mm clear between the tabs, under the USB-C opening |
| Volume (Fusion) | 13,053 mm³ → **~102 g** at 7.85 g/cm³ |

The fold is at the **front** edge of the base, so the base sits entirely behind and under the frame and is
invisible head-on. The frame's bottom edge rests on the two tabs rather than on the base, which is what
creates the cable clearance; the magnets carry the load, exactly as they do on a fridge door.

### Tipping — calculated, not measured

Treating frame + foot as one rigid body, with a **120 g frame estimate** and the modelled steel:

| Direction | Tipping edge | Limit | R-32 needs |
|---|---|---|---|
| **Forward** (onto its face) | the fold line | **18.4°** | 15° |
| Backward | base rear edge, 60 mm back | 41.0° | 15° |
| Sideways | base edge, ±33 mm | 33.5° | 15° |

Combined centre of mass sits 49.9 mm above the desk and 16.6 mm behind the fold line. **Forward is the
limiting direction** and the margin is 3.4°, which is not large. At a 150 g frame it falls to 17.1°, so the
conclusion survives a 25 % mass error but not much more.

Every number here is calculated from the modelled geometry and an estimated frame mass. **Nothing has been
measured.** If more forward margin is wanted the base can be extended ~10 mm forward of the fold, at the
cost of a visible steel lip in front of the frame — a look-versus-margin trade for Ty, not for me.

## 6. CMF

| Role | Spec |
|---|---|
| Front shell, back plate, buttons | PC/ABS, moulded-in colour, light matte (VDI 24–27) |
| Colourways | Mist `#F2EEE6` (rendered), Forest `#2F4A3A`, Night `#1A2029` |
| Accent | Ember `#C2602C` on the LED light pipe only — one accent, one part |
| Image surface | the panel itself; the mat opening is the active area exactly, so the panel's 1.89 mm side borders stay hidden under the mat |
| Foot | plain steel, satin; no plating decision yet (it must stay ferrous and it will be handled) |
| Markings | moulded-in `>PC+ABS<` inside; label panel and repo mark on the back |

Mist is rendered as the lead because it makes the frame read as a paper mat and matches the panel's own
white state. Forest is shown as the alternate.

## 7. Carried into stage 2

These are open and this stage does not answer them:

1. **Board height.** The envelope is 122 mm only if the PCB comes down to ≤ 118 mm (`stack-up.md` change
   #8). Whether the board outline and the panel can coexist at 122 mm given the FPC fold is a stage-2
   check. If it cannot, the envelope grows to 130 mm and the bottom bezel becomes 21.4 mm.
2. **Magnet placement.** Whether 8 magnets can satisfy the ≤ 2.0 mm component-height rule and the 15 mm
   antenna keep-out *at the same time* is unresolved, and the holding-force chain is textbook deratings
   leaning one way.
3. **Drop strategy** (R-33), **IP54**, wall sections, draft and ribs — none of it is in this model.
4. **Cover lens** material and bonding.
5. Foot finish and whether the tabs are lanced from the riser or formed separately.

## 8. The sample image

`mechanical/assets/epaper-sample-540x960.png` is generated, not a photograph: 540 × 960 native, reduced to
the panel's 16 grey levels with Floyd–Steinberg dithering, tinted Night-on-Mist. It exists so the renders
show a plausible panel instead of a grey rectangle. It is not a UI mock-up and implies nothing about
firmware.
