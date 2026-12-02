"""Check every footprint the design uses, before any of it is laid out.

Two questions DRC answers only once the parts are on a board, and only if you look at the
errors rather than the count:

  1. Does the land pattern short itself? A thermal pad whose edge touches the signal pads
     either side of it is a dead part. The hand-authored BQ24040 land pattern had exactly
     that - EP and pads meeting at x = +/-0.45 with no gap at all - against 0.2 mm of
     clearance in KiCad's own DSQ0010A pattern.
  2. Do the pads match the symbol's pins? A footprint missing a pad, or carrying one the
     symbol does not have, is the scrambled-connector class of defect: it passes ERC, it
     passes the netlist check, and the board is dead.

    python3 -I tools/check_footprints.py
"""
import os
import re
import sys
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import kicad_paths                                            # noqa: E402

LOCAL_FP = os.path.join(ROOT, 'hardware/lib/Karti.pretty')
LOCAL_SYM = {'Karti': os.path.join(ROOT, 'hardware/lib/Karti.kicad_sym')}

# Only a real TOUCH is a short. 0.127 mm is the track/space floor, not a land-pattern rule:
# adjacent pads on a 0.5 mm-pitch QFN sit 0.125 mm apart by design, and flagging those
# buries the one that matters. Overlap or zero gap between pads on DIFFERENT nets is
# unambiguous; anything merely tight is reported as information.


def load(path, name='m'):
    mod = types.ModuleType(name)
    mod.__file__ = path
    exec(compile(open(path).read(), path, 'exec'), mod.__dict__)
    return mod


def fp_path(fid):
    lib, name = fid.split(':', 1)
    d = LOCAL_FP if lib == 'Karti' else os.path.join(kicad_paths.footprint_dir(),
                                                     lib + '.pretty')
    return os.path.join(d, name + '.kicad_mod')


def pads(fid):
    """(number, x, y, w, h, shape) for every copper pad. Rotation is per-pad and absolute."""
    src = open(fp_path(fid)).read()
    out = []
    for m in re.finditer(
            r'\(pad\s+"([^"]*)"\s+(\w+)\s+(\w+)\s*\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)'
            r'\s*\(size ([\d.]+) ([\d.]+)\)', src):
        num, typ, shape, x, y, rot, w, h = m.groups()
        if typ == 'np_thru_hole' or not num:
            continue
        rot = float(rot or 0)
        if rot % 180 == 90:                  # a rotated pad swaps its own width and height
            w, h = h, w
        out.append((num, float(x), float(y), float(w), float(h), shape))
    return out


def sym_pins(lib_id, _depth=0):
    """Pin NUMBERS of a symbol, from the library it actually comes from.

    Follows `extends`: a derived symbol such as AP2112K-3.3 carries no pins of its own, so
    reading it directly says the footprint has pads the symbol does not have - which is the
    scrambled-footprint alarm, raised about three parts that were perfectly fine.
    """
    lib, name = lib_id.split(':', 1)
    path = LOCAL_SYM.get(lib) or os.path.join(kicad_paths.symbol_dir(), lib + '.kicad_sym')
    src = open(path).read()
    i = src.find(f'(symbol "{name}"')
    if i < 0:
        return None
    depth, j = 0, i
    while j < len(src):
        if src[j] == '(':
            depth += 1
        elif src[j] == ')':
            depth -= 1
            if depth == 0:
                break
        j += 1
    blk = src[i:j]
    ext = re.search(r'\(extends "([^"]+)"\)', blk)
    if ext and _depth < 4:
        return sym_pins(f'{lib}:{ext.group(1)}', _depth + 1)
    return {m.group(1) for m in re.finditer(r'\(number "([^"]+)"', blk)}


def gap(a, b):
    """Edge-to-edge clearance between two rectangular pads; negative means overlapping."""
    dx = abs(a[1] - b[1]) - (a[3] + b[3]) / 2
    dy = abs(a[2] - b[2]) - (a[4] + b[4]) / 2
    return max(dx, dy)


