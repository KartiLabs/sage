# Mechanical

Enclosure CAD (Fusion `.f3d` + STEP exports) and drawings.

```
mechanical/
  concept/   stage 1 - outer envelope and magnetic foot only, for judging the look (f3d + step)
  render/    renders referenced from docs and PRs
  assets/    inputs used by the renders (e.g. the generated e-paper sample image)
```

**`concept/` is form only.** No PCB, panel, battery, lens, magnets, ribs or wall sections — see
[`docs/architecture/enclosure-concept.md`](../docs/architecture/enclosure-concept.md) for exactly what is
and is not in it. The functional, parametric model and its STEP datum for the PCB track land here
separately.
