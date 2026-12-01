# Karti Frame (`sage`)

Karti Labs product repo. Use the `karti` plugin skills: start with `karti-lifecycle`, then the one for the
task (`karti-schematic`, `kicad-checks`, `karti-pcb-dfm`, `karti-mechanical`, `karti-industrial-design`, `karti-dfa-review`,
`karti-compliance`, `karti-journal`).

- Current phase and exit criteria: `docs/gates/01-concept.md`
- KiCad 10 project: `hardware/EPD-Magnet.kicad_pro` (house DRC rules in `EPD-Magnet.kicad_dru`)
- Work on a branch, open a PR with before/after ERC/DRC numbers; Ty merges and passes gates
- Close KiCad before editing KiCad files; never rename the project (symbol instances depend on it)
- Public repo: no supplier prices, distributor part numbers or quotes
