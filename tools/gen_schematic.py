#!/usr/bin/env python3
"""Generate KiCad sheets from the design tables in hardware/design/.

Style: label-driven. Every pin gets a short stub and a label carrying its net name, rather than
long routed wires between distant parts. That is a deliberate trade:

  + every connection is explicit on the page and greppable in the file
  + it generates correctly, which hand-routing geometry does not
  - it does not look like a hand-drawn schematic, and analog sections read better with topology

The output is an ordinary KiCad file. Open it, rearrange it, route what deserves routing - from
then on the .kicad_sch is the source and this generator has done its job. The design tables stay
the reviewable record of intent.

Correctness is not assumed from the layout: the generated sheets are verified by exporting their
netlist and diffing it against the reconciled one.

Usage: python3 tools/gen_schematic.py
"""
import importlib.util, os, re, sys, uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KICAD = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols'
LOCAL = {'Karti': os.path.join(ROOT, 'hardware/lib/Karti.kicad_sym')}
G = 2.54
SHEET_W, SHEET_H = 431.8, 279.4          # A3
_libs = {}


def lib_src(lib):
    if lib not in _libs:
        path = LOCAL.get(lib) or os.path.join(KICAD, lib + '.kicad_sym')
        _libs[lib] = open(path).read()
    return _libs[lib]


def block(src, name):
    m = re.search(r'\n\t\(symbol "' + re.escape(name) + r'"\n', src)
    if not m:
        return None
    i = m.start() + 1
    d = 0
    for j in range(i, len(src)):
        if src[j] == '(':
            d += 1
        elif src[j] == ')':
            d -= 1
            if d == 0:
                return src[i:j + 1]
    return None


def resolve(lib_id):
    """Return the symbol block, with any `extends` parent merged in."""
    lib, name = lib_id.split(':', 1)
    src = lib_src(lib)
    blk = block(src, name)
    if blk is None:
        raise SystemExit(f"symbol not found: {lib_id}")
    ext = re.search(r'\(extends "([^"]+)"\)', blk)
    if ext:
        parent = block(src, ext.group(1))
        # take the parent's drawing units, keep the child's properties
        units = re.findall(r'\n\t\t\(symbol "' + re.escape(ext.group(1)) + r'_\d+_\d+".*?\n\t\t\)',
                           parent, re.S)
        units = [u.replace(f'"{ext.group(1)}_', f'"{name}_') for u in units]
        blk = re.sub(r'\(extends "[^"]+"\)\n\t\t', '', blk)
        # KiCad resolves an extended symbol by inheriting everything the child does not override.
        # Without these the embedded copy differs from the library and ERC reports a mismatch.
        head = ''
        for tag in ('pin_numbers', 'pin_names'):
            if f'({tag}' not in blk:
                m2 = re.search(r'\n\t\t\(' + tag + r'[^)]*\)[^)]*\)|\n\t\t\(' + tag + r'[^)]*\)',
                               parent)
                if m2:
                    head += m2.group(0)
        if head:
            ins = blk.index('\n', blk.index('(symbol "'))
            blk = blk[:ins] + head + blk[ins:]
        blk = blk[:blk.rfind(')')] + ''.join(units) + '\n\t)'
    return blk


def pins(blk):
    """{number: (x, y, angle, etype)} in library coordinates."""
    out = {}
    for m in re.finditer(r'\(pin (\w+) \w+\s*\n\s*\(at ([-\d.]+) ([-\d.]+) (\d+)\)'
                         r'(.*?)\(number "([^"]+)"', blk, re.S):
        out[m.group(6)] = (float(m.group(2)), float(m.group(3)), int(m.group(4)), m.group(1))
    return out


def extent(blk):
    xs, ys = [], []
    for m in re.finditer(r'\((?:start|end|center|xy|at) ([-\d.]+) ([-\d.]+)', blk):
        xs.append(float(m.group(1)))
        ys.append(float(m.group(2)))
    return (min(xs or [0]), min(ys or [0]), max(xs or [0]), max(ys or [0]))


OUTWARD = {0: (-1, 0), 90: (0, 1), 180: (1, 0), 270: (0, -1)}
LBL_ANGLE = {(-1, 0): 180, (1, 0): 0, (0, 1): 270, (0, -1): 90}


def snap(v):
    return round(v / G) * G


def u():
    return str(uuid.uuid4())


