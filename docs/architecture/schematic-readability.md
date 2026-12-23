# Schematic readability — what "readable" means, and how it is measured

**Goal (Ty, 2026-12-02): the schematic that comes out of the generator is an easily readable piece.**
Not a drawing that becomes readable after someone opens KiCad and fixes it — one that is readable
when the generator puts it down.

This document is the specification the generator is held to. Every rule in §3 exists because of
something measured in the drawing as it stands today, and every rule says how it is checked. Nothing
here is a matter of taste that cannot be counted.

Related: `docs/architecture/schematic-redraw-plan.md` (how the sheets came to exist),
`docs/dfm/schematic-review.md` (the review that triggered the redraw).

---

## 1. Why this document exists now

On 2026-12-01 Ty hand-finished the three sheets in KiCad and committed them (`48ebc01`) as an
example of what the drawing should look like. Four minutes later `a2ca49b` restored all three sheets
byte-for-byte to their pre-format state, and `karti.yml` was set to `schematic_source: hand` in the
same commit — so the generator has been switched off ever since, guarding a file that no longer held
the hand work.

Two things were learned from measuring that example rather than reading its commit message:

**The hand pass was small.** Across all three sheets it changed six block borders, by 3.8 to
19.1 mm, five of them by extending the left edge. Rectangle counts, text counts, symbol counts and
the overall layout were otherwise unchanged. Everything the commit message describes — notes beside
their circuits, SHEET CONNECTIONS in the corner, blocks as a titled grid — the **generator was
already doing**, from commits `97e8dea`, `fc1d26e` and `9c3c847` earlier that same evening.

**So the hand pass could never have fixed the real problem.** Widening six boxes does not fix a
column of eleven net labels printed on 2.54 mm centres. The defects that make these sheets hard to
read are generator decisions, and they can only be fixed in the generator. That is the same
conclusion Ty reached from the other direction, and it is what this document is for.

The corollary matters as much: **hand-editing the drawing is not how readability gets fixed here.**
It cannot survive regeneration, it is invisible in review (a KiCad save rewrites all three files in
its own serialisation — `48ebc01` added 23,000 lines without changing the circuit), and it is how
five connections and a diode orientation were silently lost. See §4.

---

## 2. The state being fixed, measured

Taken from `hardware/0*.kicad_sch` as of `ba6707c` (PR #8 merged; it renamed two nets on
02-mcu, which is why `internal_names` there reads 11 and not the 13 first measured at `104d9a2`):

Measured by `tools/check_readability.py`, which is the authority for these numbers:

| | 01-power | 02-mcu | 03-epd |
|---|---|---|---|
| frame area covered by blocks | 34 % | 29 % | 38 % |
| blocks / net labels | 19 / 49 | 8 / 80 | 9 / 121 |
| label pairs stacked closer than 3.81 mm | 9 | 35 | 46 |
| labels still carrying the internal `n_` prefix | 8 | 11 | 25 |
| blocks sharing a title with another block | 1 | 0 | 0 |
| note boxes drawn with a double border | 2 | 0 | 0 |

All 90 crowded pairs sit at **exactly 2.54 mm** — none closer, none in between. That is one
generator constant, not a scatter of near-misses, which is why R1 is cheap to fix and worth
fixing first.

Two thirds of every sheet is blank while the contents are crowded. That is the shape of the whole
problem: the generator spaces *within* a block as tightly as the grid allows and spaces *between*
blocks as loosely as the frame allows, which is exactly backwards.

Read the PDF at print size and the same three things dominate:

1. **IC1's pin labels are a smear.** Eleven labels down the left of the ESP32 module
   (`EPD_DB0 … EPD_XCL`) and twelve down the right (`IO35 … IO48`) on 2.54 mm centres, at 1.27 mm
   text height. There is no white between rows. Same defect at U4 and at the EPD data bus.
2. **Text sits on top of graphics.** Pin names inside the AP2112K bodies at IC3 and IC5; `PSRAM`
   printed vertically through the module body across its pin names; `GND SW2 KMS2xxGP PREV` piled
   on itself at the button block.
3. **The page order is not the circuit order.** On 01-power the signal runs USB-C → ESD → charger →
   battery → load switch → regulators, but on the page the battery is bottom-centre, the two load
   switches are at opposite ends of the bottom row, and the regulators sit between them.

Lesser, but all real: two different note boxes both titled `IC2 NOTE`; note boxes drawn with a title
border *and* an inner border; the test-point strip leaving two orphans on a ragged second row; a
`PWR_FLAG` box 100 mm wide holding two items.

---

## 2a. Where it stands after the reflow (2026-12-03)

`schematic_source` is `generated` again and the committed sheets ARE a generator run, so
these are the numbers on the drawing in this repo, not on a scratch copy.

