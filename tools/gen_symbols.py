#!/usr/bin/env python3
"""Generate hardware/lib/Karti.kicad_sym from the pin tables in hardware/lib/symbols.py.

Why a generator: a 49-pin PMIC symbol is ~700 lines of S-expression, which nobody can check
against a datasheet. The pin table in symbols.py can be checked in a minute. The generated
library is a normal KiCad file - open it in the symbol editor, it behaves like any other - but
edits belong in symbols.py so the reviewable source stays the source.

Usage: python3 tools/gen_symbols.py
"""
import sys, os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'hardware', 'lib'))
import symbols as S                                                  # noqa: E402

G = 2.54
SIDE_ANGLE = {'L': 0, 'R': 180, 'B': 90, 'T': 270}


def snap(v):
    """Snap a half-width/height to the 2.54 grid so every pin lands on grid."""
    return round(v / G) * G


def disp(name):
    """'PBKG~(to~VN)' -> 'PBKG (to VN)'. '~{INT}' (overbar) is left alone."""
    out, i = [], 0
    while i < len(name):
        if name[i] == '~' and i + 1 < len(name) and name[i + 1] == '{':
            j = name.index('}', i)
            out.append(name[i:j + 1])
            i = j + 1
        elif name[i] == '~':
            out.append(' ')
            i += 1
        else:
            out.append(name[i])
            i += 1
    return ''.join(out)


def pin(num, name, etype, x, y, angle, length=G):
    return (f'\t\t\t(pin {etype} line\n'
            f'\t\t\t\t(at {x:g} {y:g} {angle})\n'
            f'\t\t\t\t(length {length:g})\n'
            f'\t\t\t\t(name "{disp(name)}"\n\t\t\t\t\t(effects (font (size 1.27 1.27)))\n\t\t\t\t)\n'
            f'\t\t\t\t(number "{num}"\n\t\t\t\t\t(effects (font (size 1.27 1.27)))\n\t\t\t\t)\n'
            f'\t\t\t)\n')


def prop(k, v, x, y, hide=False, left=False):
    s = (f'\t\t(property "{k}" "{v}"\n'
         f'\t\t\t(at {x:g} {y:g} 0)\n')
    if hide:
        s += '\t\t\t(hide yes)\n'
    s += '\t\t\t(effects\n\t\t\t\t(font (size 1.27 1.27))\n'
    if left:
        s += '\t\t\t\t(justify left bottom)\n'
    s += '\t\t\t)\n\t\t)\n'
    return s


