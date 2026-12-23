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
| `export/karti-frame-enclosure-assembly-SUPERSEDED-RIGHT-CONTROLS.f3d` | Native, parametric, but **from before 2026-12-22: its side openings are on the wrong side.** Kept for its parameters. The move to the left was made on the STEP files, so mirror the side openings here before using it again, set `env_t` 11.3, `pad_t` 1.3 and `front_shell_d` 8.3, and add the changes in `enclosure-functional.md` §12 and §13 |
| `export/karti-frame-enclosure-MOULD-NO-DRAFT.step` | Mould-ready *geometry* (`print_clear` = 0) — **not tooling-ready. 1° draft is specified but is not in the CAD, so do not send this to a toolmaker as-is.** The name carries the warning so it cannot be misread on its own; see `docs/architecture/enclosure-functional.md` §9 |
| `export/karti-frame-enclosure-PRINT.3mf` / `.step` | Print-ready for EVT fit checks (`print_clear` = 0.25 mm) |
| `concept/karti-frame-concept.*` | Stage 1 form study. Form only, no internals |

Written up in [`docs/architecture/enclosure-functional.md`](../docs/architecture/enclosure-functional.md)
(stack-up, drop strategy, IP54, panel flatness datum, both verifications) and
[`docs/dfm/dfa.md`](../docs/dfm/dfa.md).
