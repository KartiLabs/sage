"""Do any two parts of the enclosure share space, does any stick out, and does the back plate latch?

    python3 -I tools/check_overlaps.py [file.3mf]

Reads every body in the print-ready 3MF, which is the whole assembly. The write-up said "0 real
overlaps" for weeks while the steel plate ran through the battery, so this is measured now.

How: drop a line through every part on a 0.2 mm grid, front to back, and compare where each part
starts and stops. No CAD program and nothing to install. It sees overlaps deeper than 0.05 mm and
bigger than 0.2 mm3; anything thinner than the grid across the frame can slip past it.
"""
import os
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = os.path.join(ROOT, 'mechanical/export/karti-frame-enclosure-PRINT.3mf')
GRID, X0, Y0 = 0.2, -40.0371, -20.0413      # odd offsets, so no line runs along an edge
MIN_DEPTH, MIN_VOL = 0.05, 0.2
PULL, HOOKS = 0.3, 6                         # pull the back plate this far: six hooks must catch
NS = '{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}'
UNIT = {'centimeter': 10.0, 'millimeter': 1.0, 'meter': 1000.0, 'inch': 25.4}


def bodies(path):
    root = ET.fromstring(zipfile.ZipFile(path).read('3D/3dmodel.model'))
    k = UNIT[root.get('unit', 'millimeter')]
    objs = {}
    for o in root.iter(NS + 'object'):
        v = [tuple(k * float(p.get(a)) for a in 'xyz') for p in o.iter(NS + 'vertex')]
        objs[o.get('id')] = (v, [tuple(int(t.get(a)) for a in ('v1', 'v2', 'v3'))
                                 for t in o.iter(NS + 'triangle')])
    out = []
    for it in root.iter(NS + 'item'):
        v, tri = objs[it.get('objectid')]
        m = it.get('transform')
        if m:
            m = [float(x) for x in m.split()]
            v = [tuple(p[0] * m[c] + p[1] * m[3 + c] + p[2] * m[6 + c] + k * m[9 + c] for c in range(3))
                 for p in v]
        out.append((v, tri))
    return out


def name(v):
    """The 3MF calls every body 'Body1', so go by where it is and how big it is."""
    lo, hi = [min(p[i] for p in v) for i in range(3)], [max(p[i] for p in v) for i in range(3)]
    w, h, d = (hi[i] - lo[i] for i in range(3))
    for n, ok in (
            ('gasket', w > 69 and h > 121 and d < 1),
            ('front shell', w > 69.5 and h > 121 and hi[2] > -0.5),
            ('back plate', w > 69.5 and h > 121),
            ('foot', d > 40),
            ('board', w > 64 and h > 117),
            ('display', w > 62 and h > 115),
            ('lens', w > 62 and h > 107),
            ('foam pad', w > 60 and h > 113),
            ('steel plate', w > 61 and h > 87),
            ('battery', 39 < w < 41 and h > 59),
            ('magnet', 9.5 < w < 10.5 and 9.5 < h < 10.5),
            ('button strip', w < 3 and h > 40),
            ('light pipe', w < 3 and h < 3),
            ('display ribbon', h > 99 or 14 < h < 16),
            ('foam block', True)):
        if ok:
            return n
    return 'part'


def columns(v, tri):
    """{(column, row): [(back, front), ...]} - the spans of solid along each line."""
    hits = defaultdict(list)
    for ia, ib, ic in tri:
        a, b, c = v[ia], v[ib], v[ic]
        det = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(det) < 1e-9:
            continue                          # edge-on
        sx, sy = sorted((a[0], b[0], c[0])), sorted((a[1], b[1], c[1]))
        for j in range(int((sy[0] - Y0) // GRID) + 1, int((sy[2] - Y0) // GRID) + 1):
            y = Y0 + j * GRID
            # where this row enters and leaves the triangle
            xs = []
            for p, q in ((a, b), (b, c), (c, a)):
                if (p[1] > y) != (q[1] > y):
                    xs.append(p[0] + (y - p[1]) / (q[1] - p[1]) * (q[0] - p[0]))
            if len(xs) != 2:
                continue
            for i in range(int((min(xs) - X0) // GRID) + 1, int((max(xs) - X0) // GRID) + 1):
                x = X0 + i * GRID
                s = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / det
                t = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / det
                hits[i, j].append(a[2] + s * (b[2] - a[2]) + t * (c[2] - a[2]))
    out = {}
    for key, z in hits.items():
        z.sort()
        if len(z) % 2:
            raise ValueError(f'a part is not watertight at {key}')
        out[key] = list(zip(z[::2], z[1::2]))
    return out


def shared(p, q, shift=0.0):
    """Volume where two parts overlap, and the columns it happens in. shift moves q along z."""
    vol, where = 0.0, []
    if len(q) < len(p):
        p, q, shift = q, p, -shift
    for key, spans in p.items():
        for a0, a1 in spans:
            for b0, b1 in q.get(key, ()):
                d = min(a1, b1 + shift) - max(a0, b0 + shift)
                if d > MIN_DEPTH:
                    vol += d * GRID * GRID
                    where.append(key)
    return vol, where


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else FILE
    parts = [(name(v), columns(v, t)) for v, t in bodies(path)]
    fails = []
    for i, (n, p) in enumerate(parts):
        for m, q in parts[:i]:
            vol, where = shared(p, q)
            if vol > MIN_VOL:
                x = [X0 + GRID * k[0] for k in where]
                y = [Y0 + GRID * k[1] for k in where]
                fails.append(f'{m} and {n} overlap by {vol:.1f} mm3, '
                             f'x {min(x):.0f} to {max(x):.0f}, y {min(y):.0f} to {max(y):.0f}')
    named = dict(parts)
    # Seen from the front, everything but the foot and the buttons must sit inside the case. The
    # gasket's square corners stuck out of the round ones, and a part in thin air overlaps nothing.
    case = set(named.get('front shell', ())) | set(named.get('back plate', ()))
    rows = defaultdict(list)
    for i, j in case:
        rows[j].append(i)
    rows = {j: (min(r), max(r)) for j, r in rows.items()}
    for n, p in parts:
        if n in ('foot', 'button strip'):
            continue
        out = [k for k in p if k[1] not in rows or not rows[k[1]][0] <= k[0] <= rows[k[1]][1]]
        if len(out) * GRID * GRID > 0.1:
            fails.append(f'{n} sticks out of the case by {len(out) * GRID * GRID:.1f} mm2 seen from the front')
    if 'front shell' not in named or 'back plate' not in named:
        fails.append('no front shell or back plate found, so nothing was checked')
    else:
        _, where = shared(named['front shell'], named['back plate'], -PULL)
        groups = []                           # columns within 1 mm of each other are one hook
        for k in sorted(set(where)):
            near = [g for g in groups if any(abs(k[0] - c[0]) < 5 and abs(k[1] - c[1]) < 5 for c in g)]
            merged = [k] + [c for g in near for c in g]
            groups = [g for g in groups if g not in near] + [merged]
        if len(groups) != HOOKS:
            fails.append(f'{len(groups)} of {HOOKS} snaps hold when the back plate is pulled {PULL} mm')
    print(f'{len(parts)} parts, {len(parts) * (len(parts) - 1) // 2} pairs')
    for f in fails:
        print('  FAIL', f)
    if not fails:
        print(f'no overlaps, nothing sticks out, and all {HOOKS} snaps hold')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
