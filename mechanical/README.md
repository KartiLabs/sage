# Mechanical

Enclosure CAD (Fusion `.f3d` + STEP exports) and drawings.

```
mechanical/
  concept/   stage 1 - outer envelope and magnetic foot only, for judging the look
  export/    stage 2 - the functional model: assembly, mould-ready and print-ready
  render/    renders and figures referenced from docs and PRs
  assets/    inputs used by the renders (the generated e-paper sample image)
```

| File | What it is |
|---|---|
| `export/karti-frame-enclosure-assembly.step` | **The mechanical datum.** Full assembly; what the PCB track should import |
| `export/karti-frame-enclosure-assembly.f3d` | Native, parametric |
| `export/karti-frame-enclosure-MOULD-DRAFT-PARTIAL.step` | Mould-ready configuration (`print_clear` = 0). **1° draft is in the CAD on the cavity-forming surfaces; the stepped bezel walls (1 767 mm²) are still vertical and the 8 magnet pockets are straight by choice.** The name states the status so it cannot be misread on its own; see `docs/architecture/enclosure-functional.md` §9 |
| `export/karti-frame-enclosure-PRINT.3mf` / `.step` | Print-ready for EVT fit checks (`print_clear` = 0.25 mm) |
| `concept/karti-frame-concept.*` | Stage 1 form study. Form only, no internals |

Written up in [`docs/architecture/enclosure-functional.md`](../docs/architecture/enclosure-functional.md)
(stack-up, drop strategy, IP54, panel flatness datum, both verifications) and
[`docs/dfm/dfa.md`](../docs/dfm/dfa.md).
