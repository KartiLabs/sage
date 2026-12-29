# To do

Where things stand on 2026-12-22, across Sage, Puck, scott and karti.co. Tick things off here as they get done.
Starting a new Claude session? Point it at this file and `docs/gates/01-concept.md`.

## 1. Merge these, in this order (Ty)

- [ ] [sage#15](https://github.com/KartiLabs/sage/pull/15): side openings moved to the left. Use "Create a merge commit"
- [ ] [sage#16](https://github.com/KartiLabs/sage/pull/16): schematic fixes, deeper case, snaps, foam, and this list. Use "Create a merge commit"
- [ ] [karti.co#15](https://github.com/KartiLabs/karti.co/pull/15): Karti Frame page and 3D model. Does not go live by itself
- [ ] [puck#3](https://github.com/KartiLabs/puck/pull/3): all of Puck. It is a draft, so mark it ready first
- [ ] [scott#7](https://github.com/KartiLabs/scott/pull/7): two schematic rules from the Puck grades
- [ ] Deploy karti.co after its PR is merged

**Do not merge [sage#14](https://github.com/KartiLabs/sage/pull/14) as it is.** See section 3.

## 2. Set up the laptop

- [ ] Pull or clone `sage`, `puck` (was `scott-training`), `scott` and `karti.co`
- [ ] Copy the display datasheet PDF into `sage/docs/private/` by hand. It is confidential and this repo is public, so
      git ignores that folder. Never commit it
- [ ] KiCad 10, Fusion with the KartiFusion add-in, and the `karti` plugin
- [ ] On the old computer, save any of the open Fusion documents worth keeping

## 3. Sage: next work

- [ ] **Redo sage#14 on top of sage#15 and #16.** It is the 2026-12-03 cleanup that makes the schematic easier to read
      (overlaps 77 to 36, no `n_` names on the drawing). It conflicts with #16 in sheets 01 to 03, the board file and
      `hardware/design/sheet02_mcu.py`. Do not settle the conflicts by hand in the KiCad files: bring over the changes to the
      tools and design tables, then run the generator again. Must keep: ERC 0, the same 8 accepted DRC errors, and the
      netlist from #16, above all J1's pin numbering and U4's supplies
- [ ] Route the board. Nothing is routed yet
- [ ] Ship switch pad: the switch slides and the silicone over it cannot (`docs/architecture/enclosure-functional.md` §13)
- [ ] Light pipe: there is no LED behind it
- [ ] 1° draft for molding, and ribs from 0.8 to 0.7 mm (`enclosure-functional.md` §9)
- [ ] Bring the native Fusion file up to date. The case changes were made on the STEP files (`mechanical/README.md`)

### Decisions (Ty)

- [ ] **Cost is over target:** about $59 landed against $30 to $35 (`docs/cost/estimate.md`). Suggested: get a volume
      quote for the display first, then settle the price
- [ ] **Off current.** About 12 µA with the ship switch off, R-16 asks for under 1 µA. Suggested: relax R-16
- [ ] **Battery fuse.** There is none. Suggested: add one and buy a cell with built-in protection
- [ ] **Foam grade** (`enclosure-functional.md` §14)
- [ ] Pass gate 01 when the list in `docs/gates/01-concept.md` is done

### On the bench (Ty)

- [ ] Before the first display is plugged in, check J1's ground pins against it with a meter
- [ ] Check which way the ship switch's knob sits for ON (`docs/architecture/pcb-constraints.md` §7)
- [ ] Print the case as a fit check, in MJF nylon. Resin snaps may crack
- [ ] Magnet pull and slip on a real fridge, with the windowed steel plate. Check the plate's stiffness too
- [ ] Drop test: look for the board touching the capacitors on the display's ribbon, which have 0.2 mm to spare

## 4. Puck

- [ ] Order the boards and parts (Ty). Files and steps: `projects/01-puck/docs/architecture/release-rev-a.md` in the Puck repo
- [ ] Print one case and the stand-in board, and buy the inserts and screws (Ty)
- [ ] Build one with the work instructions and write down what was wrong or unclear
- [ ] Weigh it. About 20 g in the hand is worked out from the CAD
- [ ] Bluetooth range test once the nRF52840 DK arrives. The test program is not written; ask for it
- [ ] Firmware. There is none yet
- [ ] Work out how the screw holes are sealed
- [ ] Pass gate 01 (Ty)

## 5. scott and karti.co

- [ ] After scott#7 merges, close lessons L-007 and L-008, then add rules for L-009 to L-011
- [ ] New lesson: take a connector's pin numbers from the mating part's own drawing, and check for a mirror image
- [ ] New lesson: check enclosures for overlaps, parts that stick out and snaps that hold, as `tools/check_overlaps.py` does
- [ ] Write up how scott improved, once Puck's first version is done
- [ ] Karti Frame page: "Where it stands" still says the ribbon needs sorting out. That is done, and routing is next
