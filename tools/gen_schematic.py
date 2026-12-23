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
import sys as _sys
_sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import kicad_paths
import branding
import importlib.util, math, os, re, sys, uuid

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
KICAD = kicad_paths.symbol_dir()
LOCAL = {'Karti': os.path.join(ROOT, 'hardware/lib/Karti.kicad_sym')}
G = 2.54
SHEET_W, SHEET_H = 594.0, 420.0          # A2 - blocks need room to breathe
_libs = {}
BRAND = {}
SHEET_N = [0, 0]

# Rails that get a power symbol rather than a label (schematic-style.md rule 3).
POWER_SET = set()
CROSS_SHEET = set()


def disp(net):
    """What the net is CALLED ON PAPER.

    R6: the n_ prefix is how a net is keyed in the design tables - it never belonged on
    the drawing. A reader seeing n_CC1 and CC1 cannot know whether they are one net, and
    44 labels printed that way. Stripping is only safe while no two nets collapse onto
    one name, which is not automatic: n_EPDF_CS and EPDF_CS were the two sides of U4's
    level shifter and stripping would have shorted across it. check_disp_collisions()
    refuses the run if that is ever true again.
    """
    return net[2:] if net.startswith('n_') else net
# net -> the sheet names it appears on, for each sheet's SHEET CONNECTIONS table
NET_SHEETS = {}
PWR_N = 0
# How far a discrete may sit from the pin it serves before a label beats a wire.
MAXRUN = 34.0
LEFTOVER_REPORT = []
FLOW_REPORT = []
FLOW_POS = {}
_DIST = []
_U1 = []
_BOXBLK = []
_BSEEN = set()

_OVPAIRS = []
# What each block had to fall back to a labelled group, learned from a first pass. Block
# footprints are sized from it on the second pass, so a block reserves room for its OWN
# labelled parts instead of the next block being packed on top of them. One pass cannot
# know this: whether a part fits beside its pin is only settled by trying.
MISC_HINT = {}
_DBG = []
BOXOVL = []
# Every time a power symbol could NOT sit level with its siblings. Staggering is allowed
# only when something is genuinely in the way, so each one of these has to be justified.
STAGGER = []
STACKED = []
EXTENT = []
NOTES_DROPPED = []
# Straight segments were drawn with no safety check at all. wire_safe() is consulted only
# when a route needs an elbow, and only about the two candidate corners - so a stub that
# ends on a foreign wire became a T, silently, and the netlist diff 50 lines later was the
# first anyone heard of it. That is how a body-aware elbow chooser shorted n_LED into
# ADC_BATT. Every segment is tested now, and an unsafe one fails the run where it is drawn.
WIRE_UNSAFE = []
FLAGS_DROPPED = []
DIAGONALS = []
TEXTOVL = []
# Every visible piece of text, with the box it occupies: (x0, y0, x1, y1, what). The review
# criterion is that a designator and its value are readable beside every part, that no text
# overlaps other text, and that no wire runs through text. None of that is visible to ERC,
# so it is measured here.
TEXT_BOXES = []
READ_REPORT = []
_tmark = [0]
OVERFLOW = []

# hardware/design/layout.py - the composition the generator is told to draw, as data.
# Formatting used to live in the .kicad_sch, where a regeneration destroys it, a KiCad
# save rewrites the whole file around it, and nobody can review it. It lives here instead,
# the way SILK positions live in placement.py on the board side: honoured where it can be,
# and REPORTED wherever it cannot. An anchor that is quietly ignored is worse than no
# anchor, because the table then describes a drawing that does not exist.
LAYOUT = {}
LAYOUT_REPORT = []
LAYOUT_EMIT = []

# ---- overlap, measured as one thing instead of four -----------------------------------
# Ty, 2026-12-02: "there shouldn't be overlap on any of the sheets between components,
# nets, labels, wires/traces, notes, designators, values... the only overlap that is okay
# is if traces overlap each other where it makes sense."
#
# The generator used to measure overlap in three separate places that each knew about two
# kinds of object: symbol/symbol in one, text/text and wire/text in another, block/block in
# a third. Nothing measured text on a SYMBOL BODY, which is the defect you actually see -
# "PSRAM" printed down the middle of the module across its pin names, the AP2112K pin names
# inside the regulator bodies. Nothing measured a wire through a part either.
#
# So it is one pass over one registry of everything drawn, and every pair class is counted.
# OVL_CLASSES is the whole list on purpose: a class that is not here is a class nobody is
# measuring, and that should be obvious from reading this tuple rather than from reading
# the code that happens to populate it.
OVL = []
OVL_CLASSES = ('symbol/symbol', 'symbol/text', 'text/text',
               'wire/symbol', 'wire/text', 'wire/wire', 'border/content')
# A pin ends ON the symbol's extent edge and a wire has to reach it, so the interior is
# tested inset by this much. Below it, every legitimate pin connection reads as a collision.
INSET = 0.5
REGISTRY_SHORT = []


_ACCS = (WIRE_UNSAFE, LEFTOVER_REPORT, FLOW_REPORT, _DIST, _U1, _BOXBLK, _OVPAIRS, _DBG, BOXOVL, OVERFLOW, STACKED, EXTENT, NOTES_DROPPED, FLAGS_DROPPED, DIAGONALS, TEXT_BOXES, TEXTOVL, READ_REPORT, LAYOUT_REPORT, LAYOUT_EMIT, OVL, REGISTRY_SHORT, STAGGER)


def _ovl(a, b, inset_a=0.0, inset_b=0.0):
    """Overlapping area of two rects, each shrunk by its own inset. 0 if they only touch."""
    ax0, ay0, ax1, ay1 = a[0] + inset_a, a[1] + inset_a, a[2] - inset_a, a[3] - inset_a
    bx0, by0, bx1, by1 = b[0] + inset_b, b[1] + inset_b, b[2] - inset_b, b[3] - inset_b
    w = min(ax1, bx1) - max(ax0, bx0)
    h = min(ay1, by1) - max(ay0, by0)
    return w * h if w > 0 and h > 0 else 0.0


def measure_overlaps(sheet, symbols, texts, wires, boxes, all_rects=()):
    """Every drawn pair that overlaps, by class. One pass, one registry, no exceptions.

    symbols: (x0, y0, x1, y1, ref)        texts: (x0, y0, x1, y1, what)
    wires:   (x1, y1, x2, y2, net)        boxes: {name: (x0, y0, x1, y1)}

    Wire-on-wire is the one case where overlap can be legitimate - two nets crossing at a
    point is normal schematic drawing and KiCad does not join them. A shared SPAN is not
    legitimate: it is the same copper drawn twice, it hides which net a segment belongs to,
    and it is what left a 2.54 mm stub poking out of the VBUS symbol above IC4. So
    crossings are ignored and collinear overlaps are counted.
    """
    found = []

    def add(cls, a, b, area):
        found.append((sheet, cls, a, b, round(area, 2)))

    for i in range(len(symbols)):
        ax0, ay0, ax1, ay1, aref = symbols[i]
        for j in range(i + 1, len(symbols)):
            bx0, by0, bx1, by1, bref = symbols[j]
            # 1 mm^2 floor: a part and its ground symbol share an edge by design, and
            # counting that makes the number meaningless.
            # No inset here. Two symbols never connect by touching, so shrinking them
            # only hides real collisions: at INSET on both, this read 0 on a sheet the
            # old metric scored 2.
            ar = _ovl((ax0, ay0, ax1, ay1), (bx0, by0, bx1, by1))
            if ar > 1.0:
                add('symbol/symbol', aref, bref, ar)

    for sx0, sy0, sx1, sy1, sref in symbols:
        for tx0, ty0, tx1, ty1, twhat in texts:
            # A symbol's OWN designator and value are drawn beside it and are allowed to
            # touch its extent; they are not allowed to sit on its body.
            # Also no inset: text on a body is the defect, and 0.5 mm of it is still
            # text on a body. The area floor absorbs text that merely abuts the extent.
            ar = _ovl((sx0, sy0, sx1, sy1), (tx0, ty0, tx1, ty1))
            if ar > 0.5:
                add('symbol/text', sref, twhat, ar)

    for i in range(len(texts)):
        ax0, ay0, ax1, ay1, aw = texts[i]
        for j in range(i + 1, len(texts)):
            bx0, by0, bx1, by1, bw = texts[j]
            ar = _ovl((ax0, ay0, ax1, ay1), (bx0, by0, bx1, by1))
            if ar > 0.1:
                add('text/text', aw, bw, ar)

    for x1, y1, x2, y2, net in wires:
        seg = (min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))
        for sx0, sy0, sx1, sy1, sref in symbols:
            # Only the interior counts: a wire MUST reach the pin on the edge.
            ix0, iy0 = max(seg[0], sx0 + INSET), max(seg[1], sy0 + INSET)
            ix1, iy1 = min(seg[2], sx1 - INSET), min(seg[3], sy1 - INSET)
            if ix1 - ix0 > 0.3 and iy1 - iy0 > -0.01 and (ix1 - ix0) > 0.3:
                add('wire/symbol', net or '(unnamed)', sref, (ix1 - ix0) + (iy1 - iy0))
            elif iy1 - iy0 > 0.3 and ix1 - ix0 > -0.01:
                add('wire/symbol', net or '(unnamed)', sref, iy1 - iy0)
        for tx0, ty0, tx1, ty1, twhat in texts:
            if abs(y1 - y2) < 0.01:
                if ty0 + 0.3 < y1 < ty1 - 0.3 and min(x1, x2) < tx1 - 0.3 and tx0 + 0.3 < max(x1, x2):
                    add('wire/text', net or '(unnamed)', twhat, 0.0)
            elif abs(x1 - x2) < 0.01:
                if tx0 + 0.3 < x1 < tx1 - 0.3 and min(y1, y2) < ty1 - 0.3 and ty0 + 0.3 < max(y1, y2):
                    add('wire/text', net or '(unnamed)', twhat, 0.0)

    for i in range(len(wires)):
        ax1, ay1, ax2, ay2, anet = wires[i]
        for j in range(i + 1, len(wires)):
            bx1, by1, bx2, by2, bnet = wires[j]
            if abs(ax1 - ax2) < 0.01 and abs(bx1 - bx2) < 0.01 and abs(ax1 - bx1) < 0.01:
                lo = max(min(ay1, ay2), min(by1, by2))
                hi = min(max(ay1, ay2), max(by1, by2))
                if hi - lo > 0.01:
                    add('wire/wire', f'{anet or "?"}@x{ax1:g}', bnet or '?', hi - lo)
            elif abs(ay1 - ay2) < 0.01 and abs(by1 - by2) < 0.01 and abs(ay1 - by1) < 0.01:
                lo = max(min(ax1, ax2), min(bx1, bx2))
                hi = min(max(ax1, ax2), max(bx1, bx2))
                if hi - lo > 0.01:
                    add('wire/wire', f'{anet or "?"}@y{ay1:g}', bnet or '?', hi - lo)

    # A border is a line, not an area: content may sit inside it, never ACROSS it.
    # Every rectangle counts - note borders and title tabs are borders too.
    named = {v: k for k, v in boxes.items()}
    for rb in (all_rects or list(boxes.values())):
        bx0, by0, bx1, by1 = rb
        name = named.get(rb, f'rect@{bx0:g},{by0:g}')
        for things, cls in ((symbols, 'symbol'), (texts, 'text')):
            for x0, y0, x1, y1, what in things:
                inside = bx0 <= x0 and bx1 >= x1 and by0 <= y0 and by1 >= y1
                outside = x1 <= bx0 or x0 >= bx1 or y1 <= by0 or y0 >= by1
                if not inside and not outside:
                    if min(x1, bx1) - max(x0, bx0) > 0.3 and min(y1, by1) - max(y0, by0) > 0.3:
                        add('border/content', name, f'{cls}:{what}', 0.0)

    OVL.extend(found)
    return found


def _mark():
    return [len(a) for a in _ACCS]


def _rewind(mark):
    """Discard what the first pass recorded, and only that.

    The first pass exists solely to learn which parts fall back to a labelled group; its
    numbers must not reach the report, or every count is doubled and the shunt distances
    mix two different layouts. Truncating to a mark rather than clearing keeps the sheets
    already measured - clearing threw away every earlier sheet's figures.
    """
    global PWR_N
    PWR_N = 0
    for acc, n in zip(_ACCS, mark):
        del acc[n:]
    _BSEEN.clear()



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


def _strip_properties(blk):
    """Remove every (property ...) form, matching parentheses properly.

    A regex cannot do this: the forms nest two deep via (effects (font ...)). An earlier
    attempt with one silently matched nothing, so the fix looked applied and changed no
    number - which is exactly how a wrong box survives. Power symbols kept a 7.4 mm box
    for a 1.27 mm graphic, because the hidden #PWR reference sits at y -3.81 and the
    value at +3.56, and those coordinates were being read as geometry.
    """
    out, i, n = [], 0, len(blk)
    while i < n:
        j = blk.find('(property', i)
        if j < 0:
            out.append(blk[i:])
            break
        out.append(blk[i:j])
        depth, k = 0, j
        while k < n:
            if blk[k] == '(':
                depth += 1
            elif blk[k] == ')':
                depth -= 1
                if depth == 0:
                    k += 1
                    break
            k += 1
        i = k
    return ''.join(out)


def extent(blk):
    """Bounding box of a library symbol's BODY and pins.

    The property entries are stripped first. A library symbol carries its field positions
    as `(at x y angle)` the same as everything else, and those sit well outside the body -
    so scanning them inflated every symbol's box. That box is what sizes the blocks, what
    the placer tests against, and what the overlap metric counts, so one regex was quietly
    distorting the whole layout and both of its measurements.
    """
    body = _strip_properties(blk)
    xs, ys = [], []
    for m in re.finditer(r'\((?:start|end|center|xy|at) ([-\d.]+) ([-\d.]+)', body):
        xs.append(float(m.group(1)))
        ys.append(float(m.group(2)))
    return (min(xs or [0]), min(ys or [0]), max(xs or [0]), max(ys or [0]))


OUTWARD = {0: (-1, 0), 90: (0, 1), 180: (1, 0), 270: (0, -1)}
LBL_ANGLE = {(-1, 0): 180, (1, 0): 0, (0, 1): 270, (0, -1): 90}


def snap(v):
    return round(v / G) * G


# Deterministic UUIDs. uuid4() meant that regenerating produced a byte-different file every
# time: every diff was noise, so nobody could see what a change actually did to the drawing -
# and the root and sheet UUIDs moved too, which are what the BOARD's footprint instance paths
# point at. Derived from the project, the sheet and a per-sheet counter instead, so a
# regeneration with no source change is a no-op and CI can assert exactly that.
_UUID_NS = uuid.uuid5(uuid.NAMESPACE_DNS, 'kartilabs.schematic')
_uuid_ctx = ['root']
_uuid_n = [0]


def u():
    _uuid_n[0] += 1
    return str(uuid.uuid5(_UUID_NS, f'{_uuid_ctx[0]}#{_uuid_n[0]}'))


def uuid_scope(name):
    """Restart the counter for a sheet, so each sheet's ids depend only on its own content.

    gen_sheet runs twice (the footprint-learning pass, then the real one); resetting here is
    what makes the second pass produce the same ids a single run would.
    """
    _uuid_ctx[0] = name
    _uuid_n[0] = 0


def load(path):
    m = _load_source(os.path.basename(path)[:-3], path)
    return m


# KiCad's schematic font is about 0.94 x the nominal size per character, and a line is
# about 1.2 x the size tall. Measured against the rendered PDF, not guessed.
CHAR_W, LINE_H = 0.94, 1.2


def text_box(v, x, y, size, justify):
    w, h = len(str(v)) * CHAR_W * size, LINE_H * size
    if 'right' in justify:
        x0 = x - w
    elif 'left' in justify:
        x0 = x
    else:
        x0 = x - w / 2            # KiCad centres text with no horizontal justify
    return x0, y - h / 2, x0 + w, y + h / 2


