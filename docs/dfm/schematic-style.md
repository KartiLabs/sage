# Schematic style

> The house standard now lives in the **`karti-schematic`** skill (scott repo), so every future
> project starts with it. This page is kept as the record of how Sage came to need it, and of the
> specific defects behind each rule.

A standard the schematic must meet, not a preference. Written 2026-12-01 after the first
generated schematic failed it.

## Why this exists

The generated schematic attached every pin to a net label. It was correct — the netlist
reconciles to zero unexplained differences against the import — and it was unreadable. Ty's
review: *"Every point is attached to a net and components and nets are overlapping… Being able to
troubleshoot this board and understand what discrete components belong to what resource is a
mess."*

The cause was not an oversight. A label-driven sheet is trivial to generate, the limitation was
foreseen, it was written down at the time, and it was shipped anyway. **A limitation you predict
and ship is a choice, not a constraint.**

For the person at the bench with a meter, the schematic *is* the design. Correct and unreadable
is not correct enough.

## The rules

1. **A discrete is drawn beside the resource it serves and wired straight to that pin.**
   A decoupling capacitor sits at its IC's power pin. A pull-up sits at the pin it pulls. A
   feedback divider sits at the regulator. Someone tracing a fault must be able to see which part
   belongs to which device *without reading net names*.

2. **A net label is for when a wire does not make sense.** A long run across the sheet, several
   pins arriving at the same place, a cross-sheet signal, a feedback path that would otherwise
   cross the drawing. The exception, not the default.

3. **Power rails use power symbols.** Not labels, not long wires. Positive up, ground down — the
   vertical axis reads as potential.

4. **Signal flows left to right.** Inputs left, outputs right. Right-to-left is reserved for real
   feedback.

5. **Group by function, with whitespace between blocks.** Each block should be readable alone.

6. **Nothing overlaps.** No component over a wire, no wire through a symbol, no label over a
   label. Orthogonal wire segments only.

7. **Net names describe function** — `SPI_MOSI`, `EPD_XSTL` — never the pins they happen to land
   on.

## The acceptance test

Hand a sheet to someone who has not seen the board and ask: *which capacitor belongs to which IC
pin?* If they have to read net names to answer, the sheet has failed.

## What this means for generation

A generator that cannot satisfy the rules above does not get to ship its output with a caveat.
Either it learns to place discretes against their owner pin and draw orthogonal wires, or the
sheet is drawn by hand in KiCad and the generator is used only to bootstrap symbols and
connectivity.

## References

Consistent across the sources reviewed: draw decoupling capacitors visually adjacent to their IC
so design intent is clear and placement can be checked in layout; use labels to reduce wire
clutter on long or crossing runs rather than as the default; use dedicated power symbols for
supply rails; keep signal flow left to right with feedback as the deliberate exception.
