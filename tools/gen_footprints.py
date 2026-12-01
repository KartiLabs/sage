#!/usr/bin/env python3
"""Generate hardware/lib/Karti.pretty/ from the pad tables in hardware/lib/footprints.py.

Same contract as the symbol generator: the table is the reviewable source, the .kicad_mod is its
rendering. A wrong land pattern is the most expensive error on a board, so each footprint also
prints where its geometry came from - vendor land pattern, derived by us, or our own design.

Usage: python3 tools/gen_footprints.py
"""
import os, sys, uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'hardware/lib'))
import footprints as F                                               # noqa: E402

OUT = os.path.join(ROOT, 'hardware/lib/Karti.pretty')


def u():
    return str(uuid.uuid4())


def line(x1, y1, x2, y2, layer, w=0.12):
    return (f'\t(fp_line\n\t\t(start {x1:g} {y1:g})\n\t\t(end {x2:g} {y2:g})\n'
            f'\t\t(stroke (width {w}) (type solid))\n\t\t(layer "{layer}")\n\t\t(uuid "{u()}")\n\t)\n')


def rect(w, h, layer, width=0.05):
    x, y = w / 2, h / 2
    return (f'\t(fp_rect\n\t\t(start {-x:g} {-y:g})\n\t\t(end {x:g} {y:g})\n'
            f'\t\t(stroke (width {width}) (type default))\n\t\t(fill none)\n'
            f'\t\t(layer "{layer}")\n\t\t(uuid "{u()}")\n\t)\n')


def build(name, d):
    bw, bh = d['body']
    cw, ch = d['courtyard']
    round_pads = set(d.get('round_pads', []))

    s = (f'(footprint "{name}"\n\t(version 20240108)\n\t(generator "karti_gen_footprints")\n'
         f'\t(generator_version "9.0")\n\t(layer "F.Cu")\n'
         f'\t(descr "{d["descr"]} [{d["source"]}: {d["reference"]}]")\n'
         f'\t(tags "{d.get("tags", "")}")\n\t(attr smd)\n')
    s += (f'\t(property "Reference" "REF**"\n\t\t(at 0 {-ch / 2 - 1:g} 0)\n\t\t(layer "F.SilkS")\n'
          f'\t\t(uuid "{u()}")\n\t\t(effects (font (size 1 1) (thickness 0.15)))\n\t)\n')
    s += (f'\t(property "Value" "{name}"\n\t\t(at 0 {ch / 2 + 1:g} 0)\n\t\t(layer "F.Fab")\n'
          f'\t\t(uuid "{u()}")\n\t\t(effects (font (size 1 1) (thickness 0.15)))\n\t)\n')
    s += (f'\t(property "Datasheet" "{d["reference"]}"\n\t\t(at 0 0 0)\n\t\t(layer "F.Fab")\n'
          f'\t\t(hide yes)\n\t\t(uuid "{u()}")\n\t\t(effects (font (size 1 1) (thickness 0.15)))\n\t)\n')

    s += rect(cw, ch, 'F.CrtYd')
    s += rect(bw, bh, 'F.Fab')
    # pin-1 mark on silk, clear of the pads
    s += line(-bw / 2 - 0.3, -bh / 2 - 0.3, -bw / 2 - 0.3, -bh / 2 + 0.6, 'F.SilkS')
    s += line(-bw / 2 - 0.3, -bh / 2 - 0.3, -bw / 2 + 0.6, -bh / 2 - 0.3, 'F.SilkS')

    for num, x, y, w, h in d['pads']:
        shape = 'circle' if num in round_pads else 'roundrect'
        extra = '' if shape == 'circle' else '\t\t(roundrect_rratio 0.25)\n'
        s += (f'\t(pad "{num}" smd {shape}\n\t\t(at {x:g} {y:g})\n\t\t(size {w:g} {h:g})\n'
              f'\t\t(layers "F.Cu" "F.Paste" "F.Mask")\n{extra}\t\t(uuid "{u()}")\n\t)\n')

    for txt, x, y in d.get('silk_text', []):
        s += (f'\t(fp_text user "{txt}"\n\t\t(at {x:g} {y:g} 0)\n\t\t(layer "F.SilkS")\n'
              f'\t\t(uuid "{u()}")\n\t\t(effects (font (size 0.8 0.8) (thickness 0.12)))\n\t)\n')

    s += ')\n'
    return s


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, d in sorted(F.FOOTPRINTS.items()):
        open(os.path.join(OUT, name + '.kicad_mod'), 'w').write(build(name, d))
        xs = [abs(x) + w / 2 for _, x, _, w, _ in d['pads']]
        ys = [abs(y) + h / 2 for _, _, y, _, h in d['pads']]
        print(f"  {name}")
        print(f"      source={d['source']}  pads={len(d['pads'])}  "
              f"extent={2 * max(xs):.2f} x {2 * max(ys):.2f} mm  courtyard={d['courtyard'][0]}x{d['courtyard'][1]}")
        if 2 * max(xs) > d['courtyard'][0] or 2 * max(ys) > d['courtyard'][1]:
            print("      ** pads extend beyond the courtyard **")
        if d.get('ep_vias'):
            print("      note: ep_vias is recorded but NOT rendered - add thermal vias in layout")
    print(f"{len(F.FOOTPRINTS)} footprints written to {os.path.relpath(OUT, ROOT)}")


if __name__ == '__main__':
    main()