def in_bom(fp):
    """Whether a part is bought. The footprint decides, because DRC's parity check compares
    the two: test points and solder jumpers are bare copper, and writing "yes" for all of
    them put 38 on the parts order and 38 warnings on the board.
    """
    if ':' not in fp:
        return True
    lib, name = fp.split(':', 1)
    root = (os.path.join(ROOT, 'hardware/lib') if lib in LOCAL else kicad_paths.footprint_dir())
    path = os.path.join(root, f'{lib}.pretty', f'{name}.kicad_mod')
    if not os.path.exists(path):
        return True
    m = re.search(r'\(attr\b([^)]*)\)', open(path).read())
    return not (m and 'exclude_from_bom' in m[1])


def prop(k, v, x, y, hide=True, size=1.27, justify=''):
    if not hide and str(v).strip():
        TEXT_BOXES.append(text_box(v, x, y, size, justify) + (f'{k}:{v}',))
    s = f'\t\t(property "{k}" "{v}"\n\t\t\t(at {x:g} {y:g} 0)\n'
    if hide:
        s += '\t\t\t(hide yes)\n'
    j = f'\t\t\t\t(justify {justify})\n' if justify else ''
    s += (f'\t\t\t(effects\n\t\t\t\t(font (size {size} {size}))\n{j}\t\t\t)\n\t\t)\n')
    return s


# --------------------------------------------------------------------------- ownership
RAIL_PREFIX = ('GND', '3V3', '1V8', 'VBUS', 'VSYS', 'VBATT', 'VPOS', 'VNEG', 'VGG', 'VEE',
               'VCOM', 'EPD_3V3', 'ADC_DIV')


def is_rail(net):
    if not net:
        return False
    return net in POWER_SET



