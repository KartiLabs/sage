# Brand assets for the drawings

The schematic and the board share one drawing sheet, `hardware/karti.kicad_wks`, generated
by `tools/gen_worksheet.py` from the `brand:` block in `karti.yml`.

## Adding the logo

Drop a PNG here as `logo.png` and regenerate:

```bash
python3 -I tools/gen_worksheet.py
```

It is embedded in the `.kicad_wks` (base64, as KiCad wants it), so the drawing sheet stays a
single self-contained file and the board and schematic both pick it up. It is drawn in the
empty cell at the top right of the title block, scaled to 38 mm wide.

- **A transparent background.** The drawings are plotted on white and viewed on grey.
- **Monochrome, or close to it.** Title blocks are plotted in one colour on fab output.
- **Around 600 px wide.** It is scaled to 38 mm; much less looks soft in print, much more is
  wasted bytes in every revision of the file.

Without a logo the frame carries the company name as text, which is what it does today. The
generator says which of the two you got, so nobody assumes a logo is there when it is not.

## If you forked this

Replace `logo.png` and the `brand:` block in `karti.yml` with your own. That is the whole
change — nothing else in the hardware sources names Karti Labs. The licence
(`CERN-OHL-P-2.0`) lets you do exactly that; please do not imply the result is ours.