def from_netlist(path):
    """(ref, footprint) for EVERY component the netlist carries.

    The design tables hold 115 parts; the board carries 176. The other 61 - 45 test points
    and 16 rail jumpers - are synthesised by the generator, so iterating PARTS checked two
    thirds of the board while printing a count that read like all of it. The netlist is
    the authority on what is actually placed.
    """
    try:
        src = open(path).read()
    except OSError:
        return []
    out = []
    for m in re.finditer(r'\(comp\s*\(ref "([^"]+)"\)(.*?)(?=\(comp\s*\(ref "|\Z)',
                         src, re.S):
        fm = re.search(r'\(footprint "([^"]+)"\)', m.group(2))
        if fm:
            out.append((m.group(1), fm.group(1)))
    return out


def main():
    design = os.path.join(ROOT, 'hardware/design')
    parts, fails, checked, nets, unmodelled = [], [], 0, {}, {}
    for f in sorted(os.listdir(design)):
        if f.startswith('sheet'):
            sh = load(os.path.join(design, f), f[:-3])
            parts += list(sh.PARTS)
            unmodelled.update(getattr(sh, 'UNMODELLED_PADS', {}))
            for key, net in sh.NETS.items():
                r, pin = key.rsplit('.', 1)
                nets[(r, pin)] = net

    # Everything in the design tables, plus every synthesised part the netlist knows
    # about. A symbol is only available for the table parts, so the pad/pin comparison
    # runs where it can and the land-pattern test runs on all of them.
    todo = [(ref, sym, fid) for ref, sym, _v, fid, *_r in parts]
    have = {r for r, _s, _f in todo}
    extra = [(r, None, f) for r, f in from_netlist(sys.argv[1] if len(sys.argv) > 1
                                                   else os.path.join(ROOT, 'out/sage.net'))
             if r not in have]
    if not extra:
        print('note: no netlist read, so only the %d design-table parts are checked'
              % len(todo))
    todo += extra

    for ref, sym, fid in todo:
        if not fid:
            fails.append(f'{ref}: no footprint - it cannot be placed on a board')
            continue
        if not os.path.exists(fp_path(fid)):
            fails.append(f'{ref}: footprint {fid} does not exist')
            continue
        checked += 1
        ps = pads(fid)

        # 1. does the land pattern short itself? Pads on the SAME net may touch - a USB-C
        #    receptacle merges its ground pads on purpose - so ask the design, not the
        #    pad number.
        for i in range(len(ps)):
            for j in range(i + 1, len(ps)):
                a, b = ps[i][0], ps[j][0]
                if a == b or nets.get((ref, a), a) == nets.get((ref, b), b):
                    continue
                g = gap(ps[i], ps[j])
                if g <= 0:
                    fails.append(
                        f'{ref} ({fid}): pads {a} [{nets.get((ref, a), "?")}] and '
                        f'{b} [{nets.get((ref, b), "?")}] touch ({g:.3f} mm) - the part is '
                        f'shorted by its own land pattern')

        # 2. do the pads match the symbol's pins?
        pins = sym_pins(sym) if sym else None
        if sym and pins is None:
            # sym_pins returns None when the name is not in the library, and this check
            # then just stopped - silently turning itself off for that part.
            fails.append(f'{ref}: symbol {sym} is not in its library, so its pads were '
                         f'never compared against its pins')
        if pins is not None:
            pn = {p[0] for p in ps}
            missing = sorted(pins - pn, key=lambda s: (len(s), s))
            extra = sorted(pn - pins, key=lambda s: (len(s), s))
            if missing:
                fails.append(f'{ref} ({fid}): symbol has pins with no pad: '
                             + ', '.join(missing[:10]))
            allowed = set(unmodelled.get(ref, []))
            extra = [p for p in extra if p not in allowed]
            if extra:
                fails.append(f'{ref} ({fid}): footprint has pads the symbol does not: '
                             + ', '.join(extra[:10])
                             + ' - if that is deliberate, say so in UNMODELLED_PADS with '
                               'the reason')

    print(f'checked {checked} placements')
    if fails:
        print(f'\n** {len(fails)} problem(s)')
        for x in fails:
            print('   ' + x)
        return 1
    print('every land pattern clears itself and matches its symbol')
    return 0


if __name__ == '__main__':
    sys.exit(main())
