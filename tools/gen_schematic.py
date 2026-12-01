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

def _load_source(name, path):
    """Load a design table from SOURCE, never from cached bytecode.

    Python reuses a .pyc when the source's mtime and size match what it recorded. An
    edit that keeps the size and lands in the same second - restoring a backup, or
    swapping one net name for another of equal length - satisfies both, so the stale
    bytecode is used and the tool reports on a design that no longer exists. A checker
    that silently verifies the previous revision is worse than no checker, so these
    tools compile the text themselves and never consult the cache.
    """
    import types
    src = open(path).read()
    mod = types.ModuleType(name)
    mod.__file__ = path
    exec(compile(src, path, 'exec'), mod.__dict__)
    return mod



ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KICAD = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols'
LOCAL = {'Karti': os.path.join(ROOT, 'hardware/lib/Karti.kicad_sym')}
G = 2.54
SHEET_W, SHEET_H = 594.0, 420.0          # A2 - blocks need room to breathe
_libs = {}

# Rails that get a power symbol rather than a label (schematic-style.md rule 3).
POWER_SET = set()
PWR_N = 0
LEFTOVER_REPORT = []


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
    m = _load_source(os.path.basename(path)[:-3], path)
    return m


def prop(k, v, x, y, hide=True, size=1.27):
    s = f'\t\t(property "{k}" "{v}"\n\t\t\t(at {x:g} {y:g} 0)\n'
    if hide:
        s += '\t\t\t(hide yes)\n'
    s += f'\t\t\t(effects\n\t\t\t\t(font (size {size} {size}))\n\t\t\t)\n\t\t)\n'
    return s


# --------------------------------------------------------------------------- ownership
RAIL_PREFIX = ('GND', '3V3', '1V8', 'VBUS', 'VSYS', 'VBATT', 'VPOS', 'VNEG', 'VGG', 'VEE',
               'VCOM', 'EPD_3V3', 'ADC_DIV')


def is_rail(net):
    if not net:
        return False
    return net in POWER_SET



def pin_xy(lib_pins, num, sx, sy, rot=0):
    """Absolute position of a symbol pin, for a symbol placed at (sx, sy) rotated `rot`.

    KiCad library y is up and schematic y is down, and rotation is applied in the library
    frame before that flip. Getting this wrong wires parts to empty space.
    """
    lx, ly, _ang, _t = lib_pins[num]
    r = rot % 360
    if r == 90:
        lx, ly = -ly, lx
    elif r == 180:
        lx, ly = -lx, -ly
    elif r == 270:
        lx, ly = ly, -lx
    return sx + lx, sy - ly


def classify(sh):
    """-> resources, discretes, nets_by_part, owner map.

    A resource is anything with more than two pins: the ICs, the connectors, the FETs. A
    discrete is a two-pin part. Each discrete is assigned to the resource pin it serves, so it
    can be drawn beside it.
    """
    pins = {}
    for key, net in sh.NETS.items():
        if net is None:
            continue
        r, p = key.rsplit('.', 1)
        pins.setdefault(r, []).append((p, net))

    resources = [r for r in pins if len(pins[r]) > 2]
    discretes = [r for r in pins if len(pins[r]) == 2]

    net_res = {}
    for r in resources:
        for p, net in pins[r]:
            net_res.setdefault(net, []).append((r, p))

    owner, kind, rail_of = {}, {}, {}
    for d in discretes:
        nets = [n for _, n in pins[d]]
        rails = [n for n in nets if n in POWER_SET]
        sig = [n for n in nets if n not in POWER_SET]
        # One end on a rail and the other on a signal: a decoupling cap or a pull-up. Both hang
        # off the signal node and terminate in a power symbol, and crucially the SIGNAL still
        # needs its own label - treating a pull-up as a series element dropped that label and
        # shorted the pin to the rail.
        if len(rails) == 1 and len(sig) == 1:
            cands = net_res.get(sig[0], [])
            if cands:
                owner[d] = cands[0]
                kind[d] = 'shunt'
                rail_of[d] = rails[0]
                continue
        # Both ends on rails: a decoupling cap. Hang it off the non-ground rail.
        if len(rails) == 2:
            hot = [n for n in rails if n != 'GND'] or rails
            cands = net_res.get(hot[0], [])
            if cands:
                owner[d] = cands[0]
                kind[d] = 'shunt'
                rail_of[d] = [n for n in rails if n != hot[0]][0] if len(set(rails)) > 1 else 'GND'
                continue
        cands = [c for n in nets for c in net_res.get(n, [])]
        if cands:
            owner[d] = cands[0]
            kind[d] = 'series'
    return pins, resources, discretes, net_res, owner, kind, rail_of