def sq(p, q):
    return (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2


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

    lib_of = {row[0]: row[1] for row in sh.PARTS}

    owner, kind, rail_of = {}, {}, {}
    for d in discretes:
        nets = [n for _, n in pins[d]]
        rails = [n for n in nets if n in POWER_SET]
        sig = [n for n in nets if n not in POWER_SET]
        # Bulk decoupling - a capacitor with one end on ground - does NOT go beside its pin.
        # A 48-pin PMIC has twenty of them, and crowding twenty capacitors around the symbol
        # is precisely what made this sheet unreadable. They are drawn as a comb in their own
        # titled block: one row, net labels up the stubs, a common ground wire along the
        # bottom. Everything that genuinely reads as part of a local circuit - pull-ups,
        # feedback dividers, RC filters, series elements, charge-pump caps across two live
        # nets - still sits at the pin it serves.
        if (lib_of.get(d, '').startswith('Device:C')
                and 'GND' in nets and set(nets) != {'GND'}):
            hot = [n for n in nets if n != 'GND'][0]
            cands = net_res.get(hot, [])
            if cands:
                owner[d] = cands[0]
            kind[d] = 'comb'
            rail_of[d] = hot
            continue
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
    uuid_scope(sh.SHEET)
    _tmark[0] = len(TEXT_BOXES)
    pins_of, resources, discretes, net_res, owner, kind, rail_of = classify(sh)

    parts = {p[0]: p for p in sh.PARTS}
    for ref, net in getattr(sh, 'TEST_POINTS', []):
        # Value carries the probed net: that is what KiCad shows on the sheet and what
        # the silkscreen will read, now that the reference is a bare number.
        # A test point with no footprint cannot be placed, which is why the board could
        # not be regenerated from this schematic at all. 1.5 mm pad: karti-pcb-dfm asks
        # for >= 1.0 mm so a pogo pin or a probe tip has something to land on.
        parts[ref] = (ref, 'Connector:TestPoint', net,
                      'TestPoint:TestPoint_Pad_D1.5mm', '')
    for ref, up, dn in getattr(sh, 'RAIL_JUMPERS', []):
        parts[ref] = (ref, 'Device:R', '0R', 'Resistor_SMD:R_0603_1608Metric',
                      'series rail jumper')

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
    # Two obstacle classes, because they are not equivalent.
    #   solids  - symbols, pins and labels. Nothing may overlap these: a pin landing on a
    #             wire, or on another pin, is a connection KiCad will honour.
    #   wires   - routed segments. A wire CROSSING another wire is not a connection in
    #             KiCad; only a junction connects them. Treating every wire as a hard
    #             obstacle to other wires is simply wrong, and it was what boxed in the
    #             outward paths and stranded most of the discretes.
    # So: placing a part checks both. Routing a wire checks only the solids.
    occupied = []
    _tags = []
    _cur = ['?']
    _boxes = []
    # Which block each thing drawn belongs to, RECORDED AS IT IS DRAWN. The boxes used to be
    # inferred from the ownership map, which knows nothing about ground symbols or labels -
    # so every block box cut its own grounds off. What a box encloses should be decided by
    # what was actually put inside it.
    _blk_cur = [None]
    _blk_owner = {}
    _lbl_boxes = []
    _wire_blk = []
    wires_box = []
    _wire_tag = []

    def rect_free(x0, y0, x1, y1, net=None):
        """Is this rectangle clear?

        With `net` given, wires carrying that net do not block: a symbol terminating its
        own rail sits ON that rail by definition, and counting it as a collision makes the
        test unusable for placing a power symbol at the end of its own stub.
        """
        for a0, b0, a1, b1 in occupied:
            if not (x1 <= a0 or a1 <= x0 or y1 <= b0 or b1 <= y0):
                return False
        for (a0, b0, a1, b1), wn in zip(wires_box, _wire_tag):
            if net is not None and wn == f'wire:{net}':
                continue
            if not (x1 <= a0 or a1 <= x0 or y1 <= b0 or b1 <= y0):
                return False
        return True

    def path_free_net(x0, y0, x1, y1, net):
        """May a wire of `net` run through here?

        Solids always block. Wires block only if they carry a DIFFERENT net: a run along
        its own rail is the rail, not a collision, and treating it as one was stopping
        caps from hanging off the very wire they belong on.
        """
        for a0, b0, a1, b1 in occupied:
            if not (x1 <= a0 or a1 <= x0 or y1 <= b0 or b1 <= y0):
                return False
        for (a0, b0, a1, b1), wn in zip(wires_box, _wire_tag):
            if wn == f'wire:{net}':
                continue
            if not (x1 <= a0 or a1 <= x0 or y1 <= b0 or b1 <= y0):
                return False
        return True

    def path_free(x0, y0, x1, y1):
        """May a wire run through here?

        Wires are treated as solid for routing too. KiCad does not join crossing wires, so
        letting them cross looked like free space - and it was, for the segments the placer
        controls. But the pin stubs and node terminators are drawn unconditionally, with no
        ability to reroute, and those landed endpoints on foreign wires: n_TS_PANEL merged
        back into n_TS and VSYS_SW into n_VB_SW. A placer that cannot reroute cannot be
        allowed to cross. The cost is some parts left unplaced; the alternative is a
        schematic that is wrong.
        """
        return rect_free(x0, y0, x1, y1)

    def reserve(x0, y0, x1, y1):
        occupied.append((x0, y0, x1, y1))
        _tags.append(_cur[0])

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
             f'\t\t(unit 1)\n\t\t(exclude_from_sim no)\n\t\t(in_bom {"yes" if in_bom(fp) else "no"})\n'
             f'\t\t(on_board yes)\n\t\t(dnp no)\n\t\t(uuid "{u()}")\n')
        # A narrow, tall symbol is a two-pin discrete. KiCad's own convention puts its
        # reference and value BESIDE it, not above it - and the 3 mm band that stacked text
        # reserves above each one is wider than a pin pitch, so it was blocking the outward
        # path of the pins above. Text to the side reads better and frees the band.
        narrow = (x1 - x0) < 5.0 and not ref.startswith('#')
        _boxes.append((px + x0, py - y1, px + x1, py - y0, ref))
        _blk_owner[ref] = _blk_cur[0]
        _cur[0] = f'sym:{ref}'
        if narrow:
            s += prop('Reference', ref, px + x1 + 1.3, py - 1.3, hide=False, justify='left')
            s += prop('Value', val, px + x1 + 1.3, py + 1.3, hide=hide_val, justify='left')
        else:
            # Both above the body. The value used to sit 1.2 mm BELOW the top edge, which
            # on a wide IC is inside the symbol, printed across the first rows of pin
            # labels - U1's part number ran straight through its VIN pins.
            s += prop('Reference', ref, px + x0 - 1.0, py - y1 - 2.9, hide=ref.startswith('#'))
            if ref.startswith('#'):
                # A power symbol's net name was drawn above-LEFT of its pennant, which runs
                # it straight back through the part the symbol hangs from - "3V3_NAND"
                # printed across its own pull-up resistor. Beside the pennant instead.
                s += prop('Value', val, px + x1 + 1.3, py - (y0 + y1) / 2,
                          hide=hide_val, justify='left')
            else:
                s += prop('Value', val, px + x0 - 1.0, py - y1 - 1.0, hide=hide_val)
        s += prop('Footprint', fp, px, py, hide=True)
        s += prop('Datasheet', '', px, py, hide=True)
        for num in geo[lib_id][0]:
            s += f'\t\t(pin "{num}"\n\t\t\t(uuid "{u()}")\n\t\t)\n'
        s += (f'\t\t(instances\n\t\t\t(project "EPD-Magnet"\n\t\t\t\t(path "/{root_uuid}/{sheet_uuid}"\n'
              f'\t\t\t\t\t(reference "{ref}")\n\t\t\t\t\t(unit 1)\n'
              f'\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)\n')
        body.append(s)
        # Reserve the symbol's box, plus room for its reference text only when that text is
        # actually shown. Power symbols hide their #PWR reference, so reserving 3 mm above
        # every one of them walled off a band at each node and blocked the outward run of
        # the pins above it - which is most of what was still stranding discretes.
        if narrow:
            # body plus the text beside it; nothing above
            reserve(px + x0 - 1.0, py - y1 - 0.6,
                    px + x1 + 1.0 + len(max(ref, val, key=len)) * 0.9, py - y0 + 1.0)
        else:
            if ref.startswith('#'):
                # A power symbol's reference is hidden and its graphic is small, so the
                # 1 mm skirt was mostly empty margin. It mattered: a positive-rail symbol
                # points UP, so its padded box reached into the band above its own pin -
                # and because pins are walked bottom-to-top, that is exactly the pin whose
                # outward run had not been drawn yet. One millimetre of nothing was
                # stranding the discretes on every rail pin above it.
                reserve(px + x0 - 0.3, py - y1 - 0.3,
                        px + x1 + 1.3 + (len(val) * CHAR_W * 1.27 + 0.6
                                         if not hide_val else 0.0),
                        py - y0 + 0.3)
            else:
                reserve(px + x0 - 1.0, py - y1 - 3.5, px + x1 + 1.0, py - y0 + 1.0)

    # The title block is a 110 x 34 mm frame in the bottom-right corner (tools/
    # gen_worksheet.py draws it). Nothing in the generator knew it was there, so blocks
    # were laid straight over it the moment the frame grew past KiCad's default.
    TB_W, TB_H, TB_M = 110.0, 34.0, 10.0
    reserve(SHEET_W - TB_M - TB_W - 4.0, SHEET_H - TB_M - TB_H - 4.0,
            SHEET_W, SHEET_H)

    wire_segs = []     # (x1, y1, x2, y2, net) - net is what the segment carries

    def on_seg(x, y, net):
        """Does (x, y) sit on a wire belonging to a DIFFERENT net?

        Wires may cross: KiCad only joins them where there is a junction. But a wire
        ENDPOINT landing on another wire is a T and does join. Allowing free crossing
        without this check merged n_TS with n_TS_PANEL and silently re-shorted R29 - and
        the netlist diff could not see it, because the merged result matched the import.
        """
        for a1, b1, a2, b2, n in wire_segs:
            if n == net:
                continue
            if a1 == a2:                      # vertical
                if abs(x - a1) < 0.3 and min(b1, b2) - 0.3 <= y <= max(b1, b2) + 0.3:
                    return True
            elif b1 == b2:                    # horizontal
                if abs(y - b1) < 0.3 and min(a1, a2) - 0.3 <= x <= max(a1, a2) + 0.3:
                    return True
        return False

    def _on_seg(px, py, a1, b1, a2, b2, tol=0.3):
        if abs(a1 - a2) < tol:                                   # vertical
            return abs(px - a1) < tol and min(b1, b2) - tol <= py <= max(b1, b2) + tol
        if abs(b1 - b2) < tol:                                   # horizontal
            return abs(py - b1) < tol and min(a1, a2) - tol <= px <= max(a1, a2) + tol
        return False

    def wire_safe(x1, y1, x2, y2, net):
        """May this segment be drawn without joining a foreign net?

        Crossing a foreign wire is fine - KiCad joins wires only at a junction. An
        ENDPOINT touching one is a T and does join, so the test has to run both ways:
        this wire's ends against existing wires, and existing ends against this wire.
        Checking only one direction is what let n_TS_PANEL merge back into n_TS.
        """
        for a1, b1, a2, b2, n in wire_segs:
            if n == net:
                continue
            if _on_seg(x1, y1, a1, b1, a2, b2) or _on_seg(x2, y2, a1, b1, a2, b2):
                return False
            if _on_seg(a1, b1, x1, y1, x2, y2) or _on_seg(a2, b2, x1, y1, x2, y2):
                return False
        return True

    _wire_bidx = []

    def wire(x1, y1, x2, y2, net=None):
        if (x1, y1) == (x2, y2):
            return
        if abs(x1 - x2) > 0.01 and abs(y1 - y2) > 0.01:
            # Never a diagonal. A sloped wire is not how anyone draws a schematic, it is
            # impossible to follow where it crosses others, and on a board it means
            # nothing. Break it at the elbow that is safe to use; if neither is, take the
            # first - two orthogonal segments are still better than one slope.
            for _ex, _ey in ((x2, y1), (x1, y2)):
                if wire_safe(x1, y1, _ex, _ey, net) and wire_safe(_ex, _ey, x2, y2, net):
                    wire(x1, y1, _ex, _ey, net)
                    wire(_ex, _ey, x2, y2, net)
                    return
            wire(x1, y1, x2, y1, net)
            wire(x2, y1, x2, y2, net)
            return
        # ---- never draw the same copper twice -----------------------------------
        # Ty found this on the sheet: a 2.54 mm stub poking out of the VBUS symbol above
        # IC4, where two collinear wires on the same net shared part of their length. It is
        # electrically harmless and it makes a reader doubt a connection, which is worse.
        #
        # This dropped ANY segment contained in a longer one on the same net, which took
        # wire/wire overlap to zero - and silently cut the GND and VBUS rails apart the
        # moment PR #8 made those runs load-bearing: 138 nets became 145, IC1.1 and the
        # four J3 shield pins fell off GND, D5.1 off VSYS_RAW. The reason is the KiCad rule
        # this generator already knows elsewhere: a wire ENDPOINT on another wire makes a
        # T, a pin at a wire's MIDPOINT makes nothing. Swallowing the short segment deletes
        # the endpoint that was doing the connecting and leaves the pin stranded mid-span.
        #
        # Containment is therefore not redundancy, and nothing in here can tell a
        # load-bearing endpoint from a cosmetic one - wire() has no pin registry to ask.
        # So only an exact duplicate is dropped. The seven cosmetic overlaps come back;
        # they are a drawing defect, and the alternative was a connectivity defect.
        for ox1, oy1, ox2, oy2, onet in wire_segs:
            if onet != net:
                continue
            if ((abs(x1 - ox1) < 0.01 and abs(y1 - oy1) < 0.01
                 and abs(x2 - ox2) < 0.01 and abs(y2 - oy2) < 0.01)
                    or (abs(x1 - ox2) < 0.01 and abs(y1 - oy2) < 0.01
                        and abs(x2 - ox1) < 0.01 and abs(y2 - oy1) < 0.01)):
                return                      # the very same span, already drawn
        if not wire_safe(x1, y1, x2, y2, net):
            # A straight run that would end on a foreign wire used to be drawn anyway.
            # Recording it is better than that, but the segment still has to GO somewhere:
            # step it off its own line and come back, which is what a person does when a
            # wire would land on another. Both ends are usually pins and cannot move, so
            # the jog goes in the middle. If no jog is clear, record it and let the run fail.
            _d1, _d2 = (0.0, 1.0) if abs(y1 - y2) < 0.01 else (1.0, 0.0)
            for _k in (1, -1, 2, -2):
                _ox, _oy = _d1 * _k * G2, _d2 * _k * G2
                _ax, _ay = x1 + _ox, y1 + _oy
                _bx, _by = x2 + _ox, y2 + _oy
                if (wire_safe(x1, y1, _ax, _ay, net) and wire_safe(_ax, _ay, _bx, _by, net)
                        and wire_safe(_bx, _by, x2, y2, net)):
                    wire(x1, y1, _ax, _ay, net)
                    wire(_ax, _ay, _bx, _by, net)
                    wire(_bx, _by, x2, y2, net)
                    return
            WIRE_UNSAFE.append((sh.SHEET, net, x1, y1, x2, y2))
        _wire_bidx.append(None)
        wire_segs.append((x1, y1, x2, y2, net))
        # a part dropped on a wire joins its net, so wires block PARTS - but not other wires
        wires_box.append((min(x1, x2) - 0.6, min(y1, y2) - 0.6,
                          max(x1, x2) + 0.6, max(y1, y2) + 0.6))
        _wire_tag.append(f'wire:{net}')
        _wire_blk.append((min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2), _blk_cur[0]))
        _wire_bidx[-1] = len(body)
        body.append(f'\t(wire\n\t\t(pts\n\t\t\t(xy {x1:g} {y1:g}) (xy {x2:g} {y2:g})\n\t\t)\n'
                    f'\t\t(stroke (width 0) (type default))\n\t\t(uuid "{u()}")\n\t)\n')

    def junction(x, y):
        body.append(f'\t(junction\n\t\t(at {x:g} {y:g})\n\t\t(diameter 0)\n'
                    f'\t\t(color 0 0 0 0)\n\t\t(uuid "{u()}")\n\t)\n')

    def label_box(net, x, y, ang, left):
        """Where a label's GLYPHS land.

        KiCad draws them off the wire the label attaches to: the anchor sits on the wire,
        the text beside it. The box has to come from the FONT - the reservation box is
        deliberately larger - or every label reads as a wire-through-text collision and
        buries the real ones.
        """
        gw, gh = len(disp(net)) * CHAR_W * 1.27, LINE_H * 1.27
        off = gh / 2 + 0.4
        if ang in (90, 270):
            ty0 = y - gw if ang == 90 else y
            return x - off - gh / 2, ty0, x - off + gh / 2, ty0 + gw
        tx0 = x - gw if left else x
        return tx0, y - off - gh / 2, tx0 + gw, y - off + gh / 2

    def label_end(nx, ny, dx, dy, net, ang, left):
        """How far out along the stub a label's text has clear air.

        Labels were dropped at a fixed point and never tested against anything, so they
        landed on a neighbouring part's designator and value - every remaining text
        collision on these sheets. Walk out along the wire the label is attached to;
        the anchor stays on that wire either way.
        """
        for d in range(0, 4):
            ex, ey = nx + dx * d * G2, ny + dy * d * G2
            if d and not wire_safe(nx, ny, ex, ey, net):
                break
            if rect_free(*label_box(net, ex, ey, ang, left), net):
                return ex, ey
        return nx, ny

    def label(net, x, y, ang, left):
        _cur[0] = f'lbl:{net}'
        _dn = disp(net)
        _lx0, _ly0 = x - (len(_dn) * 0.9 if left else 0) - 1, y - 1.6
        _lx1, _ly1 = x + (0 if left else len(_dn) * 0.9) + 1, y + 1.6
        reserve(_lx0, _ly0, _lx1, _ly1)
        if ang in (90, 270):
            _lx0, _ly0, _lx1, _ly1 = x - 1.6, y - len(_dn) * 0.9 - 1, x + 1.6, y + 1
        _tbx = label_box(net, x, y, ang, left)
        _lbl_boxes.append((_lx0, _ly0, _lx1, _ly1, _blk_cur[0]))
        TEXT_BOXES.append(_tbx + (f'label:{_dn}',))
        # A net that appears on more than one sheet must be a GLOBAL label. Local labels
        # are scoped to their sheet, so a local net spanning a split would silently come
        # apart - which is exactly what moving the PMIC onto its own sheet would have done
        # to n_TS_PANEL.
        # Locality is CROSS_SHEET, plus one thing CROSS_SHEET cannot see. The n_ prefix used
        # to be required as well, which made it a second source of truth for the same fact,
        # and it had drifted: SPI_CLK, SPI_MOSI and SPI_MISO live only on 02-mcu and were
        # drawn as global labels purely because nobody had prefixed them.
        #
        # A RAIL is global whether or not it leaves the sheet, because its power symbol
        # already is - KiCad scopes power symbols across the whole design. Making VBATT,
        # VBUS, VCOM, VPOS, VGG, VNEG, VEE, EPD_3V3, 3V3_MCU and 3V3_NAND local put a
        # sheet-scoped label beside a design-scoped symbol of the same name, which is
        # ambiguous and which ERC says so about: 10 x same_local_global_label.
        kindl = 'global_label' if (net in CROSS_SHEET or is_rail(net)) else 'label'
        shape = '' if kindl == 'label' else '\t\t(shape input)\n'
        body.append(f'\t({kindl} "{disp(net)}"\n\t\t(at {x:g} {y:g} {ang})\n{shape}'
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

    def rail_depth(net, dy):
        """How many grid steps out a rail's power symbol has to sit.

        GND draws DOWNWARD from its pin and every other rail draws UPWARD, so one of the
        two always draws back toward the part when the stub runs the other way - the
        pennant printed over the resistor's own pin line. One extra step in that case.
        """
        back = (dy > 0 and net != 'GND') or (dy < 0 and net == 'GND')
        return 2 if back else 1

    def pwr_rect(net, ex, ey):
        """What a power symbol ACTUALLY covers: the pennant AND its name.

        The name is drawn beside the pennant - prop('Value', ..., px + x1 + 1.3, justify
        left) - so it runs rightward only. rail_end used to test a box CENTRED on the
        pennant, which over-tested the empty side and under-tested the side the text is
        on, and sym() reserved len(val) * 1.0 mm when a 1.27 mm glyph is 1.194 mm wide.
        Both together are why 15 of the 17 symbol/text collisions were a rail name lying
        across the part next door - EPD_3V3_PANEL alone was 2.5 mm longer than reserved.
        """
        return (ex - 1.7, ey - 2.7,
                ex + 1.7 + 1.3 + len(net) * CHAR_W * 1.27 + 0.6, ey + 2.7)

    _rail_align = {}

    def rail_end(nx, ny, dx, dy, net, start=1, group=None):
        """Where a power symbol can sit at the end of this stub without hitting anything.

        A GND symbol draws downward and every other rail draws UPWARD, so a 3V3 symbol one
        grid below a resistor draws straight back up into it. Step out along the pin's own
        direction until the graphic has room; the box is symmetric so it covers both.
        """
        def _clash(ex, ey):
            a0, b0, a1, b1 = pwr_rect(net, ex, ey)
            tot = 0.0
            for c0, d0, c1, d1 in occupied:
                w = min(a1, c1) - max(a0, c0)
                h = min(b1, d1) - max(b0, d0)
                if w > 0 and h > 0:
                    tot += w * h
            return tot
        # ---- align first, stagger only when forced ------------------------------
        # Ty, 2026-12-02: "two pins that connect to ground, the ground symbols don't need
        # to be staggered to one another if they aren't in the way of another component."
        #
        # Every symbol used to search outward independently and take the first clear spot,
        # so two grounds leaving the same part landed at different depths whenever the
        # first one happened to take the shallow slot. Nothing was in the way; they were
        # staggered because the search ran one at a time. Siblings now try the depth their
        # group already settled on BEFORE searching, so the default is a straight line and
        # a step out has to be earned.
        if group is not None and group in _rail_align:
            _d = _rail_align[group]
            ex, ey = nx + dx * _d * G2, ny + dy * _d * G2
            if (wire_safe(nx, ny, ex, ey, net)
                    and rect_free(*pwr_rect(net, ex, ey), net)):
                return ex, ey
            STAGGER.append((sh.__name__, str(group[0]), net, _d))

        best, best_clash = None, None
        for _d in range(start, 8):
            ex, ey = nx + dx * _d * G2, ny + dy * _d * G2
            # A longer stub is a longer wire, and a wire ENDPOINT landing on a foreign wire
            # is a T - which is how stepping outward merged GND into ADC_BATT. Clear space
            # for the symbol is not enough; the run has to be safe as well.
            if not wire_safe(nx, ny, ex, ey, net):
                break
            # The test box used to be the symbol GRAPHIC alone, 3.4 mm wide. The rail
            # name printed beside it is len(net) * 0.9 mm - VPOS_PANEL is 9 mm - so the
            # name landed on whatever was next door while the test said the spot was
            # clear. That is 24 of the symbol/text collisions on these sheets, J1 and
            # IC3 among them. Test what actually gets drawn.
            if rect_free(*pwr_rect(net, ex, ey), net):
                if group is not None:
                    _rail_align[group] = _d
                return ex, ey
            # Nowhere is clear, so take the least bad. Falling back to the first candidate
            # is how a ground arrow ends up drawn through a resistor.
            c = _clash(ex, ey)
            if best_clash is None or c < best_clash:
                best, best_clash = (ex, ey), c
        return best or (nx + dx * start * G2, ny + dy * start * G2)

    def text(x, y, msg, size=2.0):
        # free text is justified 'left bottom', so the box sits above the anchor
        TEXT_BOXES.append((x, y - LINE_H * size, x + len(msg) * CHAR_W * size, y,
                           f'text:{msg[:28]}'))
        body.append(f'\t(text "{msg}"\n\t\t(exclude_from_sim no)\n\t\t(at {x:g} {y:g} 0)\n'
                    f'\t\t(effects\n\t\t\t(font (size {size} {size}))\n'
                    f'\t\t\t(justify left bottom)\n\t\t)\n\t\t(uuid "{u()}")\n\t)\n')

    all_rects = []

    def rect(x0, y0, x1, y1):
        # Every rectangle, not only the ones that go in _rects. _rects holds the named
        # block boxes; note borders and title tabs are rectangles too, and leaving them
        # out made border/content a floor that read like a measurement.
        all_rects.append((min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)))
        body.append(f'\t(rectangle\n\t\t(start {x0:g} {y0:g})\n\t\t(end {x1:g} {y1:g})\n'
                    f'\t\t(stroke (width 0.1524) (type solid))\n'
                    f'\t\t(fill (type none))\n\t\t(uuid "{u()}")\n\t)\n')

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
    # ---- order the blocks by signal flow ----------------------------------------
    # Blocks used to be packed in whatever order the parts table happened to yield, which
    # put the BQ24040 charger to the RIGHT of the regulators it feeds. Signal flow is not a
    # matter of taste - it is the first thing someone uses to read a sheet.
    #
    # The dependency graph comes from the pin electrical types already in the symbols: on
    # every net, the pins that drive it (power_out / output) feed the pins that consume it
    # (power_in / input). Ground and other undriven rails produce no edges, because a power
    # symbol drives nothing, so they do not tie the whole sheet into one blob.
    etype = {}
    for _r in resources:
        for _num, _pd in geo[parts[_r][1]][0].items():
            etype[(_r, _num)] = _pd[3]
    _drv, _snk = {}, {}
    for _key, _net in nets.items():
        if not _net:
            continue
        _ref, _num = _key.rsplit('.', 1)
        if _ref not in resources:
            continue
        _et = etype.get((_ref, _num), 'passive')
        if _et.startswith('power_out') or _et == 'output':
            _drv.setdefault(_net, set()).add(_ref)
        elif _et.startswith('power_in') or _et == 'input':
            _snk.setdefault(_net, set()).add(_ref)
    # A rail reaches its loads THROUGH the series jumpers, so a driver and its consumer are
    # never on the same net and the graph came out empty. Flow carries through a series part
    # (a jumper, a series resistor, an inductor, a diode); it does not carry through a shunt,
    # because a decoupling capacitor to ground would otherwise make every net downstream of
    # every other one via GND.
    bridge = {}
    for _d in discretes:
        if kind.get(_d) != 'series':
            continue
        _ns = [n for _pn, n in pins_of[_d] if n]
        if len(_ns) == 2 and _ns[0] != _ns[1]:
            bridge.setdefault(_ns[0], set()).add(_ns[1])
            bridge.setdefault(_ns[1], set()).add(_ns[0])

    def downstream(net0):
        seen, stack = {net0}, [net0]
        while stack:
            n = stack.pop()
            for m in bridge.get(n, ()):
                if m not in seen:
                    seen.add(m)
                    stack.append(m)
        return seen

    # Driver -> consumer edges alone are too sparse: on this design the power path runs
    # through pass-FETs, whose source and drain are passive pins, so a regulator and its
    # load are never joined. Fall back to plain adjacency and order by distance from the
    # sheet's principal part - the connector on the power sheet, the MCU on the others -
    # which is where a person's eye starts anyway.
    #
    # Nets joined by a series part count as one node, and nets that touch half the sheet
    # (ground, the main rail) are dropped: they connect everything to everything and would
    # flatten the ordering to nothing.
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    for _d in discretes:
        if kind.get(_d) != 'series':
            continue
        _ns = [n for _pn, n in pins_of[_d] if n]
        if len(_ns) == 2 and _ns[0] != _ns[1]:
            union(_ns[0], _ns[1])

    grp_res = {}
    for _key, _net in nets.items():
        if not _net:
            continue
        _ref = _key.rsplit('.', 1)[0]
        if _ref in resources:
            grp_res.setdefault(find(_net), set()).add(_ref)

    adj = {r: set() for r in resources}
    limit = max(2, len(resources) // 2)
    for _g, rs in grp_res.items():
        if len(rs) > limit:
            continue
        for a in rs:
            for b in rs:
                if a != b:
                    adj[a].add(b)

    # Genuinely DIRECTED edges, kept only to measure the rule "signal flows left to
    # right". They are sparse - a pass-FET breaks the chain - so they cannot order the
    # sheet, but every one of them is a real feed and must not be drawn backwards.
    # Counting an undirected graph instead gave a violation number that was half the edges
    # by construction and meant nothing.
    # A directed left-to-right metric is not computable on this design: the power path
    # runs through pass-FETs, whose source and drain are passive pins, so no driver and
    # consumer ever share a net group and the count was always zero. A metric that cannot
    # move is worse than none.
    #
    # What IS measurable, and is what actually makes a sheet hard to follow: connections
    # that have to travel between shelf rows rather than sitting side by side.
    directed = {(a, b) for a in adj for b in adj[a] if a < b}

    root = max(resources, key=lambda r: (len(geo[parts[r][1]][0]), r))
    rank = {root: 0}
    frontier = [root]
    while frontier:
        nxt = []
        for a in frontier:
            for b in sorted(adj[a]):
                if b not in rank:
                    rank[b] = rank[a] + 1
                    nxt.append(b)
        frontier = nxt
    far = (max(rank.values()) if rank else 0) + 1
    for r in resources:
        rank.setdefault(r, far)       # nothing connecting: park it on the right
    resources = sorted(resources, key=lambda r: (rank[r], r))
    FLOW_REPORT.append((sh.__name__,
                        [(r, rank[r]) for r in resources], directed))

    # ---- the layout table has the last word on block order ----------------------
    # The flow sort above is a good default and a poor authority: it ranks by distance
    # from the biggest part through an adjacency graph, which gets the broad strokes right
    # and has no opinion about the rest. Where someone has decided an order, that decision
    # is data in layout.py and it wins - but every disagreement is named, so the table can
    # never silently describe a sheet that has moved on without it.
    _flow_order = list(resources)
    _want = (LAYOUT.get('ORDER') or {}).get(sh.SHEET)
    if _want:
        _here = set(resources)
        _listed = [r for r in _want if r in _here]
        _extra = [r for r in resources if r not in set(_want)]
        resources = _listed + _extra
        for r in _want:
            if r not in _here:
                LAYOUT_REPORT.append((sh.SHEET, r, 'ORDER',
                    'is listed in layout.py but is not a block on this sheet. The table '
                    'is describing a part that has gone - delete the entry.'))
        for r in _extra:
            LAYOUT_REPORT.append((sh.SHEET, r, 'ORDER',
                'is a block on this sheet and is NOT in layout.py ORDER, so it was left '
                'where the flow sort put it, at the end. Add it where it belongs.'))

    # How wide a block's side region must be. The old estimate allowed 2.54 mm per shunt,
    # but a shunt column is 7.62 mm wide, so blocks were sized at a third of what they
    # needed and each IC's discretes ran into its neighbour's - the single largest cause of
    # parts failing to place.
    #
    # Columns are not one-per-shunt either. A shunt plus its ground symbol is ~20 mm tall
    # while pins are 2.54 mm apart, so what decides the column count is the most shunts
    # falling inside any 20 mm window down one side.
    COLW_ = 5 * 2.54
    CAPH_ = 20.0
    side_need = {}
    for r in resources:
        per_side = {}
        for d, (orf, opin) in owner.items():
            if orf != r or kind.get(d) != 'shunt':
                continue
            lp = geo[parts[r][1]][0].get(opin)
            if lp:
                per_side.setdefault(lp[2], []).append(lp[1])
        cols = 0
        for ys in per_side.values():
            for y_ in ys:
                cols = max(cols, sum(1 for z in ys if y_ - CAPH_ <= z <= y_))
        # A shunt can never land further out than MAXRUN now, so reserving a column for
        # every one of them sized U1's block at 223 mm when nothing could use more than
        # four columns of it. Over-reserved width is what pushed these sheets off the page.
        cols = min(cols, int(MAXRUN // COLW_))
        side_need[r] = 14.0 + COLW_ * cols + 14.0

    # A block's footprint has to include its decoupling comb, or the next block is packed
    # on top of it - which is exactly how the first run put D3's and D4's boxes through the
    # test-point table. Size it here, once, and the comb is then placed by formula instead
    # of nudged downward until it finds a gap.
    CPITCH, CPER, CROW = 4 * G2, 18, 42.0
    SHELF_GAP = 10.0
    comb_n = {r: sum(1 for d, (o, _p) in owner.items()
                     if o == r and kind.get(d) == 'comb') for r in resources}
    comb_w = {r: (min(n, CPER) * CPITCH + 20.0 if n else 0.0) for r, n in comb_n.items()}
    # Reserved height: the label stubs above the first row, (rows - 1) pitches, then the
    # last row's bus and ground symbol.
    comb_h = {r: (((n - 1) // CPER) * CROW + 50.0 if n else 0.0)
              for r, n in comb_n.items()}
    _hint = MISC_HINT.get(sh.__name__, {})
    misc_rows = {r: (((_hint.get(r, 0) - 1) // 6 + 1) if _hint.get(r) else 0)
                 for r in resources}
    misc_h = {r: (misc_rows[r] * 26.0 + 22.0 if misc_rows[r] else 0.0) for r in resources}
    # The labelled group is 6 columns at 22.86 mm. Leaving it out of the block's width is
    # how IC1's group grew sideways into J2's box.
    misc_w = {r: (min(_hint.get(r, 0), 6) * 22.86 + 20.0 if _hint.get(r) else 0.0)
              for r in resources}

    pos, shelf_y, shelf_h, cx = {}, 40.0, 0.0, 30.0
    right_of = {}       # block -> how far right of its anchor the next block may start
    shelf_no = 0
    # A part with a great many discretes gets a shelf to itself. U1 owns 39 of its
    # sheet's 51 parts - it is not one block among several, it is the sheet - and sharing
    # a row meant its capacitor columns ran into its neighbours. Alone on a shelf it has
    # the full width of the sheet either side. Dead space is cheap; an unreadable block
    # is not.
    # U1 used to need a shelf to itself: its discretes sat in columns either side and ran
    # into whatever shared the row. They are a comb underneath it now, so it needs its own
    # WIDTH no more than any other block - and reserving the whole sheet for it pushed the
    # last 110 mm of every sheet off the bottom edge. Only a block whose comb is genuinely
    # wider than half the sheet still takes a row of its own.
    _dense = {r for r in resources if comb_w[r] > SHEET_W / 2}
    for r in resources:
        SIDE = side_need[r]
        _, (x0, y0, x1, y1) = geo[parts[r][1]]
        # the group starts at the symbol's left edge, i.e. SIDE in from the block's
        # own left margin, so its width counts from there - not from the block edge
        w = max((x1 - x0) + 2 * SIDE, comb_w[r] + 20.0, SIDE + misc_w[r] + 10.0)
        h = (y1 - y0) + 30.0 + comb_h[r] + misc_h[r]
        if r in _dense and cx > 30.0:
            cx = 30.0                       # start its own shelf
            shelf_y += shelf_h + SHELF_GAP
            shelf_h = 0.0
            shelf_no += 1
        if cx + w > SHEET_W - 25:
            cx = 30.0
            shelf_y += shelf_h + SHELF_GAP
            shelf_h = 0.0
            shelf_no += 1
        if r in _dense:
            # Alone on its shelf, so centre it: both sides then have the whole sheet to
            # spread into. Left against the margin, its left-hand discretes were crammed
            # into 100 mm while 250 mm sat empty on the right.
            pos[r] = (snap((SHEET_W - (x1 + x0)) / 2), snap(shelf_y + y1 + 12.0))
        else:
            pos[r] = (snap(cx - x0 + SIDE), snap(shelf_y + y1 + 12.0))
        FLOW_POS[r] = (pos[r][0], shelf_no)
        if r in _dense:
            cx = SHEET_W                    # nothing else shares this row
            shelf_h = max(shelf_h, h)
            continue
        cx += w + 10.0
        right_of[r] = cx - pos[r][0]
        shelf_h = max(shelf_h, h)

    # ---- anchors from the layout table ------------------------------------------
    # The shelf packer above decides where a block lands from its width and the width
    # left on the shelf. That is a reasonable default and it is not a composition. An
    # anchor in layout.py overrides it outright.
    #
    # The only thing refused is an anchor off the paper, because honouring that one loses
    # the block entirely. Everything else is honoured AND reported - including an anchor
    # that merely agrees with the packer, which is how a table goes stale without anyone
    # noticing. What this does NOT check is whether the anchored block collides with
    # another: BOXOVL and OVERFLOW below measure that on the finished drawing, where the
    # comb and the discretes are known, and they measure it for every block rather than
    # only the anchored ones.
    _packed = dict(pos)
    _anch = (LAYOUT.get('ANCHOR') or {}).get(sh.SHEET) or {}
    for r in sorted(_anch):
        ax, ay = snap(float(_anch[r][0])), snap(float(_anch[r][1]))
        if r not in pos:
            LAYOUT_REPORT.append((sh.SHEET, r, 'ANCHOR',
                f'is anchored at ({ax:g}, {ay:g}) in layout.py but is not a block on this '
                f'sheet. Delete the entry.'))
            continue
        if not (10.0 <= ax <= SHEET_W - 10.0 and 10.0 <= ay <= SHEET_H - 10.0):
            LAYOUT_REPORT.append((sh.SHEET, r, 'ANCHOR',
                f'is anchored at ({ax:g}, {ay:g}), which is off the {SHEET_W:g} x '
                f'{SHEET_H:g} mm sheet. NOT honoured - the packer\'s {_packed[r]} was '
                f'kept, so the drawing does not match the table.'))
            continue
        # Compared with a tolerance, not for equality: the table stores decimals and the
        # packer works in floats, so 472.44 and 472.44000000000005 are the same position
        # and reporting 19 moves of 0.0 mm would bury the one that is real.
        moved = math.hypot(ax - _packed[r][0], ay - _packed[r][1])
        if moved > 0.01 and r not in ((LAYOUT.get('KEPT') or {}).get(sh.SHEET) or ()):
            LAYOUT_REPORT.append((sh.SHEET, r, 'ANCHOR',
                f'moved {moved:.1f} mm, from the packer\'s '
                f'({_packed[r][0]:g}, {_packed[r][1]:g}) to ({ax:g}, {ay:g}).'))
        pos[r] = (ax, ay)

    LAYOUT_EMIT.append((sh.SHEET, list(resources), dict(pos), _flow_order))

    block_bottom = max(shelf_y + shelf_h + 20.0,
                       max((y for _x, y in pos.values()), default=0.0) + 20.0)
    # Where the last shelf stopped, and how much width it left. The test-point table is a
    # reference table rather than a circuit, so it belongs in whatever space is going -
    # putting it below everything added 100 mm of height to a sheet that already had
    # 400 mm of unused width sitting beside the last block.
    # Measured from where the blocks ARE, not where the packer would have put them: an anchor
    # in KEPT can hold a block well to the right of the packer's choice, and trusting the
    # packer then dropped the table on top of it, failed, and sent it off the page.
    last_shelf = (max([cx] + [pos[r][0] + right_of[r] for r in right_of
                              if pos[r][1] >= shelf_y]), shelf_y, shelf_h)

    drawn = set()

    for r in resources:
        lib_id = parts[r][1]
        px, py = pos[r]
        _blk_cur[0] = r
        sym(lib_id, r, parts[r][2], px, py, 0, fp=parts[r][3])
        drawn.add(r)

        owned = {}
        for d, (orf, opin) in owner.items():
            if orf == r:
                owned.setdefault(opin, []).append(d)

        lane = {}            # outward column index already used, per side
        # Walk the pins BOTTOM to TOP. A shunt hangs ~18 mm below its pin while pins are
        # 2.54 mm apart, so one cap sits across the outward path of the next seven pins
        # under it. Going bottom-up, every column a pin's run crosses holds only caps that
        # hang BELOW that run, so the path stays clear and each part lands in the nearest
        # free column - which also reads as a tidy staircase rather than a scatter.
        _pin_order = sorted(geo[lib_id][0],
                            key=lambda n: -abs_pin(lib_id, (px, py), n)[1])
        # A connector with fourteen ground pins gets fourteen ground symbols at 2.54 mm
        # pitch: a solid smear rather than a drawing. Three or more pins on the same rail
        # leaving the same side run to one short bus and a single power symbol instead.
        # Electrically identical - and verify_netlist proves it pin-for-pin, which is the
        # only reason this is safe to do at all: the first attempt at ground bussing broke
        # nine nets and was only caught because something independent of ERC was looking.
        #
        # Restricted to vertical pin rows with no discretes anywhere on that side. A shunt
        # hanging off a bottom pin drops straight through the bus line, and a wire crossing
        # a wire endpoint is a connection, so bussing a side that owns parts would merge
        # whatever it touched.
        _side_has_parts = set()
        for _n, _ds in owned.items():
            if _ds:
                _side_has_parts.add(geo[lib_id][0][_n][2])
        _cand = {}
        for _n in geo[lib_id][0]:
            _net = nets.get(f'{r}.{_n}')
            _a = geo[lib_id][0][_n][2]
            if (not _net or not is_rail(_net) or owned.get(_n)
                    or _a in _side_has_parts or OUT[_a][0] != 0):
                continue
            _cand.setdefault((_net, _a), []).append(_n)
        bus_group = {n: k for k, ns in _cand.items() if len(ns) >= 3 for n in ns}
        bus_pts = {}
        # Several KiCad connector and module symbols STACK pins at one coordinate on
        # purpose - USB_C_Receptacle_USB2.0_16P puts its four grounds and its four shield
        # pins each at a single point, and the ESP32 module does the same with its grounds.
        # They are one node and you wire them once. Drawing a terminator per pin put four
        # ground symbols and four identical wires on top of each other.
        _tips = {}

        for num in _pin_order:
            net = nets.get(f'{r}.{num}')
            tipx, tipy, ang = abs_pin(lib_id, (px, py), num)
            dx, dy = OUT[ang]
            if net is None:
                nc(tipx, tipy)
                continue
            nx, ny = tipx + dx * G2, tipy + dy * G2
            _tip = (round(tipx, 2), round(tipy, 2))
            _first = _tips.get(_tip)
            _stacked = _first is not None
            if _stacked:
                # Two different nets at one coordinate is a short the symbol is hiding, not
                # a convention. Say so rather than drawing it.
                if nets.get(f'{r}.{_first}') != net:
                    STACKED.append((sh.__name__, r, _first, num, nets.get(f'{r}.{_first}'), net))
            else:
                _tips[_tip] = num
                wire(tipx, tipy, nx, ny, net)

            mine = [d for d in owned.get(num, []) if d not in drawn]
            shunts = [d for d in mine if kind.get(d) == 'shunt']
            serieses = [d for d in mine if kind.get(d) == 'series']

            # shunt parts hang off the node, down to ground
            # Each shunt gets its own column, stepping outward from the symbol. Sharing a
            # column let caps on adjacent pins overlap, which merged unrelated nets - U1's
            # VPOS, VNEG, V3P3 and VCOM all came out shorted together.
            k = 0
            # How far out along this pin's rail we have already run. Two things made every
            # candidate fail: the pin's own stub wire reserves the space at the node, so a
            # run starting exactly there always collided with it; and a second shunt on the
            # same pin re-tested the whole rail, which the first one had just reserved.
            # A rail is shared by everything hanging off it - that is what makes it a rail.
            rail_lo = rail_hi = None     # x span of this pin's rail already drawn at ny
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
                # the part, its ground symbol below it, the drop wire above it - and the
                # stub between the far pin and that symbol
                need_h = span + 6 * G2
                # Use the part's REAL width. A fixed 7.62 mm column is right for an 0603
                # and wrong for a switch: SW2 is 12 mm across, so it sat over its
                # neighbours' columns while the placer believed those were free, and every
                # run through them was rejected without anyone being able to see why.
                _e = geo[dlib][1]
                half_w_ = max(1.5 * G2, (_e[2] - _e[0]) / 2 + 1.0)
                # the slot must be free AND the path from the node to it must be clear, or a
                # later wire gets drawn straight through an earlier part and merges the nets
                # Search a TWO-dimensional field beside the pin. The previous version fixed
                # the vertical position and stepped only sideways, so every shunt on a side
                # competed for one horizontal band; once a few columns were taken the path to
                # every later pin was blocked. That single line stranded 79 of 82 discretes.
                #
                # Candidates are ranked by how far they sit from the pin they serve - a column
                # out costs more than a row down, because a cap two columns away still reads as
                # belonging to its pin while one twenty rows down does not.
                # Wide enough for the rail name beside the power symbol: at three grid
                # steps the name of one column's rail ran across the next column's part.
                COLW = 5 * G2
                # for a vertical pin: how far out to run before turning, and which side
                _bx0, _by0, _bx1, _by1 = geo[lib_id][1]
                vsgn = 1 if (nx - px) >= 0 else -1
                body_edge = (px + _bx1 + G2) if vsgn > 0 else (px + _bx0 - G2)
                bus_y = ny + dy * 3 * G2
                cands = []
                for col in range(1, 19):
                    for row in range(0, 24):   # downward only: the pin ordering depends on it   # downward only: see the pin ordering above
                        if dy == 0:
                            cx_ = snap(nx + dx * COLW * col)
                            cy_c = snap(ny + need_h / 2 + G2 + row * G2)
                        else:
                            # A pin facing up or down cannot run sideways at its own node:
                            # that path goes straight across the IC body, which is what
                            # stranded every shunt on a vertical pin. Go OUT past the body
                            # first, then across, then hang the part down as usual - and
                            # put it beyond the body's edge so hanging down is clear too.
                            cx_ = snap(body_edge + vsgn * COLW * col)
                            cy_c = snap(bus_y + need_h / 2 + G2 + row * G2)
                        # Cap how far a part may sit from the pin it serves. A wire that
                        # runs 114 mm across the sheet, crossing six others on the way, is
                        # not traceable by eye - which is the whole point of drawing the
                        # part beside its pin. Past this distance the wire is worse than no
                        # wire: the part falls through to its block's labelled group, where
                        # a reader follows a net NAME instead of a line. Short wire, or a
                        # label. Never a long wire.
                        if abs(cx_ - nx) + abs(cy_c - ny) > MAXRUN:
                            continue
                        cands.append(((col * 2 + abs(row) * 5), cx_, cy_c, col))
                cands.sort(key=lambda c: c[0])
                found = None
                _rej = {'box': 0, 'run': 0, 'drop': 0}
                for _cost, cx_, cy_c, _col in cands:
                    # the part's own box, with room for its ground symbol
                    if not rect_free(cx_ - half_w_, cy_c - need_h / 2,
                                     cx_ + half_w_, cy_c + need_h / 2):
                        _rej['box'] += 1
                        if r == 'U1' and d not in _BSEEN and _col == 5:
                            _BSEEN.add(d)
                            for (a0,b0,a1,b1), tg in zip(occupied, _tags):
                                if not (cx_+half_w_ <= a0 or a1 <= cx_-half_w_
                                        or cy_c+need_h/2 <= b0 or b1 <= cy_c-need_h/2):
                                    _BOXBLK.append((d, num, tg)); break
                        continue
                    # the run out along the rail to that column, measured from just past
                    # whatever is already there rather than from the node itself
                    run_y = ny if dy == 0 else bus_y
                    run_from_x = nx
                    rdir = 1 if cx_ >= run_from_x else -1
                    if rail_lo is None:
                        # first part on this pin: run from just past the pin's own stub
                        lo, hi = sorted((run_from_x + rdir * 0.8, cx_))
                    elif rail_lo - 0.2 <= cx_ <= rail_hi + 0.2:
                        # already on the rail - just tap it, no new wire needed
                        lo = hi = cx_
                    else:
                        # extend the rail from whichever end is nearer
                        lo, hi = sorted((rail_hi if cx_ > rail_hi else rail_lo, cx_))
                    if hi - lo > 0.2 and not path_free_net(lo + 0.1, run_y - 0.5,
                                                           hi - 0.1, run_y + 0.5, net):
                        _rej['run'] += 1
                        continue
                    # and the drop from that run into the part's top pin
                    topy = cy_c - need_h / 2 + G2
                    tlo, thi = (min(run_y, topy), max(run_y, topy))
                    if thi - tlo > 0.2 and not path_free_net(cx_ - 0.5, tlo + 0.1,
                                                             cx_ + 0.5, thi - 0.1, net):
                        _rej['drop'] += 1
                        continue
                    # Every pin this placement creates must land on clear space. The part's
                    # own box was checked, but its GROUND symbol hangs below and was placed
                    # blind - a ground pin landing on another net's wire merges them, which
                    # is how n_TS_PANEL rejoined n_TS and VSYS_SW rejoined n_VB_SW.
                    _a1 = pin_xy(lp, '1', cx_, cy_c, 0)
                    _a2 = pin_xy(lp, '2', cx_, cy_c, 0)
                    _bot = _a1 if _a1[1] > _a2[1] else _a2
                    if (on_seg(_a1[0], _a1[1], net) or on_seg(_a2[0], _a2[1], net)
                            or on_seg(_bot[0], _bot[1], 'GND')):
                        _rej['tee'] = _rej.get('tee', 0) + 1
                        continue
                    # and the ground symbol's own body needs room
                    if not rect_free(_bot[0] - G2, _bot[1] - 0.4, _bot[0] + G2, _bot[1] + 5.0):
                        _rej['gnd'] = _rej.get('gnd', 0) + 1
                        continue
                    found = (cx_, cy_c)
                    break
                if not found:
                    _DBG.append((d, r, num, (nx, ny), (dx, dy), need_h, dict(_rej)))
                    continue
                sx, scy = snap(found[0]), snap(found[1])
                _DIST.append(abs(sx - nx))
                if r == 'U1':
                    _U1.append((d, num, round(ny,1), int(round(abs(sx-nx)/(3*G2))),
                                round(abs(sx-nx))))
                rail_lo = sx if rail_lo is None else min(rail_lo, sx)
                rail_hi = sx if rail_hi is None else max(rail_hi, sx)
                # Which end goes to the rail is a fact from the design table, not whichever
                # pin happens to sit lower. Deciding it by geometry reversed SW2; on a
                # polarised part it would be a dead circuit that every check passes.
                _pn = dict(pins_of[d])
                sig_num = '1' if _pn.get('1') == net else '2'
                rail_num = '2' if sig_num == '1' else '1'
                srot = 0
                if pin_xy(lp, sig_num, sx, scy, 0)[1] > pin_xy(lp, rail_num, sx, scy, 0)[1]:
                    srot = 180            # flip so the signal end faces the rail above it
                sym(dlib, d, parts[d][2], sx, scy, srot, fp=parts[d][3])
                drawn.add(d)
                top = pin_xy(lp, sig_num, sx, scy, srot)
                bot = pin_xy(lp, rail_num, sx, scy, srot)
                if dy == 0:
                    # orthogonal: out from the node, then down into the part
                    wire(nx, ny, sx, ny, net)
                    wire(sx, ny, top[0], top[1], net)
                else:
                    # out past the body, across, then down
                    wire(nx, ny, nx, bus_y, net)
                    wire(nx, bus_y, sx, bus_y, net)
                    wire(sx, bus_y, top[0], top[1], net)
                junction(nx, ny)
                # a pull-up reads better the other way up, but keeping one orientation
                # keeps the wiring unambiguous; the rail symbol says which rail it is.
                #
                # On a stub, not on the pin. Dropped straight onto the far pin, a rail's
                # pennant - which draws UPWARD - printed back over the part's own pin line,
                # which was every remaining overlap on these sheets.
                tgt = rail_of.get(d, 'GND')
                _rd = rail_depth(tgt, 1)
                _bx, _by = bot[0], snap(bot[1] + _rd * G2)
                wire(bot[0], bot[1], _bx, _by, tgt)
                power(tgt, _bx, _by)

            # what terminates the node itself
            # Every series part on this pin, not just the first. Two parts in parallel off
            # one node - a pull-up and a series resistor, say - are both real connections;
            # drawing only one and leaving the rest to the leftover row was ten of the
            # remaining strays. Each extra one is offset onto its own row and reached with
            # an L, so the drawing still says plainly that they share the node.
            for _si, d in enumerate(serieses):
                dlib = parts[d][1]
                if dlib not in blocks:
                    blocks[dlib] = resolve(dlib)
                    geo[dlib] = (pins(blocks[dlib]), extent(blocks[dlib]))
                lp = geo[dlib][0]
                if '1' in lp and '2' in lp:
                    span = abs(lp['1'][1]) + abs(lp['2'][1])
                    drot = 90 if dy == 0 else 0
                    # Step outward until the part has clear space. A series part used to be
                    # dropped at a fixed offset with NO check at all, so it could land on a
                    # rail a shunt had already drawn through that spot - which is exactly
                    # how R29 came to sit on top of the n_TS rail and short itself out
                    # again. Nothing may be placed without asking whether the space is free.
                    # extra parts step sideways off the node onto their own row
                    off = _si * 4 * G2
                    jx = nx if dy == 0 else nx + off
                    jy = ny + off if dy == 0 else ny
                    ex = ey = None
                    for _st in range(0, 26):
                        _cx = snap(jx + dx * (G2 + span / 2 + _st * G2))
                        _cy = snap(jy + dy * (G2 + span / 2 + _st * G2))
                        half_w, half_h = ((span / 2 + G2, 2.0) if dy == 0
                                          else (2.0, span / 2 + G2))
                        if not rect_free(_cx - half_w, _cy - half_h,
                                         _cx + half_w, _cy + half_h):
                            continue
                        if not path_free_net(min(jx, _cx) + 0.1, min(jy, _cy) - 0.4,
                                             max(jx, _cx) - 0.1, max(jy, _cy) + 0.4, net):
                            continue
                        if off and not path_free_net(min(nx, jx) - 0.4, min(ny, jy) - 0.4,
                                                     max(nx, jx) + 0.4, max(ny, jy) + 0.4,
                                                     net):
                            continue
                        ex, ey = _cx, _cy
                        break
                    # If it will not fit, leave the part for the leftover row - but do NOT
                    # skip the rest of this pin: the node still has to be terminated, or its
                    # net fragments. That is the same mistake that stranded IC4's VBUS pin.
                    if ex is not None:
                      drawn.add(d)
                      # Which pin faces the node is a fact from the design table, not a
                      # guess from geometry. Picking the nearer pin silently reversed parts
                      # whose table says otherwise; flip the symbol instead so the drawing
                      # matches the source. For a diode or a FET that is the difference
                      # between a working circuit and a dead one.
                      _pn = dict(pins_of[d])
                      near_num = '1' if _pn.get('1') == net else '2'
                      far_num = '2' if near_num == '1' else '1'
                      if (sq(pin_xy(lp, near_num, ex, ey, drot), (jx, jy))
                              > sq(pin_xy(lp, far_num, ex, ey, drot), (jx, jy))):
                          drot = (drot + 180) % 360
                      near = pin_xy(lp, near_num, ex, ey, drot)
                      far_p = pin_xy(lp, far_num, ex, ey, drot)
                      sym(dlib, d, parts[d][2], ex, ey, drot, fp=parts[d][3])
                      if off:
                          wire(nx, ny, jx, jy, net)      # step off the node onto its row
                          junction(nx, ny)
                      wire(jx, jy, near[0], near[1], net)
                      other = [n for pn, n in pins_of[d] if n != net]
                      onet = other[0] if other else None
                      # No search here: the shunt's slot was already sized with
                      # span + 4 * G2, which is the room for exactly this symbol, and
                      # searching past it walks the ground symbol into the next column.
                      # The depth is a fixed rule, not a search.
                      _rd = rail_depth(onet, dy) if (onet and is_rail(onet)) else 1
                      endx, endy = far_p[0] + dx * _rd * G2, far_p[1] + dy * _rd * G2
                      wire(far_p[0], far_p[1], endx, endy, onet)
                      if onet and is_rail(onet):
                          power(onet, endx, endy)
                      elif onet:
                          _la, _ll = LBLA[(dx, dy)], dx < 0
                          _lx, _ly = label_end(endx, endy, dx, dy, onet, _la, _ll)
                          wire(endx, endy, _lx, _ly, onet)
                          label(onet, _lx, _ly, _la, _ll)
                    # Do NOT stop here. The node's own net carries on to other parts, and
                    # skipping its termination fragmented VBUS and left IC4.5 stranded.

            if serieses or shunts:
                junction(nx, ny)
            if _stacked:
                continue              # the first pin at this point already terminated it
            if is_rail(net):
                if num in bus_group:
                    bxp, byp = nx + dx * 2 * G2, ny + dy * 2 * G2
                    wire(nx, ny, bxp, byp, net)
                    bus_pts.setdefault(bus_group[num], []).append((bxp, byp))
                else:
                    # The node's power symbol was dropped at a fixed one-grid offset with
                    # no free-space test at all, so it landed on whatever shunt had already
                    # been placed there - every remaining overlap on these sheets was a
                    # resistor with a ground symbol through it. Step out along the pin's
                    # own direction until the symbol has room.
                    _ex, _ey = rail_end(nx, ny, dx, dy, net,
                                        start=rail_depth(net, dy),
                                        group=(_blk_cur[0], net, dx, dy))
                    power(net, _ex, _ey)
                    wire(nx, ny, _ex, _ey, net)
            else:
                _la, _ll = LBLA[(dx, dy)], dx < 0
                _lx, _ly = label_end(nx, ny, dx, dy, net, _la, _ll)
                wire(nx, ny, _lx, _ly, net)
                label(net, _lx, _ly, _la, _ll)

        for (bnet, _ba), bpts in bus_pts.items():
            bpts = sorted(set(bpts))
            for _i in range(len(bpts) - 1):
                wire(bpts[_i][0], bpts[_i][1], bpts[_i + 1][0], bpts[_i + 1][1], bnet)
                junction(bpts[_i + 1][0], bpts[_i + 1][1])
            junction(bpts[0][0], bpts[0][1])
            _ex, _ey = bpts[-1][0] + 2 * G2, bpts[-1][1]
            wire(bpts[-1][0], bpts[-1][1], _ex, _ey, bnet)
            power(bnet, _ex, _ey)


    # ---- anything not drawn beside a resource: a tidy row at the bottom ---------
    leftover = [p for p in parts if p not in drawn]
    # The headline readability metric. A discrete in this row is one the generator failed
    # to place beside the resource it serves, which is the exact defect the style standard
    # exists to prevent: you cannot tell which capacitor belongs to which pin by looking.
    # Driving this to (near) zero is what "neaten the schematic" means in numbers.
    # A comb member is NOT a failure: it is drawn where the house style says it belongs.
    # Counting it as stranded is what drove the placer to crowd forty capacitors around U1
    # in the first place - the metric was measuring the wrong thing, and optimising it made
    # the drawing worse. What is left here is the genuine failures.
    _own = [r for r in leftover
            if re.match(r'^(R|C|L|D)\d', r) and kind.get(r) != 'comb']
    import collections as _c
    _why = _c.Counter()
    for r in _own:
        k = kind.get(r)
        if r not in owner:
            _why['no owner pin identified'] += 1
        elif k == 'shunt':
            _why['shunt: no free space beside its owner'] += 1
        elif k == 'series':
            _why['series: owner pin already taken'] += 1
        else:
            _why[f'other ({k})'] += 1
    # Second metric, for the other half of the complaint: things sitting on top of each
    # other. Only symbols placed WITHOUT a free-space test can overlap - the resources
    # themselves and the leftover groups - so this counts what those two paths produced.
    _ov = 0
    for _i in range(len(_boxes)):
        ax0, ay0, ax1, ay1, aref = _boxes[_i]
        for _j in range(_i + 1, len(_boxes)):
            bx0, by0, bx1, by1, bref = _boxes[_j]
            w = min(ax1, bx1) - max(ax0, bx0)
            h = min(ay1, by1) - max(ay0, by0)
            # real overlapping area only: a part and its ground symbol share an edge by
            # design, and counting that as a collision makes the number meaningless
            if w > 0.4 and h > 0.4 and w * h > 1.0:
                _ov += 1
                _OVPAIRS.append((aref, bref, round(w * h, 1)))
    LEFTOVER_REPORT.append((sh.__name__, len(leftover), len(_own), len(parts), _why, _ov))
    # Parts that would not fit beside their pin are grouped UNDER THE IC THEY SERVE, not
    # strung along one anonymous row across the bottom of the sheet. The row was the thing
    # Ty objected to: with forty parts in it, nothing tells you which capacitor belongs to
    # which device. Proximity to the owner answers that even when the exact pin could not
    # be reached, so a stray is a smaller failure rather than an unreadable one.
    def _place_leftover(ref, lx, ly, nudge=True):
        lib_id = parts[ref][1]
        if lib_id not in blocks:
            blocks[lib_id] = resolve(lib_id)
            geo[lib_id] = (pins(blocks[lib_id]), extent(blocks[lib_id]))
        # nudge down until the slot is clear, so a group never lands on a block above it
        # The box to test is the part's REAL extent plus where its pin terminators, power
        # symbols and labels will go - not a fixed 16 x 26 mm guess. A TL3342 switch is
        # 12 mm wide with horizontal pins, so at a fixed pitch its terminator landed on its
        # neighbour's: S1's ground symbol and S2's n_BOOT label ended up at the same point,
        # which shorted the BOOT line to ground. ERC called that a warning.
        def _fp(ax, ay):
            _, (ex0, ey0, ex1, ey1) = geo[lib_id]
            xs = [ax + ex0, ax + ex1]
            ys = [ay - ey1, ay - ey0]
            for _n in geo[lib_id][0]:
                _tx, _ty, _ta = abs_pin(lib_id, (ax, ay), _n)
                _dx, _dy = OUT[_ta]
                xs += [_tx, _tx + _dx * 3 * G2]
                ys += [_ty, _ty + _dy * 3 * G2]
            return min(xs) - 1.5, min(ys) - 1.5, max(xs) + 1.5, max(ys) + 1.5
        for _try in range(100 if nudge else 0):
            if rect_free(*_fp(lx, ly)):
                break
            ly += G2
        reserve(*_fp(snap(lx), snap(ly)))
        # A test point's Value IS the net it probes, and the label beside it says the same
        # thing at the same place - the two printed on top of each other, 35 times. The
        # label stays, because that is what attaches it to the net; the duplicate goes.
        # The reference (TP9) still names the part, and the Value still reaches the BOM
        # and the silkscreen, which is where it is wanted.
        _dupe = (lib_id == 'Connector:TestPoint'
                 and parts[ref][2] in {nets.get(f'{ref}.{n}') for n in geo[lib_id][0]})
        sym(lib_id, ref, parts[ref][2], snap(lx), snap(ly), 0, fp=parts[ref][3],
            hide_val=_dupe)
        for num in geo[lib_id][0]:
            net = nets.get(f'{ref}.{num}')
            tipx, tipy, ang = abs_pin(lib_id, (snap(lx), snap(ly)), num)
            dx, dy = OUT[ang]
            if net is None:
                nc(tipx, tipy)
                continue
            # No rail_end search here: _fp() has already RESERVED this part's terminator
            # area, so the search can never find it free and walks the symbol out to four
            # grid steps and onto something else. The reservation is the clearance.
            _rd = rail_depth(net, dy) if is_rail(net) else 1
            nx, ny = tipx + dx * _rd * G2, tipy + dy * _rd * G2
            wire(tipx, tipy, nx, ny, net)
            if is_rail(net):
                power(net, nx, ny)
            else:
                # Keep the label horizontal here. A test point's pin faces down, and a
                # label on a vertical pin is drawn rotated, so the net name ran straight
                # up through the symbol and the two were unreadable together.
                _la, _ll = (0 if dy else LBLA[(dx, dy)]), dx < 0
                _lx, _ly = label_end(nx, ny, dx, dy, net, _la, _ll)
                wire(nx, ny, _lx, _ly, net)
                label(net, _lx, _ly, _la, _ll)

    def _num(r):
        m = re.search(r'(\d+)$', r)
        return int(m.group(1)) if m else 0

    def _cpin(lib_id, num, sx, sy, rot):
        """Absolute pin position AND direction for a symbol placed rotated."""
        x, y = pin_xy(geo[lib_id][0], num, sx, sy, rot)
        return x, y, (geo[lib_id][0][num][2] + rot) % 360

    def _draw_comb(title, refs, gx, gy):
        """One row of capacitors: net labels up the stubs, a common ground wire below.

        The house idiom for bulk decoupling. Twenty capacitors drawn this way are read at a
        glance; the same twenty crowded around an IC's pins are not, and that crowding is
        the whole reason this block exists. Labels run UP the stub (ang 90) so that at a
        10 mm pitch adjacent net names cannot collide - horizontal text here overlaps its
        neighbour two caps away.
        """
        PITCH, STUB, DROP, PER = 4 * G2, 3 * G2, 4 * G2, 18
        refs = sorted(refs, key=lambda r: (rail_of.get(r, ''), _num(r)))
        if title:
            text(snap(gx), snap(gy - STUB - 12.0), title, 2.0)
        for row0 in range(0, len(refs), PER):
            chunk = refs[row0:row0 + PER]
            ry = snap(gy + (row0 // PER) * 42.0)
            bus = snap(ry + DROP)
            xs = []
            for i, ref in enumerate(chunk):
                lib_id = parts[ref][1]
                if lib_id not in blocks:
                    blocks[lib_id] = resolve(lib_id)
                    geo[lib_id] = (pins(blocks[lib_id]), extent(blocks[lib_id]))
                cxx = snap(gx + i * PITCH)
                # Ground has to leave the BOTTOM pin so one wire can serve the whole row.
                # Which pin that is depends on the symbol, so ask rather than assume.
                def ends(rot):
                    e = sorted((_cpin(lib_id, n, cxx, ry, rot) + (nets.get(f'{ref}.{n}'),))
                               for n in geo[lib_id][0])
                    return e[0], e[-1]          # smallest y first: the top pin
                rot = 0 if ends(0)[1][3] == 'GND' else 180
                sym(lib_id, ref, parts[ref][2], cxx, ry, rot, fp=parts[ref][3])
                (tx, ty, _a, tnet), (bx, by, _b, _bn) = ends(rot)
                wire(tx, ty, tx, snap(ty - STUB), tnet)
                label(tnet, tx, snap(ty - STUB), 90, False)
                wire(bx, by, bx, bus, 'GND')
                xs.append(bx)
            for i in range(len(xs) - 1):
                wire(xs[i], bus, xs[i + 1], bus, 'GND')
                junction(xs[i + 1], bus)
            junction(xs[0], bus) if len(xs) > 1 else None
            wire(xs[-1], bus, snap(xs[-1] + 2 * G2), bus, 'GND')
            power('GND', snap(xs[-1] + 2 * G2), bus)

    comb_bottom = {}
    strip = [30.48, None]   # bottom strip cursor: bulk decoupling, then PWR_FLAG
    drawn_or_comb = set(drawn) | {r for r in leftover if kind.get(r) == 'comb'}
    combs, misc, loose = {}, {}, []
    for ref in leftover:
        home = owner.get(ref, (None,))[0]
        if kind.get(ref) == 'comb':
            combs.setdefault(home if home in pos else '_sheet', []).append(ref)
        elif home in pos:
            misc.setdefault(home, []).append(ref)
        else:
            loose.append(ref)

    # Test points and jumpers belong to the board, not to one IC. Given a clear strip and a
    # strict grid they read as the table they are, which is how you find a probe point in a
    # hurry.
    ly_ = snap(block_bottom)
    _blk_cur[0] = '_tp'
    if loose:
        loose = sorted(loose, key=lambda r: (re.sub(r'\d+$', '', r), _num(r)))
        _lcx, _lsy, _lsh = last_shelf
        # Fit the table to the gap rather than to a fixed row length: beside the last block
        # there may be 134 mm going, which is seven columns, not twenty.
        _avail = SHEET_W - 25.0 - (_lcx + 16.0)
        _per = max(4, int(_avail // 17.78))
        _rows = (len(loose) - 1) // _per + 1
        _tpw = min(len(loose), _per) * 17.78
        # The table is laid on a strict grid with NO free-space test per part, so the whole
        # rectangle has to be clear before it goes anywhere. Dropping it beside the last
        # shelf without this check landed a test point on S2's node and shorted n_BOOT to
        # GND - a short that ERC reported only as a warning.
        _tpx = snap(_lcx + 16.0)
        _tpy = snap(min(_lsy + 30.0, SHEET_H - 26.0 - _rows * 25.4))
        if (_tpw <= _avail and _rows * 25.4 <= _lsh + 60.0
                and rect_free(_tpx - 10.0, _tpy - 16.0,
                              _tpx + _tpw + 6.0, _tpy + _rows * 25.4 + 12.0)):
            # Beside the last block. Even when the table is taller than that shelf this
            # still costs less height than starting it below everything.
            tx, ty = _tpx, _tpy
            ly_ = snap(max(ly_, ty + _rows * 25.4 + 18.0))
        else:
            _per = 20
            _rows = (len(loose) - 1) // _per + 1
            tx, ty = 30.0, ly_
            ly_ = snap(ly_ + _rows * 25.4 + 18.0)
        for i, ref in enumerate(loose):
            # The strict grid is right for test points and jumpers - that is what makes
            # them read as a table - but a part with no owner lands here too, and placing
            # one without a free-space test drops it on whatever is already at that
            # coordinate. R8 and R9 came to rest under a ground symbol that way.
            _is_tp = re.match(r'^(TP|JR)\d+$', ref) is not None
            _place_leftover(ref, snap(tx + (i % _per) * 17.78),
                            snap(ty + (i // _per) * 25.4), nudge=not _is_tp)

    # Each device's decoupling comb, under the device it serves.
    for home in sorted(combs, key=lambda h: (h == '_sheet', pos.get(h, (0,))[0], h)):
        refs = combs[home]
        if home == '_sheet':
            # Below the blocks, but NOT below the test-point table: that sits off to the
            # right, so stacking under it dropped two capacitors 60 mm down the page and
            # took the PWR_FLAG strip with them.
            gx, gy = 30.0, snap(block_bottom + 16.0)
            # It is placed before the test-point table's own box exists, so check the
            # space: with no owner to sit under, it was landing on that table.
            _w = min(len(refs), CPER) * CPITCH + 12.0
            _h = ((len(refs) - 1) // CPER + 1) * CROW + 10.0
            for _t in range(40):
                # Clear of the TABLE's border, not just its symbols: the box adds its
                # title bar and padding above whatever is drawn in it.
                if rect_free(gx - 12.0, gy - 36.0, gx + _w + 6.0, gy + _h + 6.0):
                    break
                gy = snap(gy + 2 * G2)
            title = None
        else:
            hx, hy = pos[home]
            _, (bx0, by0, bx1, by1) = geo[parts[home][1]]
            gx = snap(min(max(30.0, hx - min(len(refs), CPER) * CPITCH / 2),
                          SHEET_W - 30.0 - min(len(refs), CPER) * CPITCH))
            gy = snap(hy - by0 + 34.0)
            title = None
        _blk_cur[0] = '_bulk' if home == '_sheet' else home
        _draw_comb(title, refs, gx, gy)
        # Where the comb REALLY ends: the last row's ground bus plus its symbol. CROW is
        # the row PITCH, which includes the next row's label stubs, so measuring the bottom
        # with it left a 40 mm hole between the comb and the group under it.
        comb_bottom[home] = gy + ((len(refs) - 1) // CPER) * CROW + 20.0
        if home == '_sheet':
            ly_ = snap(max(ly_, gy + ((len(refs) - 1) // CPER + 1) * CROW + 18.0))
            # The PWR_FLAG strip shares this row: both are sheet-level formalities with no
            # circuit between them, and giving each its own row cost 40 mm of page.
            strip[0] = snap(gx + min(len(refs), CPER) * CPITCH + 24.0)
            strip[1] = snap(gy + 12.0)

    # Anything else that could not be drawn at its pin. This should be empty; when it is
    # not, the heading says whose it is so a reader is never left guessing.
    MISC_HINT[sh.__name__] = {h: len(v) for h, v in misc.items()}
    for home, refs in sorted(misc.items()):
        _blk_cur[0] = home
        hx, hy = pos[home]
        _, (bx0, by0, bx1, by1) = geo[parts[home][1]]
        gx = snap(hx + bx0)
        # Start just under where the comb really ended, not under the space reserved for
        # it. The reserved figure is an upper bound, and starting there left a 100 mm hole
        # inside the block - then the free-space nudge walked the group further down still.
        gy = snap(max(hy - by0 + 34.0, comb_bottom.get(home, 0.0) + 12.0))
        # A compact grid, not a row as wide as the block. Spread across U1's full width the
        # nine leftover parts read as scattered debris rather than one group.
        per_row = 6
        refs = sorted(refs, key=lambda r: (re.sub(r'\d+$', '', r), _num(r)))
        for _t in range(16):
            if rect_free(gx - 8.0, gy - 20.0, gx + per_row * 22.86, gy + 26.0):
                break
            gy = snap(gy + G2)
        for i, ref in enumerate(refs):
            _place_leftover(ref, gx + (i % per_row) * 22.86, gy + (i // per_row) * 26.0)



    # ---- a titled box around every block ----------------------------------------
    # The single most useful thing a reader gets from a sheet: blocks they can point at and
    # name. Without them a correct schematic is still just a field of parts. Titles come
    # from the design table (BLOCK_TITLES) so they say what the block DOES - "EPD PMIC",
    # not "U1" - and fall back to the reference and value when a table has not named one.
    titles = getattr(sh, 'BLOCK_TITLES', {})

    bounds = {}
    NOTE_TITLES = {}
    def _grow(h, x0, y0, x1, y1):
        if h is None:
            return
        b = bounds.get(h)
        bounds[h] = ((min(b[0], x0), min(b[1], y0), max(b[2], x1), max(b[3], y1))
                     if b else (x0, y0, x1, y1))

    for x0, y0, x1, y1, ref in _boxes:
        _grow(_blk_owner.get(ref), x0, y0, x1, y1)
    for x0, y0, x1, y1, h in _lbl_boxes:
        _grow(h, x0, y0, x1, y1)
    # Wires too: a ground drop crossing the border makes the box look as though the circuit
    # continues somewhere off the page.
    for x0, y0, x1, y1, h in _wire_blk:
        _grow(h, x0, y0, x1, y1)

    PAD, BAR_H = 5.0, 6.0

    def _title_of(h):
        if h == '_tp':
            return 'TEST POINTS AND JUMPERS'
        if h == '_bulk':
            return 'BULK DECOUPLING'
        if h == '_flags':
            return 'PWR_FLAG  (asserts these rails are driven)'
        if h == '_xref':
            return 'SHEET CONNECTIONS'
        if h == '_notes':
            return 'DESIGN NOTES'
        if h in NOTE_TITLES:
            return f'{NOTE_TITLES[h]}  NOTE'
        name = titles.get(h) or f'{h}  {parts[h][2]}'
        # Two load switches both titled LOAD SWITCH tell a reader nothing about which is
        # which, so a repeated title carries its designator.
        if sum(1 for o in bounds if titles.get(o) == titles.get(h)) > 1:
            name = f'{name}  ({h})'
        return name

    TITLE_SZ, TITLE_X = 2.5, 2.0

    def _bar_w(name):
        """How wide the title bar must be to hold its title.

        2.15 mm per character was a guess, and a 2.5 mm glyph is CHAR_W * 2.5 = 2.35 mm
        wide. 'PWR_FLAG  (asserts these rails are driven)' needed 100.7 mm and was given
        98.3, so the bar was clamped to the box and the TEXT was not - the title ran out
        through its own border on three sheets. Measured from the same numbers the text
        is drawn with, so the two cannot disagree again.
        """
        return max(30.0, TITLE_X + len(name) * CHAR_W * TITLE_SZ + TITLE_X)

    # Two block borders crossing each other say the circuits are intermingled when they are
    # not. This has to be zero: it is the direct measure of "each box encapsulates its own
    # circuit", which no other number here reports.
    def block_rect(x0, y0, x1, y1, h):
        """The rectangle a block's border will occupy. ONE definition.

        It is wider than the content whenever the TITLE is longer - that is the rule - and
        every validator that re-derived this geometry forgot the title and placed its
        panel through a neighbour's border. Deriving it twice is how that keeps happening.
        """
        rx0 = x0 - PAD
        return (rx0, y0 - PAD - BAR_H,
                max(x1 + PAD, rx0 + _bar_w(_title_of(h))), y1 + PAD)

    # ---- design notes on the drawing ---------------------------------------------
    # Why a value is what it is, next to the value. The design tables already carry the
    # reasoning - the TI equation behind a charge-current resistor, the fact that a thermal
    # pad is NOT ground - and it is worth nothing to someone reading the PDF at the bench.
    # NOTES in each table says which of it belongs on the sheet.
    CHW = 1.5

    def _clear_of_blocks(x0, y0, x1, y1, ignore=None):
        """Outside every block's border, not merely clear of its symbols.

        rect_free only knows about symbols and wires. The borders are drawn from `bounds`,
        so a gap inside a block looks free to it - which is how the cross-reference table
        first landed inside three of them.
        """
        for h, (bx0, by0, bx1, by1) in bounds.items():
            if h == ignore:
                continue
            if not (x1 <= bx0 - 6.0 or bx1 + 6.0 <= x0
                    or y1 <= by0 - 12.0 or by1 + 6.0 <= y0):
                return False
        return True

    def find_slot(w, h, near=None, ignore=None, extra=None):
        """A clear w x h patch. With `near`, the closest one to that point within 90 mm.

        Without it, scanning top to bottom and right to left - the dead paper on these
        sheets is the right-hand column under the last block, and a reference table belongs
        in the gap rather than pushing the circuits around.
        """
        cands = []
        y = snap(40.0)
        while y + h < SHEET_H - 26.0:
            x = snap(SHEET_W - 26.0 - w)
            while x > 26.0:
                # Test the SNAPPED position. Testing one point and returning another lets
                # a marginal candidate move up to a grid step into whatever it was just
                # checked against.
                x, y = snap(x), snap(y)
                if (rect_free(x - 5.0, y - 13.0, x + w + 5.0, y + h + 5.0)
                        and _clear_of_blocks(x - 5.0, y - 13.0,
                                             x + w + 5.0, y + h + 5.0, ignore)
                        and (extra is None or extra(x, y))):
                    if near is None:
                        return x, y
                    d = abs(x - near[0]) + abs(y - near[1])
                    if d < 90.0:
                        cands.append((d, x, y))
                x -= 4 * G2
            y += 4 * G2
        if cands:
            _d, x, y = min(cands)
            return x, y
        return None

    def wrap(txt, n=44):
        out, line = [], ''
        for word in txt.split():
            if line and len(line) + 1 + len(word) > n:
                out.append(line)
                line = word
            else:
                line = f'{line} {word}'.strip()
        if line:
            out.append(line)
        return out

    _notes_left = []
    # R5: two notes about the same part used to become two boxes with the SAME title -
    # 'IC2  NOTE' twice on 01-power. A title that does not identify is not a title, and the
    # reader has no way to tell which box is which. One part, one note box, both
    # paragraphs inside it, in the order the table lists them.
    # Each entry carries BOTH the wrapped lines (for its own box) and the raw text (for
    # the overflow panel, which re-wraps at a different width). Carrying only the lines is
    # how the overflow panel came to print the last note's words under every other note's
    # name: the panel still read a loop variable that no longer existed.
    _merged = []
    for _ref, _msg in getattr(sh, 'NOTES', []):
        for _i, (_r, _m, _raw) in enumerate(_merged):
            if _r == _ref:
                _merged[_i] = (_r, _m + [''] + wrap(_msg), _raw + '  ' + _msg)
                break
        else:
            _merged.append((_ref, wrap(_msg), _msg))

    for _ni, (_ref, _ls, _raw) in enumerate(_merged):
        _nw, _nh = max(len(t) for t in _ls) * CHW + 8.0, len(_ls) * 2 * G2 + 6.0
        # A note gets its OWN box, titled with the block it explains, and is placed as
        # close to that block as there is room for. Folding it into the owner's box
        # instead made that box the union of the two: U1's border grew until it had J1
        # and U2 inside it, which says those circuits are part of the PMIC when they are
        # not. A small box beside the circuit is also what the reference does.
        _key = f'_note{_ni}'
        NOTE_TITLES[_key] = _ref
        _b = bounds.get(_ref)

        def _note_clear(x, y, _key=_key):
            return _clear_of_blocks(*block_rect(x - 3.0, y - 3.0,
                                                x + _nw, y + _nh - 3.0, _key))

        _slot = find_slot(_nw, _nh, near=(_b[2], _b[1]) if _b else None,
                          extra=_note_clear)
        if _slot is None:
            _notes_left.append((_ref, _raw))
            continue
        _nx, _ny = _slot
        _blk_cur[0] = _key
        # RESERVE it. Two notes on the same block were drawn on top of each other: the
        # slot search skips its own block's bounds by design, so growing those bounds was
        # no protection at all, and text and rectangles reserve nothing by themselves.
        reserve(snap(_nx - 4.0), snap(_ny - 4.0), snap(_nx + _nw + 1.0), snap(_ny + _nh))
        rect(snap(_nx - 3.0), snap(_ny - 3.0), snap(_nx + _nw), snap(_ny + _nh - 3.0))
        for _i, _t in enumerate(_ls):
            _ty = snap(_ny + _i * 2 * G2 + 2.6)
            text(snap(_nx), _ty, _t, 1.6)
        _grow(_key, _nx - 3.0, _ny - 3.0, _nx + _nw, _ny + _nh - 3.0)

    # Anything with no room beside its own block goes into one DESIGN NOTES panel rather
    # than off the drawing. A note a reader has to cross-reference still beats a note that
    # is only in the source file.
    if _notes_left:
        _nl = []
        for _r, _m in _notes_left:
            _w = wrap(f'{_r}: {_m}', 52)
            _nl += _w + ['']
        _nl = _nl[:-1]
        _pw2 = max(len(t) for t in _nl) * CHW + 10.0
        _ph2 = len(_nl) * 2 * G2 + 6.0
        _slot2 = find_slot(_pw2, _ph2, extra=lambda x, y: _clear_of_blocks(
            *block_rect(x, y - 3.2, x + _pw2 - 10.0, y + _ph2, '_notes')))
        if _slot2:
            _blk_cur[0] = '_notes'
            _nx2, _ny2 = _slot2
            reserve(snap(_nx2 - 4.0), snap(_ny2 - 4.0),
                    snap(_nx2 + _pw2), snap(_ny2 + _ph2))
            for _i, _t in enumerate(_nl):
                _ty = snap(_ny2 + _i * 2 * G2 + 3.0)
                if _t:
                    text(snap(_nx2), _ty, _t, 1.6)
                _grow('_notes', _nx2, _ty - 3.2, _nx2 + _pw2 - 10.0, _ty + 0.8)
        else:
            for _r, _m in _notes_left:
                NOTES_DROPPED.append((sh.__name__, _r, _m[:60]))

    # ---- SHEET CONNECTIONS -------------------------------------------------------
    # Every net that leaves this sheet, and where it goes. Without it a reader following
    # a signal off the page has to open the other sheets and search. It is also the most
    # useful thing to put in the paper a sheet is not using.
    _xref = sorted((n, [t for t in NET_SHEETS[n] if t != sh.SHEET])
                   for n in {v for v in nets.values() if v} | set(tp_net.values())
                   if n in NET_SHEETS)
    if _xref:
        # Row pitch must be a GRID multiple: 4.4 snapped to alternating 2.54 and 5.08
        # steps, so the rows came out in uneven pairs.
        ROWS, RP, FS = 18, 2 * G2, 1.6
        _lines = [f'{n}   {chr(0x2192)} {", ".join(o)}' for n, o in _xref]
        _cols = (len(_lines) - 1) // ROWS + 1
        # KiCad renders this font at roughly 1.5 mm per character at size 1.6, not the
        # 1.15 a first guess used - which put the second column on top of the first.
        _cw = max(20.0, max(len(t) for t in _lines) * CHW + 10.0)
        _pw, _ph = _cols * _cw, min(len(_lines), ROWS) * RP + 4.0

        _slot = find_slot(_pw, _ph, extra=lambda x, y: _clear_of_blocks(
            *block_rect(x, y - 3.2, x + _pw - 10.0, y + _ph, '_xref')))
        if _slot:
            _px, _py = _slot
            reserve(snap(_px - 4.0), snap(_py - 4.0), snap(_px + _pw), snap(_py + _ph))
            _blk_cur[0] = '_xref'
            for _i, _t in enumerate(_lines):
                _tx = snap(_px + (_i // ROWS) * _cw)
                _ty = snap(_py + (_i % ROWS) * RP + 3.0)
                text(_tx, _ty, _t, FS)
                _grow('_xref', _tx, _ty - 3.2, _tx + len(_t) * CHW, _ty + 0.8)


    # ---- PWR_FLAG on rails nothing drives ---------------------------------------
    # A power symbol marks a net as a supply; it does not assert that something drives it.
    # Rails fed from a connector, a passive or a series jumper still need the flag.
    #
    # Placed LAST, in whatever space is left, like the other reference panels. Hanging it
    # below everything drawn pushed it off the bottom of sheet 03 the moment the blocks
    # above it grew - and it is one row of symbols with nothing to say about the circuit,
    # so it is the last thing that should be deciding the sheet's height.
    global PWR_N
    _flags_nets = list(getattr(sh, 'NEEDS_PWR_FLAG', []))
    if _flags_nets:
        FPITCH, FROW = 8 * G2, 15.24

        # ONE source of truth for where each flag goes and how much room it takes. The
        # validator used to re-derive this and the two drifted, so the strip kept being
        # placed through U4's border however the margins were tuned.
        def _flag_xy(i, x0, y0, per):
            return snap(x0 + (i % per) * FPITCH), snap(y0 + (i // per) * FROW + 8.0)

        def _flag_cell(fx, fy):
            return fx - 3.0, fy - 3 * G2, fx + 14.0, fy + 2.0

        def _flag_box(x0, y0, per):
            cells = [_flag_cell(*_flag_xy(i, x0, y0, per))
                     for i in range(len(_flags_nets))]
            return (min(c[0] for c in cells), min(c[1] for c in cells),
                    max(c[2] for c in cells), max(c[3] for c in cells))

        _slot = None
        for _per in (26, 18, 13, 9, 6, 4):
            _rows = (len(_flags_nets) - 1) // _per + 1
            _fw = min(len(_flags_nets), _per) * FPITCH
            _fh = _rows * FROW + 4.0

            def _flagbox_clear(x, y, _per=_per):
                return _clear_of_blocks(*block_rect(*_flag_box(x, y, _per), '_flags'))

            _slot = find_slot(_fw, _fh, extra=_flagbox_clear)
            if _slot:
                break
        if _slot:
            fx0, fy0 = _slot
            _blk_cur[0] = '_flags'
            for _i, net in enumerate(_flags_nets):
                fx, fy = _flag_xy(_i, fx0, fy0, _per)
                wire(fx, fy, fx, fy - G2)
                if is_rail(net):
                    power(net, fx, fy)
                else:
                    label(net, fx, fy, 0, False)
                PWR_N += 1
                sym('power:PWR_FLAG', f'#FLG{PWR_N:02d}', 'PWR_FLAG', fx, fy - G2, 0,
                    hide_val=True)
                # Drawn AFTER the bounds were built, so without this the strip came out as
                # a row of loose symbols along the bottom edge with no border and no title.
                _grow('_flags', *_flag_cell(fx, fy))
        else:
            FLAGS_DROPPED.append(sh.__name__)

    _rects = {h: block_rect(*b, h) for h, b in sorted(bounds.items())}

    # ---- a block's border encloses its contents, or it is not a border -----------
    # R2 in docs/architecture/schematic-readability.md, and the single largest overlap
    # class on these sheets: 21 items drawn ACROSS a block border. The border is a line,
    # not an area - content may sit inside it, never through it - and a box cutting its
    # own contents in half is the thing Ty widened six of by hand on 2026-12-01.
    #
    # Only items whose CENTRE is already inside the block count. Without that test a label
    # belonging to the block next door drags the border across the gap between them.
    for _h, (_x0, _y0, _x1, _y1) in list(_rects.items()):
        gx0, gy0, gx1, gy1 = _x0, _y0, _x1, _y1
        for ix0, iy0, ix1, iy1, _what in (
                list(_boxes) + list(TEXT_BOXES[_tmark[0]:]) + list(_wire_blk)):
            cx, cy = (ix0 + ix1) / 2, (iy0 + iy1) / 2
            if not (_x0 <= cx <= _x1 and _y0 <= cy <= _y1):
                continue
            gx0, gy0 = min(gx0, ix0 - 1.0), min(gy0, iy0 - 1.0)
            gx1, gy1 = max(gx1, ix1 + 1.0), max(gy1, iy1 + 1.0)
        _rects[_h] = (snap(gx0), snap(gy0), snap(gx1), snap(gy1))

    _ks = sorted(_rects)
    for _i, _a in enumerate(_ks):
        for _b in _ks[_i + 1:]:
            ax0, ay0, ax1, ay1 = _rects[_a]
            bx0, by0, bx1, by1 = _rects[_b]
            if min(ax1, bx1) - max(ax0, bx0) > 0.5 and min(ay1, by1) - max(ay0, by0) > 0.5:
                BOXOVL.append((sh.__name__, _a, _b,
                               tuple(round(v, 1) for v in _rects[_a]),
                               tuple(round(v, 1) for v in _rects[_b])))

    for h in sorted(bounds):
        name = _title_of(h)
        bx0, by0, bx1, by1 = _rects[h]
        rx0, ry0 = snap(bx0), snap(by0)
        rx1, ry1 = snap(bx1), snap(by1)
        rect(rx0, ry0, rx1, ry1)
        # the bar can never be wider than the box: rx1 already accounts for it
        rect(rx0, ry0, min(snap(rx0 + _bar_w(name)), rx1), snap(ry0 + BAR_H))
        text(snap(rx0 + TITLE_X), snap(ry0 + 4.6), name, TITLE_SZ)

    # Does it fit on the paper? Content that runs off the bottom edge is invisible in the
    # PDF and in print - the worst kind of defect, because nothing in ERC or the netlist
    # sees it and the sheet still looks finished.
    _ymax = max([ry1 for _a, _b, _c, ry1 in _rects.values()] or [0.0])
    _xmax = max([rx1 for _a, _b, rx1, _d in _rects.values()] or [0.0])
    # ---- readability: text against text, and wires through text -------------------
    _tb = TEXT_BOXES[_tmark[0]:]
    _tt = 0
    for _i in range(len(_tb)):
        ax0, ay0, ax1, ay1, aw = _tb[_i]
        for _j in range(_i + 1, len(_tb)):
            bx0, by0, bx1, by1, bw = _tb[_j]
            w = min(ax1, bx1) - max(ax0, bx0)
            h = min(ay1, by1) - max(ay0, by0)
            if w > 0.3 and h > 0.3:
                _tt += 1
                if len(TEXTOVL) < 400:
                    TEXTOVL.append((sh.__name__, 'text/text', aw, bw))
    _tw = 0
    for tx0, ty0, tx1, ty1, tw_ in _tb:
        for a, b, c, d, _n in wire_segs:
            if abs(b - d) < 0.01:                       # horizontal segment
                if ty0 + 0.3 < b < ty1 - 0.3 and min(a, c) < tx1 - 0.3 and tx0 + 0.3 < max(a, c):
                    _tw += 1
                    if len(TEXTOVL) < 400:
                        TEXTOVL.append((sh.__name__, 'wire/text', tw_, f'h@{b:g}'))
                    break
            elif abs(a - c) < 0.01:                     # vertical segment
                if tx0 + 0.3 < a < tx1 - 0.3 and min(b, d) < ty1 - 0.3 and ty0 + 0.3 < max(b, d):
                    _tw += 1
                    if len(TEXTOVL) < 400:
                        TEXTOVL.append((sh.__name__, 'wire/text', tw_, f'v@{a:g}'))
                    break
    READ_REPORT.append((sh.__name__, _tt, _tw))

    _diag = sum(1 for a, b, c, d, _n in wire_segs
                if abs(a - c) > 0.01 and abs(b - d) > 0.01)
    if _diag:
        DIAGONALS.append((sh.__name__, _diag))
    EXTENT.append((sh.__name__, round(_xmax, 1), round(_ymax, 1)))
    if _ymax > SHEET_H - 12 or _xmax > SHEET_W - 12:
        OVERFLOW.append((sh.__name__, round(_xmax, 1), round(_ymax, 1)))

    measure_overlaps(sh.__name__, _boxes, _tb, wire_segs, _rects, all_rects)

    libs = ''
    for lib_id, blk in sorted(blocks.items()):
        name = lib_id.split(':', 1)[1]
        libs += re.sub(r'^\t\(symbol "' + re.escape(name) + r'"',
                       f'\t\t(symbol "{lib_id}"', blk, count=1).replace('\n\t', '\n\t\t') + '\n'

    out = (f'(kicad_sch\n\t(version 20260306)\n\t(generator "karti_gen_schematic")\n'
           f'\t(generator_version "10.0")\n\t(uuid "{sheet_uuid}")\n'
           f'\t(paper "A2")\n'
           + branding.title_block(getattr(sh, 'SHEET_TITLE', sh.SHEET), SHEET_N[0],
                                SHEET_N[1], 'hardware/design/*.py')
           + f'\t(lib_symbols\n{libs}\t)\n{"".join(body)})\n')
    open(path, 'w').write(out)

    # Does the registry the overlap pass just measured actually hold everything that got
    # written? Every count above is a FLOOR if it does not, and a floor that looks like a
    # measurement is how "0 duplicate titles" got reported on a sheet with two. Compare
    # against a naive count of each token in the file we just wrote.
    for token, pat, n_have, what in (
            ('symbol instances', r'\n\t\(symbol\n\t\t\(lib_id ', len(_boxes), 'symbol/*'),
            ('wires', r'\n\t\(wire\n', len(wire_segs), 'wire/*'),
            ('rectangles', r'\n\t\(rectangle\n', len(all_rects), 'border/content')):
        n_file = len(re.findall(pat, out))
        if n_have < n_file:
            REGISTRY_SHORT.append((sh.__name__, token, n_have, n_file, what))
    n_text = len(re.findall(r'\n\t\(text "', out)) + len(re.findall(r'\n\t\((?:global_)?label "', out))
    n_prop = len(re.findall(r'\n\t\t\t\(property "(?:Reference|Value)" ', out))
    if len(_tb) < n_text:
        REGISTRY_SHORT.append((sh.__name__, 'text and labels', len(_tb), n_text, '*/text'))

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


def load_layout():
    """Read hardware/design/layout.py, if it is there.

    Compiled from the source text by _load_source, not imported - Python reuses a .pyc
    when mtime and size match, and this file is edited by hand between runs.
    """
    path = os.path.join(ROOT, 'hardware/design/layout.py')
    if not os.path.exists(path):
        return {}
    m = _load_source('karti_layout', path)
    return {'ORDER': getattr(m, 'ORDER', {}) or {},
            'ANCHOR': getattr(m, 'ANCHOR', {}) or {},
            'KEPT': getattr(m, 'KEPT', {}) or {}}


def schematic_is_hand_owned():
    """Has a person taken over the .kicad_sch? karti.yml says."""
    try:
        for line in open(os.path.join(ROOT, 'karti.yml')):
            m = re.match(r'\s+schematic_source:\s*(\w+)', line)
            if m:
                return m.group(1) == 'hand'
    except OSError:
        pass
    return False


def main():
    # REFUSE to run once the sheets are a person's work. This generator overwrites all of
    # them, and a stray invocation silently undid 46 hand edits - the drawing survived only
    # because it was committed. A guard in the gate is not enough: the destructive thing is
    # the generator, so the guard belongs here.
    if schematic_is_hand_owned() and '--force' not in sys.argv:
        sys.exit(
            "karti.yml says schematic_source: hand - the .kicad_sch files are a person's\n"
            "work and this would overwrite every one of them.\n"
            "  To regenerate anyway and LOSE that work, pass --force.\n"
            "  To go back to generated sheets, set schematic_source: generated first.")
    design = os.path.join(ROOT, 'hardware/design')
    hw = os.path.join(ROOT, 'hardware')
    files = [f for f in sorted(os.listdir(design)) if re.match(r'sheet0\d_.*\.py$', f)]
    mods = [load(os.path.join(design, f)) for f in files]
    BRAND.update(branding.brand())
    LAYOUT.update(load_layout())
    if LAYOUT:
        print(f"layout.py: ORDER for {sorted(LAYOUT.get('ORDER') or {})}, "
              f"{sum(len(v) for v in (LAYOUT.get('ANCHOR') or {}).values())} anchors")
    else:
        print("layout.py: ABSENT - block order and positions come from the packer alone, "
              "and nothing records them. Run with --emit-layout to write the table.")
    _m = _load_source('ksym', os.path.join(ROOT, 'hardware/lib/symbols.py'))
    POWER_SET.update(getattr(_m, 'POWER_RAILS', []))
    # which nets are used by more than one sheet
    seen, where = {}, {}
    for sh in mods:
        nets_here = {v for v in sh.NETS.values() if v}
        nets_here |= {n for _r, n in getattr(sh, 'TEST_POINTS', [])}
        for _r, up, dn in getattr(sh, 'RAIL_JUMPERS', []):
            nets_here |= {up, dn}
        for n in nets_here:
            seen[n] = seen.get(n, 0) + 1
            where.setdefault(n, set()).add(sh.SHEET)
    CROSS_SHEET.update(n for n, c in seen.items() if c > 1)

    # R6 guard. disp() strips the n_ prefix for the drawing, and the drawn name IS the net
    # name in KiCad - so two nets whose names differ ONLY by that prefix become one net the
    # moment it is stripped. That is a short, invented by a readability rule, and it is not
    # hypothetical: n_EPDF_CS and EPDF_CS were the MCU and panel sides of U4's level
    # shifter. Refuse the run rather than draw it.
    _by_disp = {}
    for _n in seen:
        _by_disp.setdefault(disp(_n), []).append(_n)
    _clash = {d: sorted(v) for d, v in _by_disp.items() if len(v) > 1}
    if _clash:
        for _d, _v in sorted(_clash.items()):
            print(f"  COLLISION: {' and '.join(_v)} both print as {_d!r}", file=sys.stderr)
        sys.exit("stripping the n_ prefix would merge the nets above into one. "
                 "Rename one of each pair in the design tables.")
    NET_SHEETS.update({n: sorted(v) for n, v in where.items() if len(v) > 1})
    print(f"nets spanning sheets (forced global): "
          f"{sorted(n for n in CROSS_SHEET if n.startswith('n_')) or 'none local'}")

    uuid_scope('project')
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
        SHEET_N[0], SHEET_N[1] = mods.index(sh) + 2, len(mods) + 1
        _mk = _mark()
        gen_sheet(sh, os.path.join(hw, f'{name}.kicad_sch'), su, root)
        _rewind(_mk)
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
               + branding.title_block(BRAND.get('product', 'Schematic'), 1,
                                      len(sheets) + 1, 'hardware/design/*.py')
               + f'\t(lib_symbols\n\t)\n{body}'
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
    # "Stranded" used to mean "not adjacent to its pin", and driving THAT down is what
    # crowded the sheets. A part drawn in its block's labelled group is placed correctly:
    # the reader follows a net name instead of a 100 mm wire. What matters now is that
    # nothing overlaps and every part is inside the box of the device it belongs to.
    print("\n  readability: parts wired to their pin vs. joined by a net label")
    _agg = {}
    for name, lo, own, allp, why, ov in LEFTOVER_REPORT:
        print(f"    {name:<16} {own:>3} by label of {allp:>3} parts,"
              f" {ov:>3} overlapping symbol pairs")
        for k, v in why.items():
            _agg[k] = _agg.get(k, 0) + v
    tot_ov = sum(r[5] for r in LEFTOVER_REPORT)
    print(f"    {'TOTAL':<16} {tot_l:>3} by label of {tot_p:>3} parts,"
          f" {tot_ov:>3} overlaps   <- overlaps to zero; labels are fine")
    for k, v in sorted(_agg.items(), key=lambda x: -x[1]):
        print(f"      {v:>3}  {k}")
    import collections as _c2
    _per = _c2.Counter()
    for d, r, num, node, out, nh, rej in _DBG:
        _per[r] += 1
    if _per:
        print("  densest blocks:", dict(_per.most_common(5)))
    import collections as _c4
    _k = _c4.Counter()
    for a, b, _ar in _OVPAIRS:
        def cls(x):
            return ('PWR_FLAG' if x.startswith('#FLG') else
                    'power symbol' if x.startswith('#PWR') else 'part')
        _k[tuple(sorted((cls(a), cls(b))))] += 1
    print("  overlaps by kind:", dict(_k.most_common()))

    # ---- overlap, every class, one table ----------------------------------------
    import collections as _c
    _by = _c.Counter((s, c) for s, c, _a, _b, _ar in OVL)
    _sheets = sorted({s for s, _c_, _a, _b, _ar in OVL} | {n for n, _x, _y in EXTENT})
    print("\n  OVERLAP (every drawn pair, by class)")
    print(f"    {'':<16} " + ' '.join(f'{c.split("/")[0][:4]}/{c.split("/")[1][:4]:<5}'
                                      for c in OVL_CLASSES))
    for s in _sheets:
        print(f"    {s:<16} " + ' '.join(f'{_by.get((s, c), 0):>10}' for c in OVL_CLASSES))
    print(f"    {'TOTAL':<16} " + ' '.join(
        f'{sum(v for (s_, c_), v in _by.items() if c_ == c):>10}' for c in OVL_CLASSES))
    print(f"    grand total {len(OVL)}   <- every class to zero except wire/wire crossings,"
          f" which are not counted here")
    # --overlaps lists every pair, not the worst ten. Fixing overlap means working
    # through the tail, and a top-ten list hides exactly the pairs still left at the end.
    _worst = sorted(OVL, key=lambda r: -r[4])
    if '--overlaps' not in sys.argv:
        _worst = _worst[:10]
    for _s, _cls, _a, _b, _ar in _worst:
        print(f"      {_s:<14} {_cls:<14} {str(_a)[:30]:<30} x {str(_b)[:30]}"
              + (f'  {_ar:g} mm2' if _ar else ''))

    print(f"\n  power symbols forced out of line with a sibling: {len(STAGGER)}"
          f"   <- each one needs something genuinely in the way")
    for _s, _blk, _net, _d in STAGGER[:8]:
        print(f"      {_s:<14} {_blk:<8} {_net:<12} could not sit at depth {_d}")

    if REGISTRY_SHORT:
        print("\n  !! the overlap pass did not see everything that was drawn:")
        for _s, _tok, _have, _file, _cls in REGISTRY_SHORT:
            print(f"     {_s}: registry has {_have} {_tok}, the file has {_file}. "
                  f"Every {_cls} count above is a FLOOR, not a measurement.")

    # ---- what the layout table asked for, and what it got -----------------------
    print(f"\n  layout table: {len(LAYOUT_REPORT)} item(s) to read")
    if not LAYOUT_REPORT and LAYOUT:
        print("    every block is listed and every anchor was honoured exactly.")
    for _s, _r, _kind, _why in LAYOUT_REPORT:
        print(f"    {_s:<10} {_r:<6} {_kind:<6} {_why}")

    print("\n  signal flow (left to right):")
    bad = 0
    for name, order, edges in FLOW_REPORT:
        print(f"    {name:<16} " + "  ->  ".join(
            " ".join(r for r, k in order if k == lvl)
            for lvl in sorted({k for _r, k in order})))
        for a, b in edges:
            pa, pb = FLOW_POS.get(a), FLOW_POS.get(b)
            if pa and pb and pa[1] != pb[1]:
                bad += 1
    tot_e = sum(len(e) for _n, _o, e in FLOW_REPORT)
    for _s, _xm, _ym in OVERFLOW:
        print(f"  !! {_s} runs off the {SHEET_W:g} x {SHEET_H:g} mm sheet: "
              f"content reaches {_xm} x {_ym} mm")
    for _s, _r, _p1, _p2, _n1, _n2 in STACKED:
        print(f"  !! {_s}: {_r} pins {_p1} and {_p2} share a coordinate but carry "
              f"{_n1} and {_n2} - the symbol is hiding a short")
    _ttt = sum(r[1] for r in READ_REPORT)
    _tww = sum(r[2] for r in READ_REPORT)
    print("\n  readability: text collisions (invisible to ERC, and what a reviewer sees)")
    for _s, _a, _b in READ_REPORT:
        print(f"    {_s:<16} {_a:>4} text-on-text, {_b:>4} wire-through-text")
    print(f"    {'TOTAL':<16} {_ttt:>4} text-on-text, {_tww:>4} wire-through-text"
          f"   <- both to zero")
    for _s, _n in DIAGONALS:
        print(f"  !! {_s}: {_n} diagonal wire(s) - orthogonal segments only")
    for _s in FLAGS_DROPPED:
        print(f"  !! {_s}: no room for the PWR_FLAG strip - those rails have NO flag")
    for _s, _r, _m in NOTES_DROPPED:
        print(f"  !! {_s}: no room on the sheet for {_r}'s note \"{_m}...\" - it is NOT "
              f"on the drawing")
    for _s, _xm, _ym in EXTENT:
        print(f"  {_s:<16} content {_xm:>5} x {_ym:>5} mm of {SHEET_W:g} x {SHEET_H:g}")
    print(f"  block boxes that overlap another block's box: {len(BOXOVL)}"
          f"   <- drive to zero")
    for _s, _a, _b, _ra, _rb in BOXOVL[:12]:
        print(f"      {_s}: {_a} {_ra} x {_b} {_rb}")
    print(f"    connected block pairs: {tot_e}, split across shelf rows: {bad}"
          f"   <- drive to zero")
    # Distance matters as much as the count. Widening the search cuts the stranded
    # number by pushing parts further from the pin they serve - a better score and a
    # worse schematic - so the two are reported together and judged together.
    if _BOXBLK:
        import collections as _cb
        print("  what blocks U1 caps at column 5:",
              dict(_cb.Counter(t for _d, _n, t in _BOXBLK).most_common(6)))
    if _U1:
        import collections as _cu
        _bycol = _cu.Counter(c for _d, _n, _y, c, _mm in _U1)
        print(f"  U1 shunts placed: {len(_U1)}  by column: {dict(sorted(_bycol.items()))}")
    if _DIST:
        _ds = sorted(_DIST)
        print(f"  shunt distance from its pin: median {_ds[len(_ds)//2]:.0f} mm,"
              f" 90th pct {_ds[int(len(_ds) * 0.9)]:.0f} mm, worst {_ds[-1]:.0f} mm")
        print(f"  shunts further than 40 mm from their pin: "
              f"{sum(1 for v in _ds if v > 40)}   <- drive to zero")

    if '--emit-layout' in sys.argv:
        emit_layout()
        return

    # A table that no longer describes the drawing is worse than no table: it reads like a
    # record of a decision while the sheet has moved on without it. That is exactly how
    # VIA_BY_HAND stopped describing the board. The sheets are written either way - the
    # drawing is not the thing in doubt - but the run FAILS, so the stale entry has to be
    # settled rather than scrolled past. --emit-layout is how you settle it.
    print(f"\n  wire segments that would join a foreign net: {len(WIRE_UNSAFE)}"
          f"   <- a short, drawn rather than reported")
    for _s, _n, _ax, _ay, _bx, _by in WIRE_UNSAFE[:10]:
        print(f"      {_s:<14} {str(_n):<18} ({_ax:g}, {_ay:g}) -> ({_bx:g}, {_by:g})")
    if WIRE_UNSAFE:
        print(f"\n  FAIL: {len(WIRE_UNSAFE)} segment(s) above end on a wire of another net. "
              f"KiCad joins\n        wires at an endpoint, so each one is a short. The netlist "
              f"diff would catch\n        these eventually; this says WHERE they were drawn.")
        sys.exit(1)

    if LAYOUT_REPORT:
        print(f"\n  FAIL: {len(LAYOUT_REPORT)} layout-table item(s) above. The table and the "
              f"drawing disagree.\n        Fix layout.py, or rewrite it from this run with "
              f"--emit-layout.")
        sys.exit(1)


def emit_layout():
    """Write hardware/design/layout.py from what this run actually drew.

    The table is BORN from the generator rather than transcribed into it, so the first
    version is by construction the drawing that already exists: adopting the table changes
    nothing, and every later diff is a composition decision somebody made on purpose. A
    table hand-copied out of a PDF would have started life disagreeing with the sheet in
    ways nobody could separate from the changes they meant to make.
    """
    out = ['"""Block order and anchors for the generated schematic - the composition, as data.',
           '',
           'Read by tools/gen_schematic.py. Formatting used to live inside the .kicad_sch,',
           'which cost the hand format pass of 2026-12-01: a regeneration overwrites it, a',
           'KiCad save rewrites the whole file around it, and none of it is reviewable in a',
           'diff. This is the same arrangement as the SILK table in placement.py on the board',
           'side - the generator honours what is here and REPORTS whatever it cannot.',
           '',
           'ORDER is the order blocks are packed, left to right and top to bottom. It',
           'overrides the generator\'s flow sort, which ranks blocks by distance from the',
           'largest part and is a sensible default rather than a decision.',
           '',
           'ANCHOR pins a block\'s symbol to a coordinate, overriding the shelf packer. Only',
           'an anchor off the paper is refused. Anything else is honoured and reported, so a',
           'table that has gone stale says so on every run.',
           '',
           'Generated by `gen_schematic.py --emit-layout`. Edit it by hand from here.',
           '"""',
           '']
    order, anchor = [], []
    for name, res, pos, flow in LAYOUT_EMIT:
        same = ' (same as the flow sort)' if res == flow else ''
        order.append(f'    {name!r}: [')
        order.append(f'        # {len(res)} blocks{same}')
        line = '        '
        for r in res:
            if len(line) + len(r) + 4 > 96:
                order.append(line.rstrip())
                line = '        '
            line += f'{r!r}, '
        order.append(line.rstrip())
        order.append('    ],')
        anchor.append(f'    {name!r}: {{')
        for r in res:
            x, y = pos[r]
            anchor.append(f'        {r!r:<8}: ({x:g}, {y:g}),')
        anchor.append('    },')
    out.append('ORDER = {')
    out += order
    out.append('}')
    out.append('')
    out.append('# Every block is anchored, so the shelf packer currently decides nothing. That is')
    out.append('# deliberate for the first version: it makes the drawing reproducible before it')
    out.append('# makes it better. Delete an entry to hand that block back to the packer.')
    out.append('ANCHOR = {')
    out += anchor
    out.append('}')
    path = os.path.join(ROOT, 'hardware/design/layout.py')
    open(path, 'w').write('\n'.join(out) + '\n')
    print(f"\n  wrote {path} - {sum(len(r) for _n, r, _p, _f in LAYOUT_EMIT)} blocks "
          f"across {len(LAYOUT_EMIT)} sheets")


if __name__ == '__main__':
    main()