| | 01-power | 02-mcu | 03-epd |
|---|---|---|---|
| labels still carrying `n_` (R6) | 0 | 0 | 0 |
| blocks sharing a title (R5) | 0 | 0 | 0 |
| note boxes with a double border (R9) | 1 | 0 | 0 |
| label pairs closer than 3.81 mm (R1) | 9 | 35 | 46 |
| frame area covered by blocks (R3) | 31 % | 27 % | 37 % |

Overlap, counted as one number over one registry of everything drawn:

| class | before | after |
|---|---|---|
| symbol/text | 24 | 2 |
| border/content | 21 | 1 |
| text/text | 8 | 7 |
| wire/symbol | 11 | 11 |
| wire/text | 4 | 6 |
| wire/wire | 7 | 7 |
| symbol/symbol | 2 | 2 |
| **TOTAL** | **77** | **36** |

ERC 0, DRC unchanged (8 accepted items), connectivity identical to the previous drawing at
138 nets and 516 pin connections.

**What is NOT fixed, and why.** `wire/symbol` (11), `wire/wire` (7) and `wire/text` (6) are
all routing, and routing here has no global view: a wire picks a corner from what exists at
that moment and cannot know what will be drawn later. Making the elbow chooser avoid symbol
bodies does work - it takes wire/symbol to 7 - and it shorted `n_LED` into `ADC_BATT`,
because a later wire then ended on the moved one. A jog was added for exactly that case and
could not rescue it either; that corner of 02-mcu has no clear path. These need a router
that can backtrack, which is a bigger piece of work than a better local rule.

R3 is a measurement problem as much as a layout one. Content already spans 96 % of the
width and 91 % of the height of 01-power - the page is not empty, the blocks are far apart
inside it. Coverage as "sum of block areas over frame area" can only be raised by making
blocks bigger, and the pin pitch inside them is fixed at 2.54 mm by the symbols. Either the
blocks pack tighter onto a smaller sheet, or R3 is asking the wrong question.

R1 is stricter than the complaint that prompted it. Labels sit at the pin pitch, 2.54 mm,
and a 1.27 mm glyph is 1.52 mm tall - so they are close but they do not overlap. Fixing R1
means fanning stubs out to a wider pitch, which is routing again.

---

## 3. The rules

Each rule is checkable. Where the generator already accumulates the evidence, the existing
accumulator is named — several of these are collected today and then never gated on.

### R1 — Stacked labels get 3.81 mm, never 2.54 mm
No two net labels sharing a column may sit closer than **3.81 mm** (1.5 grid units) centre to
centre. 90 pairs violate this today, every one at exactly 2.54 mm, so this is one uniform generator
choice and not a scatter of collisions.
*Check:* group labels by x and rotation, report any adjacent pair under 3.81 mm. **Gate: zero.**

### R2 — A block box fits its contents, plus 2.54 mm, and no more
The box is derived from the bounding box of what is in it, not chosen and then filled. Too narrow is
the defect Ty fixed by hand six times; too wide is the `PWR_FLAG` box and the empty lower half of
`UART HEADER`.
*Check:* for each block, `box == contents_bbox + 2.54 mm` on every edge, ±0.5 mm. **Gate: zero
deviations.** `EXTENT` already carries the data.

### R3 — The frame is 55–80 % covered
Below 55 % the reader's eye travels further than the circuit does. Above 80 % the blocks stop
reading as separate. Today: 29–38 %.
*Check:* sum of block areas over frame area. **Gate: inside the band.**

### R4 — Page order follows signal order
Blocks are placed left to right, top to bottom, in the order the signal actually flows, and a block
that feeds another is never to the right of it on the same row.
*Check:* `FLOW_REPORT` already computes this and nothing reads it. **Gate: zero inversions**, or a
named exception per block in the layout table.

### R5 — No two blocks on a sheet share a title
`IC2 NOTE` appears twice on 01-power. A title that does not identify is not a title.
*Check:* titles are unique per sheet. **Gate: zero duplicates.**

### R6 — A label on the drawing is the net's name, with no internal prefix
44 labels print as `n_*` today. The `n_` prefix is an artefact of how nets are keyed in the design
tables; it should never reach paper. A reader seeing `n_CC1` and `CC1` cannot know they are one net.
*Check:* no label matches `^n_`. **Gate: zero.**

### R7 — Text never overlaps graphics or other text
Reference, value, pin name and net label must not intersect a symbol body or each other.
*Check:* `TEXTOVL` and `BOXOVL` already accumulate this. **Gate: zero.**

### R8 — A bookkeeping strip is one full band, or it is a grid
Test points and PWR_FLAG are inventory, not circuit. They get one band at the bottom of the sheet,
filled across its full width, and if the count does not fill a row they wrap into a **rectangular
grid** — never one full row plus two orphans.
*Check:* items per row are equal to within one. **Gate: zero ragged rows.**