def build(name, d):
    pins = d['pins']
    byside = {k: sorted([p for p in pins if p[3] == k], key=lambda p: p[4]) for k in 'LRBT'}
    rows = max([p[4] for p in pins if p[3] in 'LR'] or [0]) + 1
    hw = snap(d['width'] / 2)
    hh = snap(((rows + 1) * G) / 2)
    y0 = hh - G

    body = ''
    for side in 'LR':
        for num, nm, et, _, slot in byside[side]:
            y = y0 - slot * G
            x = (-hw - G) if side == 'L' else (hw + G)
            body += pin(num, nm, et, x, y, SIDE_ANGLE[side])
    for side in 'BT':
        row = byside[side]
        n = len(row)
        for i, (num, nm, et, _, _slot) in enumerate(row):
            x = (i - (n - 1) // 2) * G
            y = (-hh - G) if side == 'B' else (hh + G)
            body += pin(num, nm, et, x, y, SIDE_ANGLE[side])

    s = f'\t(symbol "{name}"\n'
    s += '\t\t(pin_names\n\t\t\t(offset 1.016)\n\t\t)\n'
    s += '\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)\n'
    s += prop('Reference', d['ref'], -hw, hh + 2.54, left=True)
    s += prop('Value', name, -hw, hh + 0.5, left=True)
    s += prop('Footprint', d.get('footprint', ''), 0, -hh - 5.08, hide=True)
    s += prop('Datasheet', d['datasheet'], 0, -hh - 7.62, hide=True)
    s += prop('Description', d['description'], 0, -hh - 10.16, hide=True)
    s += prop('ki_keywords', d.get('keywords', ''), 0, 0, hide=True)
    s += f'\t\t(symbol "{name}_0_1"\n'
    s += (f'\t\t\t(rectangle\n\t\t\t\t(start {-hw:g} {hh:g})\n\t\t\t\t(end {hw:g} {-hh:g})\n'
          f'\t\t\t\t(stroke (width 0.254) (type default))\n'
          f'\t\t\t\t(fill (type background))\n\t\t\t)\n\t\t)\n')
    s += f'\t\t(symbol "{name}_1_1"\n{body}\t\t)\n'
    s += '\t)\n'
    return s


POWER_TMPL = """\t(symbol "{nm}"
\t\t(power)
\t\t(pin_names
\t\t\t(offset 0)
\t\t\t(hide yes)
\t\t)
\t\t(exclude_from_sim no)
\t\t(in_bom no)
\t\t(on_board yes)
\t\t(property "Reference" "#PWR"
\t\t\t(at 0 -3.81 0)
\t\t\t(hide yes)
\t\t\t(effects (font (size 1.27 1.27)))
\t\t)
\t\t(property "Value" "{nm}"
\t\t\t(at 0 {vy} 0)
\t\t\t(effects (font (size 1.27 1.27)))
\t\t)
\t\t(property "Footprint" ""
\t\t\t(at 0 0 0)
\t\t\t(hide yes)
\t\t\t(effects (font (size 1.27 1.27)))
\t\t)
\t\t(property "Datasheet" ""
\t\t\t(at 0 0 0)
\t\t\t(hide yes)
\t\t\t(effects (font (size 1.27 1.27)))
\t\t)
\t\t(symbol "{nm}_0_1"
{art}\t\t)
\t\t(symbol "{nm}_1_1"
\t\t\t(pin power_in line
\t\t\t\t(at 0 0 {ang})
\t\t\t\t(length 0)
\t\t\t\t(name "{nm}"
\t\t\t\t\t(effects (font (size 1.27 1.27)))
\t\t\t\t)
\t\t\t\t(number "1"
\t\t\t\t\t(effects (font (size 1.27 1.27)))
\t\t\t\t)
\t\t\t)
\t\t)
\t)
"""

GND_ART = ("\t\t\t(polyline\n\t\t\t\t(pts\n\t\t\t\t\t(xy 0 0) (xy 0 -1.27)\n\t\t\t\t)\n"
           "\t\t\t\t(stroke (width 0) (type default))\n\t\t\t\t(fill (type none))\n\t\t\t)\n"
           "\t\t\t(polyline\n\t\t\t\t(pts\n\t\t\t\t\t(xy -1.27 -1.27) (xy 1.27 -1.27) (xy 0 -2.54) (xy -1.27 -1.27)\n\t\t\t\t)\n"
           "\t\t\t\t(stroke (width 0) (type default))\n\t\t\t\t(fill (type outline))\n\t\t\t)\n")

BAR_ART = ("\t\t\t(polyline\n\t\t\t\t(pts\n\t\t\t\t\t(xy 0 0) (xy 0 1.27)\n\t\t\t\t)\n"
           "\t\t\t\t(stroke (width 0) (type default))\n\t\t\t\t(fill (type none))\n\t\t\t)\n"
           "\t\t\t(polyline\n\t\t\t\t(pts\n\t\t\t\t\t(xy -1.016 1.27) (xy 1.016 1.27)\n\t\t\t\t)\n"
           "\t\t\t\t(stroke (width 0) (type default))\n\t\t\t\t(fill (type none))\n\t\t\t)\n")


def build_power(nm):
    gnd = nm == 'GND'
    return POWER_TMPL.format(nm=nm, art=GND_ART if gnd else BAR_ART,
                             ang=90 if gnd else 270, vy=-3.81 if gnd else 3.556)


def main():
    out = ('(kicad_symbol_lib\n\t(version 20241209)\n\t(generator "karti_gen_symbols")\n'
           '\t(generator_version "9.0")\n')
    for name in sorted(S.SYMBOLS):
        out += build(name, S.SYMBOLS[name])
    for nm in getattr(S, 'POWER_RAILS', []):
        out += build_power(nm)
    out += ')\n'
    path = os.path.join(os.path.dirname(__file__), '..', 'hardware', 'lib', 'Karti.kicad_sym')
    open(path, 'w').write(out)
    print(f"wrote {os.path.normpath(path)}  ({len(S.SYMBOLS)} part symbols + "
          f"{len(getattr(S, 'POWER_RAILS', []))} power symbols)")


if __name__ == '__main__':
    main()
