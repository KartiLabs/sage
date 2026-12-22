#!/usr/bin/env python3
"""Generate hardware/EPD-Magnet.kicad_pcb from the schematic netlist and placement.py.

KiCad's CLI has no "update PCB from schematic", so the board is generated the same way the
schematic was: from a reviewable table, verified afterwards by DRC rather than by eye.

What this produces: the 4-layer stackup, the board outline with its chamfers, FPC slot and boss
holes, every footprint placed and linked to its schematic symbol, and the nets. It does NOT
route - that is the next piece of work, and a script would do it badly.

Usage: python3 tools/gen_pcb.py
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
KD = kicad_paths.footprint_dir()
LOCAL = os.path.join(ROOT, 'hardware/lib/Karti.pretty')
NET = sys.argv[1] if len(sys.argv) > 1 else None


# Deterministic ids, for the same reason the schematic has them: with uuid4() every
# regeneration rewrites the whole file, so a diff cannot show what a change did to the
# board, and the footprint instance paths - which link the board to the schematic - move
# underneath it.
_UUID_NS = uuid.uuid5(uuid.NAMESPACE_DNS, 'kartilabs.board')
_uuid_n = [0]


def u():
    _uuid_n[0] += 1
    return str(uuid.uuid5(_UUID_NS, f'EPD-Magnet#{_uuid_n[0]}'))


def load(path):
    m = _load_source(os.path.basename(path)[:-3], path)
    return m


P = load(os.path.join(ROOT, 'hardware/design/placement.py'))
P_ = P


def ky(y):
    """board y (up from the bottom edge) -> KiCad y (down from the top edge)."""
    return round(P.BOARD_H - y, 4)


def fp_path(fid):
    lib, name = fid.split(':', 1)
    d = LOCAL if lib == 'Karti' else os.path.join(KD, lib + '.pretty')
    return os.path.join(d, name + '.kicad_mod')


def fp_src(fid):
    return open(fp_path(fid)).read()


def _blocks(s, tag):
    i = 0
    while True:
        i = s.find(tag, i)
        if i < 0:
            return
        d, j = 0, i
        while j < len(s):
            if s[j] == '(':
                d += 1
            elif s[j] == ')':
                d -= 1
                if d == 0:
                    j += 1
                    break
            j += 1
        yield s[i:j]
        i = j


# A dot, a tick, or a diode's cathode bar - SOD-123 draws that 2.00 mm long, which a
# 1.8 mm threshold rejected and left three Schottkys with no orientation mark at all.
# A body outline on these parts is 4 mm and up, so there is plenty of daylight.
PIN1_MAX_SPAN = 2.2
PIN1_MAX_DIST = 4.0      # how far from pad 1 the mark may sit


def fp_pad1(src):
    """Local position of pad 1 - or A1, or K - the pin a silkscreen dot marks."""
    for want in ('1', 'A1', 'K'):
        m = re.search(r'\(pad "' + re.escape(want) + r'"[^\n]*\n?\s*\(at ([-\d.]+) ([-\d.]+)',
                      src)
        if m:
            return float(m.group(1)), float(m.group(2))
    return None


def is_pin1_mark(item, pad1):
    """Is this silkscreen item a pin-1 mark rather than part of the outline?"""
    if pad1 is None:
        return False
    xs = [float(a) for a, _b in re.findall(r'\((?:xy|start|end|center) ([-\d.]+) ([-\d.]+)\)',
                                           item)]
    ys = [float(b) for _a, b in re.findall(r'\((?:xy|start|end|center) ([-\d.]+) ([-\d.]+)\)',
                                           item)]
    if not xs:
        return False
    if max(xs) - min(xs) > PIN1_MAX_SPAN or max(ys) - min(ys) > PIN1_MAX_SPAN:
        return False
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    return (cx - pad1[0]) ** 2 + (cy - pad1[1]) ** 2 <= PIN1_MAX_DIST ** 2


def fp_crtyd(src):
    """F.CrtYd bounding box in footprint coordinates: (cx, cy, w, h), or None.

    The courtyard is what a part actually needs on the board - body, leads and the room a
    machine needs around it - so it is the right collision shape for packing. Packing on the
    PAD box instead put test points and capacitors inside the battery pads and the ship-mode
    switch: 15 of 17 courtyard overlaps were against P1, S3 and IC1, all three of them parts
    whose body is much larger than their pads.

    The exception is a footprint whose courtyard is really a keep-out: KiCad's
    ESP32-S3-WROOM-1 draws 48 x 41 mm because it includes the antenna exclusion zone, which
    would reserve a third of this board. That one is named in placement.py's BODY_OVERRIDE,
    where the reason is written down, and never discovered by guessing here.
    """
    xs, ys = [], []
    for tag in ('(fp_rect', '(fp_line', '(fp_poly', '(fp_circle'):
        for blk in _blocks(src, tag):
            if '"F.CrtYd"' not in blk:
                continue
            for m in re.finditer(r'\((?:xy|start|end|center) ([-\d.]+) ([-\d.]+)\)', blk):
                xs.append(float(m.group(1)))
                ys.append(float(m.group(2)))
    if not xs:
        return None
    return ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2,
            max(xs) - min(xs), max(ys) - min(ys))


def fp_box(src):
    """Pad bounding box in footprint coordinates: (cx, cy, w, h)."""
    xs, ys = [], []
    for m in re.finditer(r'\(pad [^\n]*\n?\s*\(at ([-\d.]+) ([-\d.]+)[^)]*\)\s*\n?\s*\(size ([\d.]+) ([\d.]+)\)', src):
        x, y, w, h = map(float, m.groups())
        xs += [x - w / 2, x + w / 2]
        ys += [y - h / 2, y + h / 2]
    if not xs:
        return (0.0, 0.0, 1.0, 1.0)
    return ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2,
            max(xs) - min(xs), max(ys) - min(ys))


def parse_netlist(path):
    s = open(path).read()
    comps = {}
    for ref, blk in re.findall(r'\(comp\s*\(ref "([^"]+)"\)(.*?)\n\s*\)\n', s, re.S):
        fp = re.search(r'\(footprint "([^"]+)"\)', blk)
        val = re.search(r'\(value "([^"]*)"\)', blk)
        tp = re.search(r'\(tstamps "/?([^"]*)"\)', blk) or re.search(r'\(tstamp "/?([^"]*)"\)', blk)
        comps[ref] = dict(fp=fp.group(1) if fp else None,
                          val=val.group(1) if val else '',
                          path=tp.group(1) if tp else '')
    nets = {}
    lines = s.splitlines()
    cur = None
    for i, l in enumerate(lines):
        t = l.strip()
        if t.startswith('(code "') and i + 1 < len(lines) and '(name "' in lines[i + 1]:
            cur = re.search(r'\(name "([^"]*)"\)', lines[i + 1]).group(1)
            nets.setdefault(cur, [])
        m = re.match(r'\(ref "([^"]+)"\)', t)
        if m:
            ref = m.group(1)
        m = re.match(r'\(pin "([^"]+)"\)', t)
        if m and cur:
            nets[cur].append((ref, m.group(1)))
    return comps, nets


def outline_poly():
    """The board edge as a polygon, chamfers included, in KiCad coordinates."""
    W, H = P_.BOARD_W / 2, P_.BOARD_H
    c = P_.CHAMFERS
    return [(-W + c['bl'], ky(0)), (W - c['br'], ky(0)),
            (W, ky(c['br'])), (W, ky(H - c['tr'])),
            (W - c['tr'], ky(H)), (-W + c['tl'], ky(H)),
            (-W, ky(H - c['tl'])), (-W, ky(c['bl']))]


def point_in(poly, px, py):
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > py) != (y2 > py) and px < (x2 - x1) * (py - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def rects_overlap(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def place_all(comps, srcs, nets=None):
    """First-fit on a grid, with fixed parts and keep-outs as obstacles.

    The previous version packed into regions without knowing about the fixed parts, so every
    packed part landed on top of J3, IC1, J1, U1 and the rest - 142 shorts and 122 courtyard
    collisions. Obstacles are now explicit.
    """
    # 0.50 places all 176 parts; 0.55 is tidier but leaves 7 test pads homeless. A complete
    # board beats a prettier incomplete one, and this placement needs a human pass either way.
    poly_board = outline_poly()
    M = 0.50
    obstacles, place = [], {}

    def box_for(ref, px, py, rot=0):
        """Obstacle rectangle in KiCad coordinates, honouring rotation.

        Not honouring it was the bug behind 106 shorts: U2, U4 and the side switches are placed
        at 90 degrees, so their real footprint is the transpose of the unrotated pad box and
        other parts were packed straight through them.
        """
        if ref in getattr(P, 'BODY_OVERRIDE', {}):
            w, h, cx, cy = P.BODY_OVERRIDE[ref]
        else:
            # Pads, not the courtyard. Packing on courtyards is correct in principle and
            # this board is too dense for it: it left 5 of 176 parts unplaced and took DRC
            # errors from 28 to 124. The parts whose body really is much larger than their
            # pads are named in BODY_OVERRIDE above, with their measured courtyard.
            cx, cy, w, h = fp_box(srcs[comps[ref]['fp']])
        r = rot % 360
        if r == 90:
            cx, cy, w, h = cy, -cx, h, w
        elif r == 180:
            cx, cy = -cx, -cy
        elif r == 270:
            cx, cy, w, h = -cy, cx, h, w
        kx, kyy = px + cx, ky(py) + cy
        return (kx - w / 2 - M, kyy - h / 2 - M, kx + w / 2 + M, kyy + h / 2 + M)

    # Silk keep-outs are obstacles like any other: the packer must not fill the space a
    # label needs, or the label gets nudged onto a pad and stops being readable.
    for kx0, ky0, kx1, ky1 in getattr(P, 'SILK_KEEPOUT', []):
        obstacles.append((kx0, ky(ky1), kx1, ky(ky0)))

    fixed_boxes = {}
    for ref, (px, py, rot) in P.FIXED.items():
        if ref not in comps:
            continue
        place[ref] = (px, py, rot)
        bx = box_for(ref, px, py, rot)
        for other, ob in fixed_boxes.items():
            if rects_overlap(bx, ob):
                print(f"  ** FIXED parts collide: {ref} and {other} **")
        fixed_boxes[ref] = bx
        obstacles.append(bx)

    # explicit keep-outs, in KiCad coordinates
    # 1.0 mm around the pocket: the house rule wants 0.5 mm copper-to-edge and the pocket is a
    # real cut-out, so parts packed flush against it fail edge clearance.
    b = P.BATTERY_POCKET
    obstacles.append((b['x0'] - 1.0, ky(b['y1']) - 1.0, b['x1'] + 1.0, ky(b['y0']) + 1.0))
    a = P.ANTENNA_KEEPOUT
    obstacles.append((a['x0'], ky(a['y1']), a['x1'], ky(a['y0'])))
    f = P.FPC_SLOT
    obstacles.append((f['x'] - f['w'] / 2 - 1, ky(f['y_hi']) - 1,
                      f['x'] + f['w'] / 2 + 1, ky(f['y_lo']) + 1))
    for bx, by, dia in P.BOSS_HOLES:
        obstacles.append((bx - dia / 2 - 1, ky(by) - dia / 2 - 1,
                          bx + dia / 2 + 1, ky(by) + dia / 2 + 1))

    # Who shares a net with whom. GND and 3V3 are on planes, so they pull everything towards
    # everything and tell us nothing about where a part wants to sit.
    PLANE = {'GND', '3V3'}
    neigh = {}
    for n, pins in (nets or {}).items():
        if n in PLANE or len(pins) > 12:
            continue
        refs = {r for r, _ in pins}
        for r in refs:
            neigh.setdefault(r, set()).update(refs - {r})

    # Place in a wave outward from the fixed parts: a part with placed neighbours goes next, so
    # it can be put beside them.
    free = [r for r in comps if r not in P.FIXED]
    area = {r: fp_box(srcs[comps[r]['fp']])[2] * fp_box(srcs[comps[r]['fp']])[3] for r in free}
    order, remaining = [], set(free)
    while remaining:
        # The reference breaks ties. `remaining` is a SET, and sorted() is stable, so two
        # parts with the same neighbour count and the same area - which is most of the
        # passives on this board - came out in set-iteration order. That order moves with
        # Python's string hash seed, so the BOARD moved between runs: different placement,
        # different DRC count, nothing to compare a change against.
        scored = sorted(remaining,
                        key=lambda r: (-len(neigh.get(r, set()) & set(place)), -area[r], r))
        pick = scored[0]
        order.append(pick)
        remaining.discard(pick)
        place[pick] = None                     # mark as "will be placed", for the score above
    for r in order:
        del place[r]
    owner = {r: o for r, o in getattr(P, 'OWNER', {}).items() if r in comps and o in place}
    free = [r for r in owner if r not in P.FIXED] + [r for r in order if r not in owner]

    STEP = 0.5
    leftover = []
    for ref in free:
        hint = P.REGION_HINT.get(ref)
        first = [hint] + getattr(P, 'REGION_SPILL', {}).get(hint, []) if hint else []
        rank = {n: i for i, n in enumerate(first)}
        regions = sorted(P.REGIONS, key=lambda r: rank.get(r['name'], len(rank)))
        # where would this part like to be? beside the parts it is already wired to
        pals = ([place[owner[ref]]] if ref in owner else
                [place[o] for o in neigh.get(ref, ()) if o in place and place[o]])
        if pals:
            tx = sum(p[0] for p in pals) / len(pals)
            ty = sum(ky(p[1]) for p in pals) / len(pals)
        else:
            tx = ty = None

        done = False
        for reg in regions:
            cx, cy, w, h = fp_box(srcs[comps[ref]['fp']])
            cands = []
            y = reg['y0']
            while y + h + 2 * M <= reg['y1']:
                x = reg['x0']
                while x + w + 2 * M <= reg['x1']:
                    px = x + w / 2 - cx
                    py = y + h / 2 + cy
                    if tx is None:
                        cands.append((0.0, px, py))
                    else:
                        cands.append(((px - tx) ** 2 + (ky(py) - ty) ** 2, px, py))
                    x += STEP
                y += STEP
            cands.sort()
            for _, px, py in cands:
                # No inductor under a magnet: N52 biases the core and the rails collapse.
                if re.match(r'^(L|FB)\d', ref) and any(
                        math.hypot(px - mx, py - my) <= P.MAGNET_R + 2.6 for mx, my in P.MAGNETS):
                    continue
                bx = box_for(ref, px, py)
                corners = [(bx[0], bx[1]), (bx[2], bx[1]), (bx[2], bx[3]), (bx[0], bx[3])]
                # the packing regions are rectangles, so the four corner chamfers are invisible
                # to them - R39 landed in the bottom-left cut. Check the real polygon.
                if any(not point_in(poly_board, cx_, cy_) for cx_, cy_ in corners):
                    continue
                if not any(rects_overlap(bx, o) for o in obstacles):
                    place[ref] = (round(px, 3), round(py, 3), 0)
                    obstacles.append(bx)
                    done = True
                    break
            if done:
                break
        if not done:
            leftover.append(ref)
    return place, leftover


def outline():
    W, H = P.BOARD_W / 2, P.BOARD_H
    c = P.CHAMFERS
    pts = [
        (-W + c['bl'], 0), (W - c['br'], 0),
        (W, c['br']), (W, H - c['tr']),
        (W - c['tr'], H), (-W + c['tl'], H),
        (-W, H - c['tl']), (-W, c['bl']),
    ]
    s = ''
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        s += (f'\t(gr_line\n\t\t(start {x1:g} {ky(y1):g})\n\t\t(end {x2:g} {ky(y2):g})\n'
              f'\t\t(stroke (width 0.1) (type default))\n\t\t(layer "Edge.Cuts")\n\t\t(uuid "{u()}")\n\t)\n')
    # FPC slot: a rounded rectangular cutout
    f = P.FPC_SLOT
    x0, x1 = f['x'] - f['w'] / 2, f['x'] + f['w'] / 2
    for a, b, cc, d in [(x0, f['y_lo'], x1, f['y_lo']), (x1, f['y_lo'], x1, f['y_hi']),
                        (x1, f['y_hi'], x0, f['y_hi']), (x0, f['y_hi'], x0, f['y_lo'])]:
        s += (f'\t(gr_line\n\t\t(start {a:g} {ky(b):g})\n\t\t(end {cc:g} {ky(d):g})\n'
              f'\t\t(stroke (width 0.1) (type default))\n\t\t(layer "Edge.Cuts")\n\t\t(uuid "{u()}")\n\t)\n')
    # Battery pocket: a real Edge.Cuts cut-out. Option A puts the cell IN the board so its
    # thickness shares the component z-band; drawn only on Cmts.User it would be fabricated solid.
    b = P.BATTERY_POCKET
    corners = [(b['x0'], b['y0']), (b['x1'], b['y0']), (b['x1'], b['y1']), (b['x0'], b['y1'])]
    for i in range(4):
        x1, y1 = corners[i]
        x2, y2 = corners[(i + 1) % 4]
        s += (f'\t(gr_line\n\t\t(start {x1:g} {ky(y1):g})\n\t\t(end {x2:g} {ky(y2):g})\n'
              f'\t\t(stroke (width 0.1) (type default))\n\t\t(layer "Edge.Cuts")\n\t\t(uuid "{u()}")\n\t)\n')

    for bx, by, dia in P.BOSS_HOLES:
        s += (f'\t(gr_circle\n\t\t(center {bx:g} {ky(by):g})\n'
              f'\t\t(end {bx + dia / 2:g} {ky(by):g})\n'
              f'\t\t(stroke (width 0.1) (type default))\n\t\t(fill none)\n'
              f'\t\t(layer "Edge.Cuts")\n\t\t(uuid "{u()}")\n\t)\n')
    return s


def zones(netno):
    """Copper pours. KiCad's CLI can fill them (--refill-zones), so emitting outlines is enough.

    In1 is a solid GND plane and In2 a solid 3V3 plane - the two biggest nets on the board, 110
    and 30-odd pads, carried by copper rather than by a hundred traces. F.Cu and B.Cu get GND
    pours too, so top-layer GND pads connect straight into them.
    """
    W, H = P.BOARD_W / 2, P.BOARD_H
    c = P.CHAMFERS
    pts = [
        (-W + c['bl'], 0), (W - c['br'], 0),
        (W, c['br']), (W, H - c['tr']),
        (W - c['tr'], H), (-W + c['tl'], H),
        (-W, H - c['tl']), (-W, c['bl']),
    ]
    poly = '\n'.join(f'\t\t\t\t(xy {x:g} {ky(y):g})' for x, y in pts)
    out = ''
    for layer, net in [('In1.Cu', 'GND'), ('In2.Cu', '3V3'), ('F.Cu', 'GND'), ('B.Cu', 'GND')]:
        if net not in netno:
            continue
        out += (f'\t(zone\n\t\t(net {netno[net]})\n\t\t(net_name "{net}")\n'
                f'\t\t(layer "{layer}")\n\t\t(uuid "{u()}")\n'
                f'\t\t(hatch edge 0.508)\n'
                f'\t\t(connect_pads\n\t\t\t(clearance 0.2)\n\t\t)\n'
                f'\t\t(min_thickness 0.2)\n\t\t(filled_areas_thickness no)\n'
                f'\t\t(fill\n\t\t\t(thermal_gap 0.3)\n\t\t\t(thermal_bridge_width 0.4)\n\t\t)\n'
                f'\t\t(polygon\n\t\t\t(pts\n{poly}\n\t\t\t)\n\t\t)\n\t)\n')
    return out


def silkscreen(padrects=(), bodyrects=(), poly_edge=None):
    """The functional silkscreen, from placement.py's SILK table.

    Nothing else reaches F.Silkscreen: no reference designators, no footprint outlines.
    The test for a line being here is whether someone at the bench, board in hand and no
    schematic open, needs it - which button does what, the UART pin-out, which way the
    ship switch is ON, and the board's own identity.
    """
    EDGE = 1.0          # silk to board edge, same order as the copper-to-edge rule
    bp = P.BATTERY_POCKET

    def on_board(cx, cy, w, h):
        """Inside the outline and off the battery cut-out.

        Nudging a label off a pad is no good if it lands over the edge or over the hole -
        the first nudge traded 15 silk-over-copper warnings for 7 silk-over-edge ones.
        """
        # The OUTLINE POLYGON, chamfers included - not a rectangle. A rectangular board
        # test is how things end up past a chamfer: it is the exact defect that put two
        # parts over a corner on this board, and the silk placer still had it. The only
        # spot it could find for EN was (-28.5, 5.5), which is 0.5 mm OUTSIDE the
        # bottom-left chamfer, and it would have printed there and said nothing.
        if poly_edge is not None:
            ew, eh = w / 2 + EDGE, h / 2 + EDGE      # the label plus its edge clearance
            if not all(point_in(poly_edge, cx + sx * ew, cy + sy * eh)
                       for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1))):
                return False
            # Boss holes and the FPC slot are cut out of the board too, and a label over
            # either prints on nothing.
            byy = P.BOARD_H - cy
            for bx, bby, bd in getattr(P, 'BOSS_HOLES', []):
                if abs(cx - bx) < w / 2 + bd / 2 and abs(byy - bby) < h / 2 + bd / 2:
                    return False
            fs = getattr(P, 'FPC_SLOT', None)
            if fs and (abs(cx - fs['x']) < w / 2 + fs['w'] / 2
                       and fs['y_lo'] - h / 2 < byy < fs['y_hi'] + h / 2):
                return False
        elif abs(cx) + w / 2 > P.BOARD_W / 2 - EDGE:
            return False
        by = P.BOARD_H - cy                      # back to board coordinates
        if poly_edge is None and not (EDGE + h / 2 < by < P.BOARD_H - EDGE - h / 2):
            return False
        return not (bp['x0'] - w / 2 < cx < bp['x1'] + w / 2
                    and bp['y0'] - h / 2 < by < bp['y1'] + h / 2)

    placed = []          # silk text already positioned, so labels do not stack

    def clear_of_pads(cx, cy, w, h):
        if not on_board(cx, cy, w, h):
            return False
        # Other labels count. Nudging only off the copper printed UART across 3V3 - one
        # label moved onto another and the DRC silk_overlap rule was the only witness.
        for qx, qy, qw, qh in placed:
            if abs(cx - qx) < (w + qw) / 2 + 0.3 and abs(cy - qy) < (h + qh) / 2 + 0.3:
                return False
        # Inside a part's courtyard the ink is under the part. No margin here: touching a
        # courtyard edge is fine, overlapping it is a label nobody will ever read.
        if any(abs(cx - bx) < w / 2 + bw and abs(cy - by) < h / 2 + bh
               for _r, bx, by, bw, bh in bodyrects):
            return False
        return not any(abs(cx - px) < (w / 2 + pw) and abs(cy - py) < (h / 2 + ph)
                       for px, py, pw, ph in padrects)

    def nudge(x, y, txt, size, rot):
        """Move a label the least distance that gets it off the copper.

        A label printed across a pad is the opposite of crisp, and on a board this dense
        the first position for a label is often occupied. The search is deliberately small:
        a label that wanders is worse than one that overlaps, because it ends up describing
        the wrong part.
        """
        w, h = len(txt) * size * 0.75 + 0.3, size + 0.3
        if rot % 180 == 90:
            w, h = h, w
        kx, kyy = x, ky(y)
        if clear_of_pads(kx, kyy, w, h):
            return x, y
        best = None
        for r in [0.5 * i for i in range(1, 13)]:
            for dx, dy in ((0, -r), (0, r), (-r, 0), (r, 0),
                           (-r, -r), (r, -r), (-r, r), (r, r)):
                if clear_of_pads(kx + dx, kyy + dy, w, h):
                    best = (x + dx, y - dy)
                    break
            if best:
                break
        if best:
            # A label that MOVED is as much a problem as one that could not. The search
            # above walks outward to 6 mm and takes the first clear spot, so a crowded
            # corner can carry a label far enough that it reads as the next part's -
            # SHIP drifted 6.0 mm from S3 and BOOT 5.5 mm from S2, and nothing said so,
            # because the only report here fired when the search FAILED. Anything past
            # 2 mm gets named: the table, not the search, decides where a label goes.
            if abs(best[0] - x) > 2.0 or abs(best[1] - y) > 2.0:
                moved.append((txt, (x, y), (round(best[0], 1), round(best[1], 1))))
        if best is None:
            # A label that could not be moved is printed where the table put it, over
            # whatever is there. That used to happen in silence: the only witness was a
            # silk_over_copper warning in a DRC report nobody reads line by line, and
            # three labels - OFF, BOOT and the battery minus - sat on pads for two
            # revisions. Say so, and name the label, so the TABLE gets fixed.
            # Search wider, purely to SUGGEST. The label still prints where the table
            # put it: a 10 mm wander would describe the wrong part, and that decision
            # belongs to whoever writes the table, not to this function.
            far = None
            for r in [0.5 * i for i in range(13, 31)]:
                for dx, dy in ((0, -r), (0, r), (-r, 0), (r, 0),
                               (-r, -r), (r, -r), (-r, r), (r, r)):
                    if clear_of_pads(kx + dx, kyy + dy, w, h):
                        far = (round(x + dx, 1), round(y - dy, 1))
                        break
                if far:
                    break
            stuck.append((txt, (x, y), far))
        return best or (x, y)

    stuck, moved = [], []
    out = ''
    for x, y, txt, size, rot, layer in getattr(P, 'SILK', []):
        if layer.startswith('F.'):
            x, y = nudge(x, y, txt, size, rot)
            _w, _h = len(txt) * size * 0.75 + 0.3, size + 0.3
            if rot % 180 == 90:
                _w, _h = _h, _w
            placed.append((x, ky(y), _w, _h))
        # Text on the BACK must be mirrored, text on the front must not. Getting this the
        # wrong way round prints the silkscreen backwards and nothing in DRC says so.
        just = '\n\t\t\t(justify mirror)' if layer.startswith('B.') else ''
        out += (f'\t(gr_text "{txt}"\n\t\t(at {x:g} {ky(y):g}{" " + str(rot) if rot else ""})\n'
                f'\t\t(layer "{layer}")\n\t\t(uuid "{u()}")\n'
                f'\t\t(effects (font (size {size:g} {size:g}) '
                # NOT mirrored: this is FRONT silkscreen. `justify mirror` is for text on
                # the back, and would have printed every one of these backwards.
                f'(thickness {max(0.15, size * 0.15):.3g})){just})\n\t)\n')
    for txt, was, now in moved:
        d = math.hypot(now[0] - was[0], now[1] - was[1])
        print(f'  silk {txt!r} nudged {d:.1f} mm, {was} -> {now}. Far enough to read as '
              f'another part\'s label - set it in placement.py SILK instead.')
    for txt, was, far in stuck:
        where = f'nearest clear spot {far}' if far else 'nothing clear within 15 mm either'
        print(f'  silk {txt!r} at {was} has nowhere to go within 6 mm and prints on '
              f'copper: {where}. Move it in placement.py SILK.')
    return out


def annotations():
    """Keep-outs and the battery pocket, on user layers so layout can see them."""
    s = ''
    b = P.BATTERY_POCKET
    s += (f'\t(gr_text "battery pocket 42 x 62 - cut out"\n\t\t(at 0 {ky(b["y1"] - 3):g} 0)\n'
          f'\t\t(layer "Cmts.User")\n\t\t(uuid "{u()}")\n'
          f'\t\t(effects (font (size 1.5 1.5) (thickness 0.25)))\n\t)\n')
    for mx, my in P.MAGNETS:
        s += (f'\t(gr_circle\n\t\t(center {mx:g} {ky(my):g})\n'
              f'\t\t(end {mx + P.MAGNET_R:g} {ky(my):g})\n'
              f'\t\t(stroke (width 0.15) (type dash))\n\t\t(fill none)\n'
              f'\t\t(layer "Cmts.User")\n\t\t(uuid "{u()}")\n\t)\n')
    a = P.ANTENNA_KEEPOUT
    s += (f'\t(gr_rect\n\t\t(start {a["x0"]:g} {ky(a["y0"]):g})\n\t\t(end {a["x1"]:g} {ky(a["y1"]):g})\n'
          f'\t\t(stroke (width 0.2) (type dash))\n\t\t(fill none)\n'
          f'\t\t(layer "Cmts.User")\n\t\t(uuid "{u()}")\n\t)\n')
    s += (f'\t(gr_text "ANTENNA - no copper, no steel"\n\t\t(at 0 {ky(a["y0"] - 2):g} 0)\n'
          f'\t\t(layer "Cmts.User")\n\t\t(uuid "{u()}")\n'
          f'\t\t(effects (font (size 1.2 1.2) (thickness 0.2)))\n\t)\n')
    return s


STACKUP = """\t\t(stackup
\t\t\t(layer "F.SilkS" (type "Top Silk Screen"))
\t\t\t(layer "F.Paste" (type "Top Solder Paste"))
\t\t\t(layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))
\t\t\t(layer "F.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "dielectric 1" (type "prepreg") (thickness 0.2104) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
\t\t\t(layer "In1.Cu" (type "copper") (thickness 0.0152))
\t\t\t(layer "dielectric 2" (type "core") (thickness 0.48) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
\t\t\t(layer "In2.Cu" (type "copper") (thickness 0.0152))
\t\t\t(layer "dielectric 3" (type "prepreg") (thickness 0.2104) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
\t\t\t(layer "B.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))
\t\t\t(layer "B.Paste" (type "Bottom Solder Paste"))
\t\t\t(layer "B.SilkS" (type "Bottom Silk Screen"))
\t\t\t(copper_finish "ENIG")
\t\t\t(dielectric_constraints no)
\t\t)
"""



def validate_pads(padpos):
    """Every pad must sit on copper that exists, with none of it over a hole.

    Checked on the pad's CORNERS, not its centre. A centre-only test passes a pad half
    hanging over a mounting hole, which is how a button ended up with a pad across one -
    the hole is drilled through the land and the joint has nothing to wet.

    Everything that removes copper counts: the board outline with its chamfers, the
    battery cut-out, the FPC slot, and the mechanical boss holes.
    """
    poly = outline_poly()
    bp, fs = P_.BATTERY_POCKET, P_.FPC_SLOT
    bad = {}

    def note(where, ref):
        bad.setdefault(where, set()).add(ref)

    for net, px, py, pw, ph, ref, _num in padpos:
        hw, hh = (pw or 0) / 2, (ph or 0) / 2
        for cx, cy in ((px - hw, py - hh), (px + hw, py - hh),
                       (px - hw, py + hh), (px + hw, py + hh), (px, py)):
            by = P_.BOARD_H - cy
            if not point_in(poly, cx, cy):
                note('off the board outline', ref)
            if bp['x0'] < cx < bp['x1'] and bp['y0'] < by < bp['y1']:
                note('over the battery cut-out', ref)
            if (abs(cx - fs['x']) < fs['w'] / 2
                    and fs['y_lo'] < by < fs['y_hi']):
                note('over the FPC slot', ref)
            for bx, bby, bd in P_.BOSS_HOLES:
                if (cx - bx) ** 2 + (by - bby) ** 2 < (bd / 2) ** 2:
                    note('over a mounting hole', ref)
    return bad


def main():
    if not NET:
        sys.exit("usage: gen_pcb.py <netlist.net>")
    comps, nets = parse_netlist(NET)
    srcs = {}
    for c in comps.values():
        if c['fp'] not in srcs:
            srcs[c['fp']] = fp_src(c['fp'])

    place, leftover = place_all(comps, srcs, nets)
    if leftover:
        print(f"  ** {len(leftover)} parts did not fit: {leftover[:14]}")

    # pad -> net number
    netno = {n: i for i, n in enumerate(sorted(nets), 1)}
    padnet = {}
    for n, pins in nets.items():
        for ref, pin in pins:
            padnet[(ref, pin)] = (netno[n], n)

    body = ''
    padpos = []          # (net, abs_x, abs_y, w, h, ref, pad_number), KiCad coords
    bodyrects = []       # (ref, cx, cy, half_w, half_h) from F.CrtYd, KiCad coords
    for ref in sorted(place):
        x, y, rot = place[ref]
        c = comps[ref]
        src = srcs[c['fp']]
        pad1 = fp_pad1(src)
        # Only parts that can be fitted the wrong way round keep a pin-1 mark. On a 0402
        # every body line is short and near pad 1, so the geometric test alone kept a mark
        # on 172 of 176 parts and the clutter came straight back - and nobody orients a
        # resistor. ICs, diodes, transistors, LEDs, connectors and switches do.
        orientable = re.match(r'^(U|IC|J|D|Q|LED|SW|S|P)\d', ref) is not None
        # Take only the drawing content. The .kicad_mod's own header - version, generator, layer,
        # descr, tags, attr - is replaced by the board-level footprint header below; splicing it
        # in raw left two (layer) declarations at different indents.
        body_items = []
        depth, i0, n = 0, None, len(src)
        k = src.index('\n')
        while k < n:
            if src[k] == '(':
                if depth == 0:
                    i0 = k
                depth += 1
            elif src[k] == ')':
                depth -= 1
                if depth == 0 and i0 is not None:
                    item = src[i0:k + 1]
                    tag = re.match(r'\((\w+)', item).group(1)
                    # A footprint's own silkscreen goes - its outline is on F.Fab as well,
                    # and on a board this dense those outlines are most of the clutter.
                    #
                    # EXCEPT the pin-1 mark, which stays. Assembly and incoming inspection
                    # orient a part by the silkscreen dot; without it a polarised part can
                    # be fitted backwards and nobody can see it afterwards. Kept by
                    # geometry: a small mark close to pad 1. An outline is large and a body
                    # line runs the length of the part, so neither qualifies.
                    if '"F.SilkS"' in item or '"B.SilkS"' in item:
                        if not (orientable and is_pin1_mark(item, pad1)):
                            k += 1
                            i0 = None
                            continue
                    if tag not in ('version', 'generator', 'generator_version', 'layer',
                                   'property'):
                        body_items.append(item)
                    i0 = None
                elif depth < 0:
                    break
            k += 1
        def with_net(item):
            m = re.match(r'\(pad "([^"]+)"', item)
            if not m:
                return item
            key = (ref, m.group(1))
            if key not in padnet:
                return item
            no, nm = padnet[key]
            cut = item.rfind('\n\t)')          # the pad's own closing paren, pre-indent
            if cut < 0:
                return item
            return item[:cut] + f'\n\t\t(net {no} "{nm}")' + item[cut:]

        def rotate_pad(item, r):
            """KiCad stores a pad's angle ABSOLUTELY, not relative to its footprint.

            Leaving pad angles at 0 inside a 90-degree footprint rotates each pad's POSITION but
            not its SHAPE, so a row of 1.475 x 0.4 pads at 0.65 pitch overlaps itself. That was
            71 of the board's shorts.
            """
            if not r or not item.startswith('(pad '):
                return item
            def fix(m):
                a = float(m.group(3)) if m.group(3) else 0.0
                return f'(at {m.group(1)} {m.group(2)} {(a + r) % 360:g})'
            return re.sub(r'\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)', fix, item, count=1)

        body_items = [rotate_pad(with_net(it), rot) for it in body_items]
        th = math.radians(-(rot or 0))
        for it in body_items:
            if not it.startswith('(pad '):
                continue
            am = re.search(r'\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?', it)
            nm = re.search(r'\(net \d+ "([^"]+)"\)', it)
            sm = re.search(r'\(size ([\d.]+) ([\d.]+)\)', it)
            if not am:
                continue
            # A pad with NO net still occupies copper. Skipping those made U3's exposed
            # pad invisible to the via keep-out and to the on-copper check, and a ground
            # via landed in the middle of it.
            lx, ly = float(am.group(1)), float(am.group(2))
            # Carry the pad's SIZE, not just where its centre is. A via clearance test that
            # knows only centres put a 3V3 stitching via 0.8 mm from the middle of U1's
            # 5.15 mm thermal pad and called it clear - shorting 3V3 to VN, which is the
            # one net on this board that must never meet ground or a supply.
            pw = float(sm.group(1)) if sm else 0.0
            ph = float(sm.group(2)) if sm else 0.0
            # rotate_pad above has ALREADY rewritten this angle to (a + rot), i.e. the
            # angle on the board. Adding degrees(th) = -rot took it back to the angle in
            # the footprint file, so the swap below was decided in the wrong frame and
            # 66 of 526 pads carried transposed extents - on every part at 90 or 270
            # (S1, S2, S3, SW1, SW2, U2, U3, U4). Those extents feed validate_pads, the
            # via keep-out and the track clearance test: the three checks added to stop a
            # pad over a mounting hole and a via inside a thermal pad.
            prot = float(am.group(3) or 0)
            if round(prot) % 180 == 90:
                pw, ph = ph, pw
            pnm = re.match(r'\(pad "([^"]*)"', it)
            padpos.append((nm.group(1) if nm else '',
                           x + lx * math.cos(th) - ly * math.sin(th),
                           ky(y) + lx * math.sin(th) + ly * math.cos(th),
                           pw, ph, ref, pnm.group(1) if pnm else '?'))
        # The part's COURTYARD, in board coordinates. Silkscreen printed inside a part's
        # body is not silkscreen - it is ink under a switch. The render showed EN under
        # S1's 5.1 x 5.1 body while every check passed, because every check looked at
        # pads and a label beside a pad can still be under the part that owns it.
        cxs, cys = [], []
        for it in body_items:
            if '"F.CrtYd"' not in it:
                continue
            for cm in re.finditer(r'\((?:xy|start|end|center) ([-\d.]+) ([-\d.]+)\)', it):
                lx_, ly_ = float(cm.group(1)), float(cm.group(2))
                cxs.append(x + lx_ * math.cos(th) - ly_ * math.sin(th))
                cys.append(ky(y) + lx_ * math.sin(th) + ly_ * math.cos(th))
        if cxs:
            bodyrects.append((ref, (min(cxs) + max(cxs)) / 2, (min(cys) + max(cys)) / 2,
                              (max(cxs) - min(cxs)) / 2, (max(cys) - min(cys)) / 2))
        inner = '\n' + '\n'.join('\t\t' + it.replace('\n\t', '\n\t\t') for it in body_items) + '\n'
        inner = re.sub(r'\(uuid "[0-9a-f-]{36}"\)', lambda m: f'(uuid "{u()}")', inner)
        # EVERY designator goes to F.Fab, which is where an assembly drawing reads them and
        # where KiCad shows them while you work. None goes on the silkscreen: at 0.6 mm part
        # spacing 176 silk labels cannot coexist, and a board covered in R47/C12 is not
        # easier to work on, only busier. The silkscreen carries what someone at the bench
        # needs with no schematic open - see SILK in placement.py.
        rlayer = 'F.Fab'
        props = (f'\t\t(property "Reference" "{ref}"\n\t\t\t(at 0 -1.6 0)\n\t\t\t(layer "{rlayer}")\n'
                 f'\t\t\t(uuid "{u()}")\n\t\t\t(effects (font (size 1 1) (thickness 0.15)))\n\t\t)\n'
                 f'\t\t(property "Value" "{c["val"]}"\n\t\t\t(at 0 1.6 0)\n\t\t\t(layer "F.Fab")\n'
                 f'\t\t\t(hide yes)\n\t\t\t(uuid "{u()}")\n'
                 f'\t\t\t(effects (font (size 1 1) (thickness 0.15)))\n\t\t)\n')
        inner = props + inner
        body += (f'\t(footprint "{c["fp"]}"\n\t\t(layer "F.Cu")\n\t\t(uuid "{u()}")\n'
                 f'\t\t(at {x:g} {ky(y):g}{" " + str(rot) if rot else ""})\n'
                 f'\t\t(path "/{c["path"]}")\n' + inner + '\t)\n')

    bad = validate_pads(padpos)
    if bad:
        for where, refs in sorted(bad.items()):
            print(f"  !! {len(refs)} part(s) have a pad {where}: "
                  f"{', '.join(sorted(refs))}")
        sys.exit('  these parts cannot be assembled - fix the placement before routing')
    print("  all pads are on copper: on the board, clear of the cut-out, the FPC slot "
          "and the mounting holes")

    # ---- vias ------------------------------------------------------------------
    # Pads on a plane net need a path down to the plane, and the pours need stitching together.
    # GND pads already meet the F.Cu pour directly, so only 3V3 needs a via each.
    VIA_D, VIA_DRILL = 0.6, 0.3           # house rules: via 0.6 min, drill 0.3 min
    taken = [(px, py) for _, px, py, _w, _h, _r, _n in padpos]
    # Pad rectangles, so a via can be kept OUT of a pad rather than merely away from its
    # centre. Half-extents plus the via radius and a clearance.
    # 0.25 mm left a via 0.5 mm from an exposed pad's edge: enough for the copper
    # clearance rule and not enough for the solder mask, which bridged. Give it room.
    VIA_KEEPOUT = 0.6
    padrects = [(px, py, pw / 2 + VIA_D / 2 + VIA_KEEPOUT, ph / 2 + VIA_D / 2 + VIA_KEEPOUT)
                for _n, px, py, pw, ph, _r, _nu in padpos if pw and ph]

    poly_edge = outline_poly()
    EDGE_CL = 0.5 + VIA_D / 2      # house rule: copper to board edge >= 0.5 mm

    def edge_ok(cx, cy, cl):
        """True if a round feature needing `cl` clearance at (cx, cy) clears EVERY edge.

        Every edge means all four: the outline, the boss holes, the FPC slot and the
        battery pocket. The pocket is a real Edge.Cuts cut-out - outline() draws it - and
        it was missing from this test. Nothing noticed, because the only vias that went
        near it were GND stitching, and that loop skips the pocket by its own separate
        rule. The moment 3V3 vias were actually placed, four landed 0.25 mm from the
        pocket wall against a 0.5 mm rule.
        """
        # Test the feature's whole circle, not its centre: the stitching grid knew only
        # centres, so vias landed over the chamfers and inside the mounting holes.
        d45 = cl * 0.7071
        for ex, ey in ((cl, 0), (-cl, 0), (0, cl), (0, -cl),
                       (d45, d45), (-d45, d45), (d45, -d45), (-d45, -d45)):
            if not point_in(poly_edge, cx + ex, cy + ey):
                return False
        cby = P_.BOARD_H - cy
        for bx, bby, bd in P_.BOSS_HOLES:
            if (cx - bx) ** 2 + (cby - bby) ** 2 < (bd / 2 + cl) ** 2:
                return False
        fs = P_.FPC_SLOT
        if (abs(cx - fs['x']) < fs['w'] / 2 + cl
                and fs['y_lo'] - cl < cby < fs['y_hi'] + cl):
            return False
        bpk = P_.BATTERY_POCKET
        if (bpk['x0'] - cl < cx < bpk['x1'] + cl
                and bpk['y0'] - cl < cby < bpk['y1'] + cl):
            return False
        return True

    def clear(vx, vy, r=0.8):
        if any(abs(vx - px) < hw and abs(vy - py) < hh for px, py, hw, hh in padrects):
            return False
        if not edge_ok(vx, vy, EDGE_CL):
            return False
        return all((vx - px) ** 2 + (vy - py) ** 2 > r * r for px, py in taken)

    def via(vx, vy, net):
        return (f'\t(via\n\t\t(at {vx:g} {vy:g})\n\t\t(size {VIA_D})\n'
                f'\t\t(drill {VIA_DRILL})\n\t\t(layers "F.Cu" "B.Cu")\n'
                f'\t\t(net {netno[net]})\n\t\t(uuid "{u()}")\n\t)\n')

    TRACK_W = 0.25

    def seg(x1, y1, x2, y2, net, layer='F.Cu'):
        return (f'\t(segment\n\t\t(start {x1:g} {y1:g})\n\t\t(end {x2:g} {y2:g})\n'
                f'\t\t(width {TRACK_W})\n\t\t(layer "{layer}")\n'
                f'\t\t(net {netno[net]})\n\t\t(uuid "{u()}")\n\t)\n')

    TRACK_CL = TRACK_W / 2 + 0.2          # half the track, plus clearance
    TRACK_EDGE_CL = 0.5 + TRACK_W / 2     # house rule: copper to board edge >= 0.5 mm

    def seg_edge_ok(x1, y1, x2, y2):
        """True if the whole segment clears every board edge.

        No track was ever tested against an edge. Pads are validated and vias are, so a
        segment between two legal endpoints looked safe - until a 3V3 stub ran 0.425 mm
        along the battery pocket wall.
        """
        L = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
        steps = max(2, int(L / 0.15) + 1)
        for k in range(steps + 1):
            t = k / steps
            if not edge_ok(x1 + t * (x2 - x1), y1 + t * (y2 - y1), TRACK_EDGE_CL):
                return False
        return True

    def crosses_pad(x1, y1, x2, y2, net):
        """True if the straight line passes within 0.6 mm of a pad on a different net.

        0.4 mm cleared the copper rule on paper and not in practice: a 0.25 mm track at
        0.4 mm from a pad centre leaves well under the 0.127 mm the rules ask for once both
        half-widths are counted.
        """
        # Against the pad RECTANGLE, not its centre. A centre test cannot know that JP1's
        # pad is 1.5 mm wide, so a VBUS track ran along its edge and DRC called it. Sample
        # the segment: these are at most MAXLEN long, so the cost is nothing.
        dx, dy = x2 - x1, y2 - y1
        L = (dx * dx + dy * dy) ** 0.5
        if L == 0:
            return False
        steps = max(2, int(L / 0.15) + 1)
        for onet, px, py, pw, ph, _r, _nu in padpos:
            if onet == net or not (pw and ph):
                continue
            hw, hh = pw / 2 + TRACK_CL, ph / 2 + TRACK_CL
            for k in range(steps + 1):
                t = k / steps
                cx, cy = x1 + t * dx, y1 + t * dy
                if abs(cx - px) < hw and abs(cy - py) < hh:
                    return True
        return False

    placed_tracks = []        # (x1,y1,x2,y2) already laid on F.Cu
    vias, tracks, nvia = '', '', 0
    # clear() rejects a candidate inside ANY pad's keep-out - including the keep-out of
    # the pad this stub belongs to, whose half-extent is pad_half + 0.3 + 0.6 = at least
    # 0.9 mm. The six offsets here used to reach 0.8 mm, so every candidate was inside
    # the via's own pad, the loop placed nothing on every iteration, and the board went
    # out with 25 pads on 3V3, zero 3V3 vias and no path to the In2 plane at all - under
    # a line that printed how many vias had been placed. Step out past THIS pad's own
    # keep-out and grow from there.
    n3v3 = sum(1 for net, *_ in padpos if net == '3V3')
    n3v3_via = 0
    n3v3_bad = []
    for net, px, py, pw, ph, pref, pnum in padpos:
        if net != '3V3':
            continue
        rx = pw / 2 + VIA_D / 2 + VIA_KEEPOUT + 0.05
        ry = ph / 2 + VIA_D / 2 + VIA_KEEPOUT + 0.05
        # A ring of 16 directions, grown in steps. An ellipse through (rx, ry) is the
        # boundary of this pad's own keep-out, so every candidate starts just outside it.
        # 16 directions, grown in steps. The keep-out is a RECTANGLE, so scale each
        # direction by 1/max(|cos|,|sin|) to land on its boundary - an ellipse through
        # (rx, ry) puts every diagonal candidate back inside the pad.
        cands = []
        for g in (1.0, 1.3, 1.6, 2.0, 2.5, 3.0):
            for k in range(16):
                a = math.pi * k / 8
                ca, sa = math.cos(a), math.sin(a)
                m = max(abs(ca), abs(sa))
                cands.append((ca / m * rx * g, sa / m * ry * g))
        for dx, dy in cands:
            # The stub is longer now, so it can cross a neighbour. Check it.
            if (clear(px + dx, py + dy)
                    and not crosses_pad(px, py, px + dx, py + dy, net)
                    and seg_edge_ok(px, py, px + dx, py + dy)):
                vias += via(px + dx, py + dy, net)
                # a via beside a pad is not connected to it - it needs the stub
                tracks += seg(px, py, px + dx, py + dy, net)
                placed_tracks.append((px, py, px + dx, py + dy))
                taken.append((px + dx, py + dy))
                nvia += 1
                n3v3_via += 1
                break
        else:
            n3v3_bad.append((pref, pnum, px, py))

    bp = P_.BATTERY_POCKET
    gx = -P_.BOARD_W / 2 + 5
    while gx < P_.BOARD_W / 2 - 5:
        gy = 5.0
        while gy < P_.BOARD_H - 5:
            in_pocket = bp['x0'] - 1 < gx < bp['x1'] + 1 and bp['y0'] - 1 < gy < bp['y1'] + 1
            if not in_pocket and clear(gx, ky(gy), 1.3):
                vias += via(gx, ky(gy), 'GND')
                taken.append((gx, ky(gy)))
                nvia += 1
            gy += 6.0
        gx += 6.0
    print(f"  {nvia} vias: {n3v3_via}/{n3v3} 3V3 pads down to the In2 plane, "
          f"plus {nvia - n3v3_via} GND stitching")
    # Say it instead of printing a total that hides it. A supply pad with no via to its
    # plane is an open circuit, and the first version of this loop placed none at all while
    # printing a cheerful count. The guard is a BUDGET rather than a list of refs: which
    # 0603 lands in a tight spot changes whenever the packer runs, but the count collapsing
    # is always a fault.
    byhand = getattr(P_, 'VIA_BY_HAND', {})
    budget = getattr(P_, 'VIA_BY_HAND_BUDGET', 0)
    for ref_, num_, px_, py_ in n3v3_bad:
        why = byhand.get((ref_, num_), 'congestion - fan out into open copper, then via')
        print(f'  {ref_} pad {num_} takes its 3V3 via by hand: {why}')
    if len(n3v3_bad) > budget:
        sys.exit(f"{len(n3v3_bad)} of {n3v3} 3V3 pads have no via down to the In2 plane, "
                 f"against a budget of {budget} in placement.VIA_BY_HAND_BUDGET. That is "
                 f"not congestion any more - check the via search before raising it.")

    # ---- short direct routes ----------------------------------------------------
    # Only pairs that are already close and have nothing between them. Deliberately timid: a
    # greedy router let loose on the TPS65185 switching nodes, the +/-22 V rails or anything
    # near the antenna would produce copper that passes DRC and fails at EVT. Those are named
    # below and left for interactive routing.
    HAND_ROUTE = {'VGG', 'VEE', 'VPOS', 'VNEG', 'VCOM', 'n_VB', 'n_VN', 'n_VB_SW', 'n_VN_SW',
                  'n_VDDH_D', 'n_VDDH_DRV', 'n_VDDH_C', 'n_VEE_D', 'n_VEE_DRV', 'n_VEE_C',
                  'VGG_PANEL', 'VEE_PANEL', 'VPOS_PANEL', 'VNEG_PANEL', 'VCOM_PANEL'}
    # Measured, not guessed. Routes / unconnected / copper violations:
    #   0 mm ->  2 / 259 / 108      3 mm -> 27 / 235 / 105      (no violations added)
    #   5 mm -> 42 / 220 / 123      10 mm -> 63 / 198 / 150     (shorts 7 -> 18)
    # Past 3 mm this router starts making the board worse. It stops there.
    MAXLEN = 3.0

    # Netless pads (an unconnected exposed pad, say) are real copper and belong in the
    # keep-out tests above, but they have nothing to route to.
    bynet = {}
    for net, px, py, *_ in padpos:
        if net:
            bynet.setdefault(net, []).append((px, py))

    def seg_hits(x1, y1, x2, y2):
        """True if this segment crosses or runs too close to one already laid down."""
        def ccw(ax, ay, bx, by, cx_, cy_):
            return (cy_ - ay) * (bx - ax) > (by - ay) * (cx_ - ax)
        for a1, b1, a2, b2 in placed_tracks:
            if (ccw(x1, y1, a1, b1, a2, b2) != ccw(x2, y2, a1, b1, a2, b2) and
                    ccw(x1, y1, x2, y2, a1, b1) != ccw(x1, y1, x2, y2, a2, b2)):
                return True
        return False

    nrt = 0
    for net, pts_ in bynet.items():
        # KiCad writes a sheet-local net as /03-epd/n_VB, so `net in HAND_ROUTE` was
        # never true for any of the ten n_* entries and the router laid copper on the
        # TPS65185 switching nodes anyway - n_VB, n_VN, n_VDDH_D and n_VDDH_C all carried
        # auto-routed segments. Normalise the way verify_netlist.py already does.
        if net in ('GND', '3V3') or net.split('/')[-1] in HAND_ROUTE or len(pts_) < 2:
            continue
        # connect each pad to its nearest unconnected neighbour, shortest first
        pairs = []
        for i in range(len(pts_)):
            for j in range(i + 1, len(pts_)):
                d = ((pts_[i][0] - pts_[j][0]) ** 2 + (pts_[i][1] - pts_[j][1]) ** 2) ** 0.5
                if d <= MAXLEN:
                    pairs.append((d, i, j))
        pairs.sort()
        joined = {}

        def find(k):
            while joined.get(k, k) != k:
                k = joined[k]
            return k

        for d, i, j in pairs:
            ri, rj = find(i), find(j)
            if ri == rj:
                continue
            x1, y1 = pts_[i]
            x2, y2 = pts_[j]
            if (crosses_pad(x1, y1, x2, y2, net) or seg_hits(x1, y1, x2, y2)
                    or not seg_edge_ok(x1, y1, x2, y2)):
                continue
            tracks += seg(x1, y1, x2, y2, net)
            placed_tracks.append((x1, y1, x2, y2))
            joined[ri] = rj
            nrt += 1
    print(f"  {nrt} short direct routes; {len(HAND_ROUTE)} nets left for hand routing")

    netblk = '\t(net 0 "")\n' + ''.join(f'\t(net {i} "{n}")\n' for n, i in sorted(netno.items(), key=lambda kv: kv[1]))

    out = (f'(kicad_pcb\n\t(version 20260206)\n\t(generator "karti_gen_pcb")\n'
           f'\t(generator_version "10.0")\n'
           f'\t(general\n\t\t(thickness {P.THICKNESS})\n\t\t(legacy_teardrops no)\n\t)\n'
           f'\t(paper "A3")\n'
           # Same title block as the schematic, from the same place: a reader comparing the
           # two should not have to work out whether they are the same revision.
           + branding.title_block(f'{branding.brand()["product"]} - board', 1, 1,
                                  'hardware/design/placement.py')
           +
           f'\t(layers\n\t\t(0 "F.Cu" signal)\n\t\t(1 "In1.Cu" signal "GND")\n'
           f'\t\t(2 "In2.Cu" signal "PWR")\n\t\t(31 "B.Cu" signal)\n'
           f'\t\t(32 "B.Adhes" user "B.Adhesive")\n\t\t(33 "F.Adhes" user "F.Adhesive")\n'
           f'\t\t(34 "B.Paste" user)\n\t\t(35 "F.Paste" user)\n'
           f'\t\t(36 "B.SilkS" user "B.Silkscreen")\n\t\t(37 "F.SilkS" user "F.Silkscreen")\n'
           f'\t\t(38 "B.Mask" user)\n\t\t(39 "F.Mask" user)\n'
           f'\t\t(40 "Dwgs.User" user "User.Drawings")\n\t\t(41 "Cmts.User" user "User.Comments")\n'
           f'\t\t(42 "Eco1.User" user "User.Eco1")\n\t\t(43 "Eco2.User" user "User.Eco2")\n'
           f'\t\t(44 "Edge.Cuts" user)\n\t\t(45 "Margin" user)\n'
           f'\t\t(46 "B.CrtYd" user "B.Courtyard")\n\t\t(47 "F.CrtYd" user "F.Courtyard")\n'
           f'\t\t(48 "B.Fab" user)\n\t\t(49 "F.Fab" user)\n\t)\n'
           f'\t(setup\n{STACKUP}\t\t(pad_to_mask_clearance 0.0508)\n\t)\n'
           f'{netblk}{body}{vias}{tracks}{outline()}{annotations()}{silkscreen(padrects, bodyrects, poly_edge)}{zones(netno)})\n')
    open(os.path.join(ROOT, 'hardware/EPD-Magnet.kicad_pcb'), 'w').write(out)
    print(f"  placed {len(place)} footprints, {len(netno)} nets")
    # A part the packer could not fit used to vanish with nothing but a smaller number in
    # that line - 171 of 176 on one run, and the only hint was the count. A board missing
    # five parts is not a board.
    missing = sorted(set(comps) - set(place))
    if missing:
        sys.exit(f"  !! {len(missing)} part(s) could not be placed and are NOT on the "
                 f"board: {', '.join(missing)}")
    print(f"  board {P.BOARD_W} x {P.BOARD_H} x {P.THICKNESS} mm, 4 layers")


if __name__ == '__main__':
    main()