def gen_sheet(sh, path, sheet_uuid, root_uuid):
    pins_of, resources, discretes, net_res, owner, kind, rail_of = classify(sh)

    parts = {p[0]: p for p in sh.PARTS}
    for ref, net in getattr(sh, 'TEST_POINTS', []):
        # Value carries the probed net: that is what KiCad shows on the sheet and what
        # the silkscreen will read, now that the reference is a bare number.
        parts[ref] = (ref, 'Connector:TestPoint', net, '', '')
    for ref, up, dn in getattr(sh, 'RAIL_JUMPERS', []):
        parts[ref] = (ref, 'Device:R', '0R', '', 'series rail jumper')

    nets = dict(sh.NETS)
    tp_net = {}
    for ref, net in getattr(sh, 'TEST_POINTS', []):
        nets[f'{ref}.1'] = net
        tp_net[ref] = net
    for ref, up, dn in getattr(sh, 'RAIL_JUMPERS', []):
        nets[f'{ref}.1'] = up
        nets[f'{ref}.2'] = dn

    blocks, geo = {}, {}
    for ref in parts:
        lib_id = parts[ref][1]
        if lib_id not in blocks:
            blocks[lib_id] = resolve(lib_id)
            geo[lib_id] = (pins(blocks[lib_id]), extent(blocks[lib_id]))

    body = ['']
    used_power = set()

    # ---- occupancy -------------------------------------------------------------
    # Nothing may be drawn where something already is. Overlapping symbols do not just look
    # bad, they merge nets: two pins landing on the same coordinate are one node to KiCad.
    occupied = []

    def rect_free(x0, y0, x1, y1):
        for a0, b0, a1, b1 in occupied:
            if not (x1 <= a0 or a1 <= x0 or y1 <= b0 or b1 <= y0):
                return False
        return True

    def reserve(x0, y0, x1, y1):
        occupied.append((x0, y0, x1, y1))

    def slot(w, h, x, y, dx, dy, limit=40):
        """First free w x h box at or beyond (x, y), stepping outward along (dx, dy).

        Steps sideways as well as outward, so a column that is full does not stall the part.
        """
        for i in range(limit):
            for lateral in (0, 1, -1, 2, -2, 3, -3):
                cx = x + dx * G2 * i + (0 if dy else 0) + (G2 * lateral if dy else 0)
                cy = y + dy * G2 * i + (G2 * lateral if dx else 0)
                if rect_free(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2):
                    return cx, cy
        return None

    def sym(lib_id, ref, val, px, py, rot=0, hide_val=False, fp=''):
        if lib_id not in blocks:
            blocks[lib_id] = resolve(lib_id)
            geo[lib_id] = (pins(blocks[lib_id]), extent(blocks[lib_id]))
        _, (x0, y0, x1, y1) = geo[lib_id]
        s = (f'\t(symbol\n\t\t(lib_id "{lib_id}")\n\t\t(at {px:g} {py:g} {rot})\n'
             f'\t\t(unit 1)\n\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n'
             f'\t\t(on_board yes)\n\t\t(dnp no)\n\t\t(uuid "{u()}")\n')
        s += prop('Reference', ref, px + x0 - 1.0, py - y1 - 0.8, hide=ref.startswith('#'))
        s += prop('Value', val, px + x0 - 1.0, py - y1 + 1.2, hide=hide_val)
        s += prop('Footprint', fp, px, py, hide=True)
        s += prop('Datasheet', '', px, py, hide=True)
        for num in geo[lib_id][0]:
            s += f'\t\t(pin "{num}"\n\t\t\t(uuid "{u()}")\n\t\t)\n'
        s += (f'\t\t(instances\n\t\t\t(project "EPD-Magnet"\n\t\t\t\t(path "/{root_uuid}/{sheet_uuid}"\n'
              f'\t\t\t\t\t(reference "{ref}")\n\t\t\t\t\t(unit 1)\n'
              f'\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)\n')
        body.append(s)
        # reserve the symbol's own box plus a little room for its reference text
        reserve(px + x0 - 1.0, py - y1 - 3.0, px + x1 + 1.0, py - y0 + 1.0)

    def wire(x1, y1, x2, y2):
        if (x1, y1) == (x2, y2):
            return
        # a wire is not just ink: anything dropped on it joins its net
        reserve(min(x1, x2) - 0.6, min(y1, y2) - 0.6, max(x1, x2) + 0.6, max(y1, y2) + 0.6)
        body.append(f'\t(wire\n\t\t(pts\n\t\t\t(xy {x1:g} {y1:g}) (xy {x2:g} {y2:g})\n\t\t)\n'
                    f'\t\t(stroke (width 0) (type default))\n\t\t(uuid "{u()}")\n\t)\n')

    def junction(x, y):
        body.append(f'\t(junction\n\t\t(at {x:g} {y:g})\n\t\t(diameter 0)\n'
                    f'\t\t(color 0 0 0 0)\n\t\t(uuid "{u()}")\n\t)\n')

    def label(net, x, y, ang, left):
        reserve(x - (len(net) * 0.9 if left else 0) - 1, y - 1.6,
                x + (0 if left else len(net) * 0.9) + 1, y + 1.6)
        kindl = 'label' if net.startswith('n_') else 'global_label'
        shape = '' if kindl == 'label' else '\t\t(shape input)\n'
        body.append(f'\t({kindl} "{net}"\n\t\t(at {x:g} {y:g} {ang})\n{shape}'
                    f'\t\t(fields_autoplaced yes)\n'
                    f'\t\t(effects\n\t\t\t(font (size 1.27 1.27))\n'
                    f'\t\t\t(justify {"right" if left else "left"})\n\t\t)\n'
                    f'\t\t(uuid "{u()}")\n\t)\n')

    def power(net, x, y):
        """A power symbol at (x,y). GND draws downward, every other rail upward."""
        global PWR_N
        PWR_N += 1
        n = PWR_N
        used_power.add(net)
        sym(f'Karti:{net}', f'#PWR{n:02d}', net, x, y, 0, hide_val=False)

    def nc(x, y):
        body.append(f'\t(no_connect\n\t\t(at {x:g} {y:g})\n\t\t(uuid "{u()}")\n\t)\n')

    OUT = {0: (-1, 0), 90: (0, 1), 180: (1, 0), 270: (0, -1)}
    LBLA = {(-1, 0): 180, (1, 0): 0, (0, 1): 270, (0, -1): 90}
    G2 = 2.54

    def abs_pin(lib_id, ref_xy, num):
        px, py = ref_xy
        lx, ly, ang, _t = geo[lib_id][0][num]
        return px + lx, py - ly, ang

    # ---- lay the resources out in a grid of blocks ------------------------------
    # Block size comes from the symbol, not from a fixed grid: these range from a 3-pin FET to
    # a 41-pin module, and a fixed 95 x 80 grid let the tall ones overlap their neighbours,
    # which merged unrelated nets.
    # Room either side must cover the widest run of shunt columns this part actually has -
    # U1 carries fourteen on one side, which is 35 mm of columns. A fixed margin let them run
    # into the neighbouring block and merge its nets.
    side_need = {}
    for r in resources:
        per_side = {}
        for d, (orf, opin) in owner.items():
            if orf != r or kind.get(d) != 'shunt':
                continue
            lp = geo[parts[r][1]][0].get(opin)
            if lp:
                per_side[lp[2]] = per_side.get(lp[2], 0) + 1
        side_need[r] = 22.0 + 2.54 * (max(per_side.values()) if per_side else 0) + 10.0

    pos, shelf_y, shelf_h, cx = {}, 40.0, 0.0, 30.0
    for r in resources:
        SIDE = side_need[r]
        _, (x0, y0, x1, y1) = geo[parts[r][1]]
        w = (x1 - x0) + 2 * SIDE
        h = (y1 - y0) + 30.0
        if cx + w > SHEET_W - 25:
            cx = 30.0
            shelf_y += shelf_h + 16.0
            shelf_h = 0.0
        pos[r] = (snap(cx - x0 + SIDE), snap(shelf_y + y1 + 12.0))
        cx += w + 10.0
        shelf_h = max(shelf_h, h)
    block_bottom = shelf_y + shelf_h + 20.0

    drawn = set()

    for r in resources:
        lib_id = parts[r][1]
        px, py = pos[r]
        sym(lib_id, r, parts[r][2], px, py, 0, fp=parts[r][3])
        drawn.add(r)

        owned = {}
        for d, (orf, opin) in owner.items():
            if orf == r:
                owned.setdefault(opin, []).append(d)

        lane = {}            # outward column index already used, per side
        for num in geo[lib_id][0]:
            net = nets.get(f'{r}.{num}')
            tipx, tipy, ang = abs_pin(lib_id, (px, py), num)
            dx, dy = OUT[ang]
            if net is None:
                nc(tipx, tipy)
                continue
            nx, ny = tipx + dx * G2, tipy + dy * G2
            wire(tipx, tipy, nx, ny)

            mine = [d for d in owned.get(num, []) if d not in drawn]
            shunts = [d for d in mine if kind.get(d) == 'shunt']
            serieses = [d for d in mine if kind.get(d) == 'series']

            # shunt parts hang off the node, down to ground
            # Each shunt gets its own column, stepping outward from the symbol. Sharing a
            # column let caps on adjacent pins overlap, which merged unrelated nets - U1's
            # VPOS, VNEG, V3P3 and VCOM all came out shorted together.
            k = 0
            for d in shunts:
                dlib = parts[d][1]
                if dlib not in blocks:
                    blocks[dlib] = resolve(dlib)
                    geo[dlib] = (pins(blocks[dlib]), extent(blocks[dlib]))
                lp = geo[dlib][0]
                if '1' not in lp or '2' not in lp:
                    continue
                span = abs(lp['1'][1]) + abs(lp['2'][1])
                # the part, its ground symbol below it, and the drop wire above it
                need_h = span + 4 * G2
                # the slot must be free AND the path from the node to it must be clear, or a
                # later wire gets drawn straight through an earlier part and merges the nets
                found = None
                for cand in range(1, 40):
                    cx_ = snap(nx + dx * G2 * (cand + 1) if dy == 0 else nx + G2 * (cand + 1))
                    cy_c = snap(ny + need_h / 2 + G2)
                    if not rect_free(cx_ - 1.5 * G2, cy_c - need_h / 2,
                                     cx_ + 1.5 * G2, cy_c + need_h / 2):
                        continue
                    lo, hi = (min(nx, cx_), max(nx, cx_))
                    if not rect_free(lo + 0.1, ny - 0.5, hi - 0.1, ny + 0.5):
                        continue
                    found = (cx_, cy_c)
                    break
                if not found:
                    continue
                sx, scy = snap(found[0]), snap(found[1])
                sym(dlib, d, parts[d][2], sx, scy, 0, fp=parts[d][3])
                drawn.add(d)
                a1 = pin_xy(lp, '1', sx, scy, 0)
                a2 = pin_xy(lp, '2', sx, scy, 0)
                top, bot = (a1, a2) if a1[1] < a2[1] else (a2, a1)
                # orthogonal: out from the node, then down into the part
                wire(nx, ny, sx, ny)
                wire(sx, ny, top[0], top[1])
                junction(nx, ny)
                tgt = rail_of.get(d, 'GND')
                if tgt == 'GND':
                    power('GND', bot[0], bot[1])
                else:
                    # a pull-up reads better the other way up, but keeping one orientation
                    # keeps the wiring unambiguous; the rail symbol says which rail it is
                    power(tgt, bot[0], bot[1])

            # what terminates the node itself
            if serieses:
                d = serieses[0]
                dlib = parts[d][1]
                if dlib not in blocks:
                    blocks[dlib] = resolve(dlib)
                    geo[dlib] = (pins(blocks[dlib]), extent(blocks[dlib]))
                lp = geo[dlib][0]
                if '1' in lp and '2' in lp:
                    span = abs(lp['1'][1]) + abs(lp['2'][1])
                    drot = 90 if dy == 0 else 0
                    ex, ey = snap(nx + dx * (G2 + span / 2)), snap(ny + dy * (G2 + span / 2))
                    sym(dlib, d, parts[d][2], ex, ey, drot, fp=parts[d][3])
                    drawn.add(d)
                    # where the pins REALLY are once the part is rotated
                    a1 = pin_xy(lp, '1', ex, ey, drot)
                    a2 = pin_xy(lp, '2', ex, ey, drot)
                    near, far_p = (a1, a2) if (
                        (a1[0] - nx) ** 2 + (a1[1] - ny) ** 2 <
                        (a2[0] - nx) ** 2 + (a2[1] - ny) ** 2) else (a2, a1)
                    wire(nx, ny, near[0], near[1])
                    other = [n for pn, n in pins_of[d] if n != net]
                    onet = other[0] if other else None
                    endx, endy = far_p[0] + dx * G2, far_p[1] + dy * G2
                    wire(far_p[0], far_p[1], endx, endy)
                    if onet and is_rail(onet):
                        power(onet, endx, endy)
                    elif onet:
                        label(onet, endx, endy, LBLA[(dx, dy)], dx < 0)
                    # Do NOT stop here. The node's own net carries on to other parts, and
                    # skipping its termination fragmented VBUS and left IC4.5 stranded.

            if serieses or shunts:
                junction(nx, ny)
            if is_rail(net):
                power(net, nx + dx * G2, ny + dy * G2)
                wire(nx, ny, nx + dx * G2, ny + dy * G2)
            else:
                label(net, nx, ny, LBLA[(dx, dy)], dx < 0)

    # ---- PWR_FLAG on rails nothing drives ---------------------------------------
    # A power symbol marks a net as a supply; it does not assert that something drives it.
    # Rails fed from a connector, a passive or a series jumper still need the flag.
    fx, fy = 30.48, snap(SHEET_H - 30)
    for net in getattr(sh, 'NEEDS_PWR_FLAG', []):
        wire(fx, fy, fx, fy - G2)
        if is_rail(net):
            power(net, fx, fy)
        else:
            label(net, fx, fy, 0, False)
        global PWR_N
        PWR_N += 1
        sym('power:PWR_FLAG', f'#FLG{PWR_N:02d}', 'PWR_FLAG', fx, fy - G2, 0, hide_val=True)
        fx += 30.48          # 12 x 2.54: 30.0 is not a grid multiple and put the whole row off-grid
        if fx > SHEET_W - 40:
            fx, fy = 30.48, fy - 15.24

    # ---- anything not drawn beside a resource: a tidy row at the bottom ---------
    leftover = [p for p in parts if p not in drawn]
    # The headline readability metric. A discrete in this row is one the generator failed
    # to place beside the resource it serves, which is the exact defect the style standard
    # exists to prevent: you cannot tell which capacitor belongs to which pin by looking.
    # Driving this to (near) zero is what "neaten the schematic" means in numbers.
    _own = [r for r in leftover if re.match(r'^(R|C|L|D)\d', r)]
    LEFTOVER_REPORT.append((sh.__name__, len(leftover), len(_own), len(parts)))
    lx, ly = 30.0, snap(block_bottom)
    for ref in leftover:
        lib_id = parts[ref][1]
        if lib_id not in blocks:
            blocks[lib_id] = resolve(lib_id)
            geo[lib_id] = (pins(blocks[lib_id]), extent(blocks[lib_id]))
        sym(lib_id, ref, parts[ref][2], snap(lx), snap(ly), 0, fp=parts[ref][3])
        for num in geo[lib_id][0]:
            net = nets.get(f'{ref}.{num}')
            tipx, tipy, ang = abs_pin(lib_id, (snap(lx), snap(ly)), num)
            dx, dy = OUT[ang]
            if net is None:
                nc(tipx, tipy)
                continue
            nx, ny = tipx + dx * G2, tipy + dy * G2
            wire(tipx, tipy, nx, ny)
            if is_rail(net):
                power(net, nx, ny)
            else:
                label(net, nx, ny, LBLA[(dx, dy)], dx < 0)
        lx += 20.0
        if lx > SHEET_W - 40:
            lx = 30.0
            ly += 24.0

    libs = ''
    for lib_id, blk in sorted(blocks.items()):
        name = lib_id.split(':', 1)[1]
        libs += re.sub(r'^\t\(symbol "' + re.escape(name) + r'"',
                       f'\t\t(symbol "{lib_id}"', blk, count=1).replace('\n\t', '\n\t\t') + '\n'

    out = (f'(kicad_sch\n\t(version 20260306)\n\t(generator "karti_gen_schematic")\n'
           f'\t(generator_version "10.0")\n\t(uuid "{sheet_uuid}")\n'
           f'\t(paper "A2")\n\t(lib_symbols\n{libs}\t)\n{"".join(body)})\n')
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
        for ref, up, dn in getattr(sh, 'RAIL_JUMPERS', []):
            kinds.setdefault(up, set()).add('passive')
            kinds.setdefault(dn, set()).add('passive')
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
    # A rail that only ever meets passives and power symbols has nothing asserting it is
    # driven, so it needs a flag. Nets reached only through a series jumper were being missed
    # because they appear in RAIL_JUMPERS rather than in NETS.
    return {n for n, k in kinds.items()
            if (any(t.startswith('power_in') for t in k) or n in POWER_SET)
            and not any(t.startswith('power_out') or t == 'output' for t in k)}
    # 'output' counts. U1.15 (TPS65185 VCOM) is an Output pin that drives the VCOM rail;
    # flagging it as well put a Power output against an Output, which KiCad calls a conflict.