def load(path):
    spec = importlib.util.spec_from_file_location(os.path.basename(path)[:-3], path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def prop(k, v, x, y, hide=True, size=1.27):
    s = f'\t\t(property "{k}" "{v}"\n\t\t\t(at {x:g} {y:g} 0)\n'
    if hide:
        s += '\t\t\t(hide yes)\n'
    s += f'\t\t\t(effects\n\t\t\t\t(font (size {size} {size}))\n\t\t\t)\n\t\t)\n'
    return s


def gen_sheet(sh, path, sheet_uuid, root_uuid):
    parts = {p[0]: p for p in sh.PARTS}

    # synthesise the parts the design tables describe but do not list as symbols.
    # Test points get sequential references because KiCad's annotation rules want a numeric
    # suffix - 'TP_VBUS' does not parse. The readable name goes in Value, which is what the
    # silkscreen shows anyway.
    tpmap = {}
    for ref, net in getattr(sh, 'TEST_POINTS', []):
        gen_sheet.tpno = getattr(gen_sheet, 'tpno', 0) + 1
        r = f'TP{gen_sheet.tpno}'
        tpmap[ref] = r
        parts[r] = (r, 'Connector:TestPoint', ref, 'TestPoint:TestPoint_Pad_D1.5mm', '')
    for ref, up, dn in getattr(sh, 'RAIL_JUMPERS', []):
        parts[ref] = (ref, 'Device:R', '0R', 'Resistor_SMD:R_0603_1608Metric', 'series rail jumper')

    nets = dict(sh.NETS)
    for ref, net in getattr(sh, 'TEST_POINTS', []):
        nets[f'{tpmap[ref]}.1'] = net
    for ref, up, dn in getattr(sh, 'RAIL_JUMPERS', []):
        nets[f'{ref}.1'] = up
        nets[f'{ref}.2'] = dn

    blocks, geo = {}, {}
    for ref, lib_id, *_ in parts.values():
        if lib_id not in blocks:
            blocks[lib_id] = resolve(lib_id)
            geo[lib_id] = (pins(blocks[lib_id]), extent(blocks[lib_id]))

    # ---- placement: simple columns, parts in table order, wrapped by height
    place, x, y, colw = {}, 20.0, 25.0, 0.0
    for ref in parts:
        lib_id = parts[ref][1]
        p, (x0, y0, x1, y1) = geo[lib_id]
        w, h = (x1 - x0) + 4 * G, (y1 - y0) + 5 * G
        if y + h > SHEET_H - 20:
            x += colw + 6 * G
            y, colw = 25.0, 0.0
        place[ref] = (snap(x - x0 + 2 * G), snap(y + y1 + 2 * G))
        y += h
        colw = max(colw, w)

    body = ''
    # ---- symbol instances
    for ref in parts:
        _, lib_id, val, fp, *rest = parts[ref]
        px, py = place[ref]
        _, (x0, y0, x1, y1) = geo[lib_id]
        body += (f'\t(symbol\n\t\t(lib_id "{lib_id}")\n\t\t(at {px:g} {py:g} 0)\n'
                 f'\t\t(unit 1)\n\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n'
                 f'\t\t(on_board yes)\n\t\t(dnp no)\n\t\t(uuid "{u()}")\n')
        body += prop('Reference', ref, px + x0, py - y1 - G, hide=False)
        body += prop('Value', val, px + x0, py - y1 - 2 * G, hide=False)
        body += prop('Footprint', fp, px, py, hide=True)
        body += prop('Datasheet', '', px, py, hide=True)
        for num in geo[lib_id][0]:
            body += f'\t\t(pin "{num}"\n\t\t\t(uuid "{u()}")\n\t\t)\n'
        body += (f'\t\t(instances\n\t\t\t(project "EPD-Magnet"\n\t\t\t\t(path "/{root_uuid}/{sheet_uuid}"\n'
                 f'\t\t\t\t\t(reference "{ref}")\n\t\t\t\t\t(unit 1)\n'
                 f'\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)\n')

    # ---- explicit no-connect markers. A pin the design deliberately leaves open must say so on
    # the page, or ERC cannot tell it from one somebody forgot.
    for key, net in nets.items():
        if net is not None:
            continue
        ref, num = key.rsplit('.', 1)
        if ref not in parts:
            continue
        p, _ = geo[parts[ref][1]]
        if num not in p:
            continue
        lx, ly, _ang, _t = p[num]
        px, py = place[ref]
        body += (f'\t(no_connect\n\t\t(at {px + lx:g} {py - ly:g})\n'
                 f'\t\t(uuid "{u()}")\n\t)\n')

    # ---- stubs and labels
    for key, net in nets.items():
        if net is None:
            continue
        ref, num = key.rsplit('.', 1)
        if ref not in parts:
            continue
        p, _ = geo[parts[ref][1]]
        if num not in p:
            continue
        lx, ly, ang, _etype = p[num]
        px, py = place[ref]
        tipx, tipy = px + lx, py - ly
        dx, dy = OUTWARD[ang]
        ex, ey = tipx + dx * G, tipy + dy * G
        body += (f'\t(wire\n\t\t(pts\n\t\t\t(xy {tipx:g} {tipy:g}) (xy {ex:g} {ey:g})\n\t\t)\n'
                 f'\t\t(stroke (width 0) (type default))\n\t\t(uuid "{u()}")\n\t)\n')
        kind = 'label' if net.startswith('n_') else 'global_label'
        shape = '' if kind == 'label' else '\t\t(shape input)\n'
        body += (f'\t({kind} "{net}"\n\t\t(at {ex:g} {ey:g} {LBL_ANGLE[(dx, dy)]})\n{shape}'
                 f'\t\t(fields_autoplaced yes)\n'
                 f'\t\t(effects\n\t\t\t(font (size 1.27 1.27))\n'
                 f'\t\t\t(justify {"right" if dx < 0 else "left"})\n\t\t)\n'
                 f'\t\t(uuid "{u()}")\n\t)\n')

    # ---- PWR_FLAG on supply nets with no power_out pin anywhere in the design
    flags = sorted(getattr(sh, 'NEEDS_PWR_FLAG', []))
    fx, fy = 20.32, snap(SHEET_H - 12)
    for net in flags:
        body += (f'\t(wire\n\t\t(pts\n\t\t\t(xy {fx:g} {fy:g}) (xy {fx:g} {fy - G:g})\n\t\t)\n'
                 f'\t\t(stroke (width 0) (type default))\n\t\t(uuid "{u()}")\n\t)\n')
        kind = 'label' if net.startswith('n_') else 'global_label'
        shape = '' if kind == 'label' else '\t\t(shape input)\n'
        body += (f'\t({kind} "{net}"\n\t\t(at {fx:g} {fy:g} 0)\n{shape}'
                 f'\t\t(fields_autoplaced yes)\n\t\t(effects\n\t\t\t(font (size 1.27 1.27))\n'
                 f'\t\t\t(justify left)\n\t\t)\n\t\t(uuid "{u()}")\n\t)\n')
        body += (f'\t(symbol\n\t\t(lib_id "power:PWR_FLAG")\n\t\t(at {fx:g} {fy - G:g} 0)\n'
                 f'\t\t(unit 1)\n\t\t(exclude_from_sim no)\n\t\t(in_bom no)\n\t\t(on_board yes)\n'
                 f'\t\t(dnp no)\n\t\t(uuid "{u()}")\n')
        gen_sheet.flagno = getattr(gen_sheet, 'flagno', 0) + 1
        # KiCad wants a numeric suffix on a reference; '#FLG3V3_NAND' does not parse
        # and the netlist exporter reports it as an annotation error.
        ref = f'FLG{gen_sheet.flagno:02d}'
        body += prop('Reference', '#' + ref, fx, fy - 2 * G, hide=True)
        body += prop('Value', 'PWR_FLAG', fx, fy - 3 * G, hide=True)
        body += prop('Footprint', '', fx, fy, hide=True)
        body += prop('Datasheet', '', fx, fy, hide=True)
        body += f'\t\t(pin "1"\n\t\t\t(uuid "{u()}")\n\t\t)\n'
        body += (f'\t\t(instances\n\t\t\t(project "EPD-Magnet"\n\t\t\t\t(path "/{root_uuid}/{sheet_uuid}"\n'
                 f'\t\t\t\t\t(reference "#{ref}")\n\t\t\t\t\t(unit 1)\n'
                 f'\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)\n')
        fx += 30.48
        if fx > SHEET_W - 40:
            fx, fy = 20.32, fy - 10.16

    if flags and 'power:PWR_FLAG' not in blocks:
        blocks['power:PWR_FLAG'] = resolve('power:PWR_FLAG')

    libs = ''
    for lib_id, blk in sorted(blocks.items()):
        name = lib_id.split(':', 1)[1]
        libs += re.sub(r'^\t\(symbol "' + re.escape(name) + r'"',
                       f'\t\t(symbol "{lib_id}"', blk, count=1).replace('\n\t', '\n\t\t') + '\n'

    out = (f'(kicad_sch\n\t(version 20260306)\n\t(generator "karti_gen_schematic")\n'
           f'\t(generator_version "10.0")\n\t(uuid "{sheet_uuid}")\n'
           f'\t(paper "A3")\n\t(lib_symbols\n{libs}\t)\n{body})\n')
    open(path, 'w').write(out)
    return len(parts), sum(1 for v in nets.values() if v)


def needs_flags(mods):
    """Nets with a power_in pin and no power_out anywhere in the design.

    These are the supply nets sourced from a connector, a passive or a series jumper, which ERC
    cannot tell apart from a floating net. PWR_FLAG is the assertion that they really are driven.
    Computed from the symbol libraries rather than listed by hand, so it cannot drift.
    """
    kinds = {}
    for sh in mods:
        allnets = dict(sh.NETS)
        for ref, net in getattr(sh, 'TEST_POINTS', []):
            allnets[f'{ref}.1'] = net
        for ref, up, dn in getattr(sh, 'RAIL_JUMPERS', []):
            allnets[f'{ref}.1'] = up
            allnets[f'{ref}.2'] = dn
        libof = {p[0]: p[1] for p in sh.PARTS}
        for key, net in allnets.items():
            if net is None:
                continue
            ref, num = key.rsplit('.', 1)
            lib_id = libof.get(ref)
            if not lib_id:
                kinds.setdefault(net, set()).add('passive')
                continue
            pp = pins(resolve(lib_id))
            kinds.setdefault(net, set()).add(pp[num][3] if num in pp else 'passive')
    return {n for n, k in kinds.items()
            if any(t.startswith('power_in') for t in k)
            and not any(t.startswith('power_out') for t in k)}


def main():
    design = os.path.join(ROOT, 'hardware/design')
    hw = os.path.join(ROOT, 'hardware')
    files = [f for f in sorted(os.listdir(design)) if re.match(r'sheet0\d_.*\.py$', f)]
    mods = [load(os.path.join(design, f)) for f in files]
    root = u()
    flags = needs_flags(mods)
    print(f"nets needing PWR_FLAG: {len(flags)}  {sorted(flags)}")
    assigned = set()
    sheets = []
    for sh in mods:
        own = {n for n in flags if n in set(sh.NETS.values())
               or n in {x for _, x in getattr(sh, 'TEST_POINTS', [])}
               or n in {x for _, x, _ in getattr(sh, 'RAIL_JUMPERS', [])}
               or n in {x for _, _, x in getattr(sh, 'RAIL_JUMPERS', [])}}
        sh.NEEDS_PWR_FLAG = sorted(own - assigned)
        assigned |= own
        su = u()
        name = sh.SHEET
        n, c = gen_sheet(sh, os.path.join(hw, f'{name}.kicad_sch'), su, root)
        sheets.append((name, su))
        print(f"  {name}.kicad_sch  {n} parts, {c} pin connections")

    body, sx = '', 25.0
    for i, (name, su) in enumerate(sheets):
        body += (f'\t(sheet\n\t\t(at {sx:g} 40)\n\t\t(size 60 40)\n'
                 f'\t\t(fields_autoplaced yes)\n'
                 f'\t\t(stroke (width 0.1524) (type solid))\n'
                 f'\t\t(fill (type none))\n\t\t(uuid "{su}")\n')
        body += (f'\t\t(property "Sheetname" "{name}"\n\t\t\t(at {sx:g} 39.2 0)\n'
                 f'\t\t\t(effects\n\t\t\t\t(font (size 1.27 1.27))\n'
                 f'\t\t\t\t(justify left bottom)\n\t\t\t)\n\t\t)\n')
        body += (f'\t\t(property "Sheetfile" "{name}.kicad_sch"\n\t\t\t(at {sx:g} 80.8 0)\n'
                 f'\t\t\t(effects\n\t\t\t\t(font (size 1.27 1.27))\n'
                 f'\t\t\t\t(justify left top)\n\t\t\t)\n\t\t)\n')
        body += (f'\t\t(instances\n\t\t\t(project "EPD-Magnet"\n'
                 f'\t\t\t\t(path "/{root}"\n\t\t\t\t\t(page "{i + 2}")\n'
                 f'\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)\n')
        sx += 70
    rootsch = (f'(kicad_sch\n\t(version 20260306)\n\t(generator "karti_gen_schematic")\n'
               f'\t(generator_version "10.0")\n\t(uuid "{root}")\n\t(paper "A4")\n'
               f'\t(lib_symbols\n\t)\n{body}'
               f'\t(sheet_instances\n\t\t(path "/"\n\t\t\t(page "1")\n\t\t)\n\t)\n'
               f'\t(embedded_fonts no)\n)\n')
    open(os.path.join(hw, 'EPD-Magnet.kicad_sch'), 'w').write(rootsch)
    print(f"  EPD-Magnet.kicad_sch  root, {len(sheets)} sub-sheets")


if __name__ == '__main__':
    main()