### R9 — A note sits beside what it explains, in one border
A note box is drawn with a single border. It is placed so that its nearest edge is within **40 mm**
of the block it names, and no other block lies between them.
*Check:* distance from note to named block; count of borders per note. `NOTES_DROPPED` already
exists. **Gate: zero notes beyond 40 mm, zero double borders.**

---

## 4. How hand formatting survives regeneration

This is the part that has to be settled before any of §3 is worth building, because it is the
mechanism that failed on 2026-12-01.

**A generated drawing and a hand-edited drawing cannot both be the source.** The present compromise
— freeze the sheets, switch the generator off — keeps the drawing but gives up the generator, and
with it gate 5, which has read `NOT MEASURED` ever since. The sheets are frozen in the state §2
measures, and nothing checks them.

The repo already has the answer, on the board side. When the silkscreen needed positions a
generator could not infer, the positions did not go into `EPD-Magnet.kicad_pcb` — they went into the
`SILK` table in `hardware/design/placement.py`, and `gen_pcb.py` honours them and **reports when it
has to move one**. The table is reviewable, it survives every regeneration, and a label that cannot
be placed is a build message rather than a silent drift.

The schematic now works the same way. **`hardware/design/layout.py` exists** (2026-12-02): per
sheet, the block `ORDER` and each block's `ANCHOR`, consumed by `gen_schematic.py`.

- The table was **emitted by the generator** (`--emit-layout`), not transcribed into it, so its
  first version is by construction the drawing that already existed. Adopting it changed the output
  in zero bytes across all four files. Every later diff is a composition decision somebody made.
- Every disagreement is **named**: a block listed that no longer exists, a block present that is not
  listed, an anchor that moves a block and by how far. An anchor off the paper is the one thing
  refused, and that is reported too, saying the drawing no longer matches the table.
- A stale table **fails the run** (exit 1). `--emit-layout` is how you settle it.

What this does *not* yet do is flip `schematic_source` back to `generated`. The committed sheets are
hand-owned and post-processed — `add_power_flags.py` rewrites `in_bom` — so they are not byte-equal
to a fresh generation and never will be, and PR #8 is in flight against two of them. Flipping is a
one-line change once that lands.

Meanwhile `tools/check_regen.py` closes the gap that made this a stalemate. It regenerates into a
**throwaway copy** of the repo and compares, so the committed drawing is never touched and the
question actually worth asking still gets answered on every push: do the tables still reproduce the
drawing, and does `layout.py` still describe it? Today: **140 nets, 522 pin connections, identical
connectivity, zero unexplained differences**, and the regenerated sheets measure identically to the
committed ones on every rule in §3 that is measured.

The false choice was "lose the hand work" or "check nothing", and check-nothing had won since
2026-12-01. Regenerating into a copy was always the third option.

---

## 5. Order of work

Deliberately sequenced so that each step is reviewable on its own and none of them is "rewrite the
generator".

1. **Measure, do not fix — done.** `tools/check_readability.py` measures R1, R5, R6 and the
   double-border half of R9 against the sheets as they are, without regenerating anything, and
   names R2, R4, R7, R8 and the rest of R9 as **not measured** on every run. It is a **ratchet**,
   not a spec gate: the counts in §2 are written into it as a baseline, a count going up fails as a
   regression, and a count going *down* also fails — with instructions to write the better number
   in, so an improvement cannot be quietly given back. It passes on today's drawing, so it is a
   real gate from the day it lands rather than a report nobody must act on.

   Both directions were proved before it was trusted: injecting one label 2.54 mm under another
   turned 9 into 10 and failed; renaming one `n_CC1` turned 8 into 7 and failed asking for the
   baseline to be lowered.
2. **R6 and R5** — label naming and duplicate titles. Both are in the design tables, not the layout
   engine, and neither moves a single coordinate.
3. **`layout.py` and the round trip — done.** Block order and anchors come out of the generator
   into a table, and `check_regen.py` proves on every push that regenerating still gives identical
   connectivity. Five guard paths were proved before any of it was trusted: a listed block that is
   gone, a present block that is unlisted, a moved anchor, an off-paper anchor, and a stale table
   failing the run. §4 has the numbers.
4. **R1, R2, R7** — the spacing rules. These are the ones that actually make the drawing legible,
   and they are safe to attempt only once step 3 can prove a regeneration changed no connections.
5. **R3, R4, R8, R9** — packing, flow order, strips and notes. The layout work proper.

`gen_sheet()` is 1,647 lines of one function with 17 module-level accumulators. Step 3 is where that
gets broken up, because it is where it has to be touched anyway — not as a separate tidy-up.

---

## 6. What this document does not claim

The numbers in §2 are from parsing the `.kicad_sch` files and from reading the exported PDF at
110 dpi. They describe spacing, coverage and naming. **No number here says the drawing is correct**
— connectivity is `verify_netlist.py`'s job and ERC's, and a perfectly legible sheet can still be
wrong. Readability and correctness are separate gates and neither substitutes for the other.