def main():
    design = os.path.join(ROOT, 'hardware/design')
    hw = os.path.join(ROOT, 'hardware')
    files = [f for f in sorted(os.listdir(design)) if re.match(r'sheet0\d_.*\.py$', f)]
    mods = [load(os.path.join(design, f)) for f in files]
    _m = _load_source('ksym', os.path.join(ROOT, 'hardware/lib/symbols.py'))
    POWER_SET.update(getattr(_m, 'POWER_RAILS', []))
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
               # Every sheet instance needs a page here, not just the root. With only "/"
               # declared, KiCad reports the schematic as having annotation errors even
               # though every reference is unique and resolved.
               f'\t(sheet_instances\n\t\t(path "/"\n\t\t\t(page "1")\n\t\t)\n'
               + ''.join(f'\t\t(path "/{su}"\n\t\t\t(page "{i + 2}")\n\t\t)\n'
                         for i, (_n, su) in enumerate(sheets))
               + f'\t)\n'
               f'\t(embedded_fonts no)\n)\n')
    open(os.path.join(hw, 'EPD-Magnet.kicad_sch'), 'w').write(rootsch)
    print(f"  EPD-Magnet.kicad_sch  root, {len(sheets)} sub-sheets")
    tot_l = sum(r[2] for r in LEFTOVER_REPORT)
    tot_p = sum(r[3] for r in LEFTOVER_REPORT)
    print("\n  readability: discretes NOT placed beside the resource they serve")
    for name, lo, own, allp in LEFTOVER_REPORT:
        print(f"    {name:<16} {own:>3} stranded of {allp:>3} parts")
    print(f"    {'TOTAL':<16} {tot_l:>3} stranded of {tot_p:>3} parts"
          f"   <- drive to zero")


if __name__ == '__main__':
    main()
