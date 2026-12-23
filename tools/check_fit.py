"""Check the placement against the enclosure, without opening Fusion.

`docs/architecture/pcb-constraints.md` is the agreement between the two tracks. Most of it
is geometry the board file already knows, so it can be checked here on every change rather
than once, by eye, in a CAD session:

  1. Nothing taller than the magnet pocket intrusion may sit under a magnet. The pockets
     come 2.0 mm into the cavity and a 3.5 mm button under one does not fit - and neither
     the board nor the enclosure model will tell you, because the magnet is in the other
     file.
  2. Nothing metallic in the antenna keep-out.
  3. The parts the enclosure has openings for must be where the enclosure expects them.
  4. The side controls must line up with the openings actually cut in the enclosure STEP,
     with the board turned over the way it is assembled. The table in 3 is in board
     coordinates and cannot see that: for three weeks the openings were on the wrong side
     of the product and this file said the placement agreed.

Heights are the part's real body height in millimetres. Anything not listed is treated as a
passive under 1.0 mm, which is true of every 0402/0603 on this board; a part that is not and
is not listed is the gap this file cannot see, so add it when you add the part.

    python3 -I tools/check_fit.py
"""
import importlib.util
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Body height above the board, mm. From the datasheets named in hardware/design/*.py.
HEIGHT = {
    'IC1': 3.2,     # ESP32-S3-WROOM-1 module
    'J1': 1.2,      # AXE544127 socket
    'J2': 8.5,      # 1x04 pin header, through-hole
    'J3': 4.5,      # USB-C receptacle, horizontal
    # Measured off the manufacturer drawings, 2026-12-02. These were all 3.5, which was
    # a guess and matched no datasheet: TL3342 is 1.54 and KMS2xxGP is 1.42.
    'S1': 1.54, 'S2': 1.54,        # TL3342, TOP-actuated - EN/BOOT, no enclosure opening
    'SW1': 1.42, 'SW2': 1.42,      # C&K KMS2xxGP, side-actuated, under the 2.0 mm pocket
    'S3': 3.0,      # JS102011SAQN slide switch
    'P1': 0.1,      # battery solder pads
    'L1': 1.8, 'L2': 1.8,                               # WE-LQS 4018
    'U1': 1.0, 'U2': 1.2, 'U3': 0.8, 'U4': 1.2,
    'LED1': 1.1, 'LED2': 1.1,
    'C6': 1.45, 'C36': 1.45, 'C41': 1.45,               # 0805 bulk
}
DEFAULT_HEIGHT = 1.0

# Fitted for bring-up and DNP in production. The enclosure has no opening for them and a
# production board never carries them, so their height under a magnet is a note rather than
# a failure - but an EVT board with them fitted must not be closed into the enclosure.
EVT_ONLY = {'S1', 'S2', 'J2'}

# How far a part reaches from its centre, mm. Only the ones big enough to matter.
HALF_SPAN = {
    'IC1': 12.8, 'J1': 6.2, 'J2': 5.6, 'J3': 4.5, 'P1': 5.5,
    'S1': 4.25, 'S2': 4.25,        # TL3342 courtyard 8.5 x 6.0
    'SW1': 2.75, 'SW2': 2.75,      # KMS2xxGP courtyard 5.5 x 4.35
    'S3': 5.0,
    'L1': 2.0, 'L2': 2.0,
}


def load(path, name):
    """Execute the table directly. Never import it.

    spec_from_file_location consults __pycache__, and this directory has already served a
    stale .pyc for a module whose source was gone. Every sibling tool loads design tables
    this way for that reason; this one did not.
    """
    import types
    m = types.ModuleType(name)
    m.__file__ = path
    exec(compile(open(path).read(), path, 'exec'), m.__dict__)
    return m


STEP = 'mechanical/export/karti-frame-enclosure-assembly.step'


def side_openings(path):
    """{'left': [(y0, y1), ...], 'right': [...]} - what is cut in each side wall, in mm.

    Read from the real vertices on the two outer side faces, X +/-35, as seen from the
    front. The side walls are otherwise the same left and right, so a height with a vertex
    on one side and none on the other is the edge of an opening.
    """
    s = open(path).read()
    pts = {n: tuple(float(v) for v in xyz.split(',')) for n, xyz in
           re.findall(r"(#\d+)=CARTESIAN_POINT\('',\(([^()]*)\)\)", s)}
    verts = [pts[n] for n in re.findall(r"=VERTEX_POINT\('',(#\d+)\)", s) if n in pts]
    # Fusion writes this file in centimetres: the shell's side faces are at x +/-3.5
    ys = {side: {round(10 * v[1], 2) for v in verts if abs(v[0] - sx) < 1e-4}
          for side, sx in (('left', -3.5), ('right', 3.5))}
    out = {}
    for side, other in (('left', 'right'), ('right', 'left')):
        e = sorted(ys[side] - ys[other])
        if len(e) % 2:
            raise ValueError(f'odd number of opening edges on the {side} wall: {e}')
        out[side] = list(zip(e[::2], e[1::2]))
    return out


def gap_behind_display(path):
    """Room between the display and the board, in mm: the thickness of the foam pad that fills it.

    The pad is the only body with edges at x +/-30.5.
    """
    s = open(path).read()
    pts = {n: tuple(float(v) for v in xyz.split(',')) for n, xyz in
           re.findall(r"(#\d+)=CARTESIAN_POINT\('',\(([^()]*)\)\)", s)}
    # corners only: the file also holds construction points that are not on any part
    z = [pts[n][2] for n in re.findall(r"=VERTEX_POINT\('',(#\d+)\)", s)
         if n in pts and abs(abs(pts[n][0]) - 3.05) < 1e-6]
    return round(10 * (max(z) - min(z)), 2)


def board_placements():
    """Every part's position on the actual board, in BOARD coordinates.

    The board is what gets made, so it is what gets checked - the FIXED table says where
    the deliberate parts go, and says nothing about the 140 the packer placed.
    """
    import re
    s = open(os.path.join(ROOT, 'hardware/EPD-Magnet.kicad_pcb')).read()
    out, i = {}, 0
    while True:
        i = s.find('\t(footprint ', i)
        if i < 0:
            return out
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
        blk = s[i:j]
        a = re.search(r'\n\t\t\(at ([-\d.]+) ([-\d.]+)', blk)
        r = re.search(r'\(property "Reference" "([^"]+)"', blk)
        if a and r:
            out[r.group(1)] = (float(a.group(1)), 118.0 - float(a.group(2)))
        i = j


def main():
    P = load(os.path.join(ROOT, 'hardware/design/placement.py'), 'placement')
    fails, notes, ok_under = [], [], []

    # 0. a magnet may not sit over the battery cell. The pocket intrudes 2.0 mm into a
    #    cavity where a 4.0 mm pouch sits, so a magnet over the cell crushes it. This check
    #    exists because moving the columns inward to clear SW2 looked right, passed every
    #    other test, and would have put six pockets 4 mm over the cell.
    bp = P.BATTERY_POCKET
    CELL_MARGIN = 1.0                      # the 42 x 62 pocket holds a 40 x 60 cell
    cx0, cx1 = bp['x0'] + CELL_MARGIN, bp['x1'] - CELL_MARGIN
    cy0, cy1 = bp['y0'] + CELL_MARGIN, bp['y1'] - CELL_MARGIN
    for mx, my in P.MAGNETS:
        # BOTH axes are extent tests. This used to gate on `bp['y0'] < my < bp['y1']` -
        # the magnet's centre point, with no radius - so a magnet whose centre sat just
        # outside the pocket while its disc reached well into the cell was skipped
        # entirely and the file printed that the placement agreed with the constraints.
        # A magnet at (0, 92) covers the cell by 2.5 mm and passed.
        overx = min(mx + P.MAGNET_R, cx1) - max(mx - P.MAGNET_R, cx0)
        overy = min(my + P.MAGNET_R, cy1) - max(my - P.MAGNET_R, cy0)
        if overx > 0 and overy > 0:
            fails.append(f'the magnet at ({mx:g}, {my:g}) reaches over the battery cell by '
                         f'{overx:.1f} mm in x and {overy:.1f} mm in y - the pocket leaves '
                         f'{P.MAGNET_MAX_HEIGHT} mm and the cell is 4.0 mm thick')

    # 1. magnet pockets - over EVERY part on the board, not just the fixed ones. The
    #    inductors are packed, and an inductor under an N52 magnet is the failure the
    #    constraints document calls out by name: the core biases, the flux swing collapses
    #    and the panel rails go with it.
    placements = board_placements()
    if not placements:
        # The parser reads the .kicad_pcb with literal tabs and a fixed property order.
        # If KiCad ever rewrites the file this returns {}, every loop below iterates
        # nothing, and the file would print that the placement agrees with the document
        # having examined no parts at all.
        print('** could not read any footprint out of hardware/EPD-Magnet.kicad_pcb - '
              'the board parser is broken, so NOTHING below was checked')
        return 1
    ferrite = []
    for ref, (x, y) in placements.items():
        h = HEIGHT.get(ref, DEFAULT_HEIGHT)
        half = HALF_SPAN.get(ref, 1.0)     # how far the part reaches from its centre
        # `ref[1:2].isdigit()` is False for 'FB1' (it is 'B'), so no ferrite bead was ever
        # checked even though FB is named here. Match the prefix properly, and measure
        # edge to edge like the height test below rather than centre-in-circle: an
        # inductor 6.0 mm from a magnet centre is still 4 mm under the pocket.
        if re.match(r'^(L|FB)\d', ref):
            ferrite.append(ref)
            for mx, my in P.MAGNETS:
                if (x - mx) ** 2 + (y - my) ** 2 <= (P.MAGNET_R + half) ** 2:
                    fails.append(
                        f'{ref} is a ferrite-cored part under the magnet at '
                        f'({mx:g}, {my:g}) - N52 biases the core and the rails collapse')
        for mx, my in P.MAGNETS:
            # Edge to edge, not centre in circle. A button whose centre is 6 mm from a
            # magnet still has its body under the pocket.
            if (x - mx) ** 2 + (y - my) ** 2 <= (P.MAGNET_R + half) ** 2:
                if h > P.MAGNET_MAX_HEIGHT and ref in EVT_ONLY:
                    notes.append(
                        f'{ref} is under the magnet at ({mx:g}, {my:g}) at {h} mm against '
                        f'{P.MAGNET_MAX_HEIGHT} mm - EVT-only and DNP in production, so do '
                        f'not close an EVT board into the enclosure with it fitted')
                elif h > P.MAGNET_MAX_HEIGHT:
                    fails.append(
                        f'{ref} is under the magnet at ({mx:g}, {my:g}) and is {h} mm tall - '
                        f'the pocket leaves {P.MAGNET_MAX_HEIGHT} mm')
                else:
                    ok_under.append(ref)

    # 2. antenna keep-out: nothing metallic, and nothing routed under it
    a = P.ANTENNA_KEEPOUT
    for ref, (x, y, _rot) in P.FIXED.items():
        if ref == 'IC1':
            continue                      # the module IS the antenna
        if a['x0'] <= x <= a['x1'] and a['y0'] <= y <= a['y1']:
            fails.append(f'{ref} sits in the antenna keep-out '
                         f'(x {a["x0"]}..{a["x1"]}, y {a["y0"]}..{a["y1"]})')

    # 3b. edge-mounted parts have to REACH. A footprint does not carry an actuation axis -
    #     SW_SPST_TL3342's F.Fab is symmetric in both axes - so a switch aimed at the middle
    #     of the board is in the right place, at the right height, and cannot be operated.
    #     That is what shipped: the ship switch pointed inward and stopped 9.75 mm short of
    #     the edge, and the USB-C mouth sat 0.5 mm inside the outline. Nothing said a word.
    import math
    W2 = P.BOARD_W / 2
    for ref, spec in getattr(P, 'EDGE_MOUNT', {}).items():
        if ref not in P.FIXED:
            fails.append(f'{ref} is in EDGE_MOUNT but has no fixed position')
            continue
        px, py, rot = P.FIXED[ref]
        lx, ly = spec['face']
        th = math.radians(-(rot or 0))
        fx = px + lx * math.cos(th) - ly * math.sin(th)
        fy = py - (lx * math.sin(th) + ly * math.cos(th))
        reach = {'right': fx - W2, 'left': -W2 - fx,
                 'bottom': -fy, 'top': fy - P.BOARD_H}[spec['edge']]
        lo, hi = spec['reach']
        gap = P.ENCLOSURE['gap_x'] if spec['edge'] in ('left', 'right') \
            else P.ENCLOSURE['gap_y']
        if reach < lo:
            fails.append(
                f'{ref} does not reach its opening: its {spec["edge"]}-edge face lands '
                f'{reach:+.2f} mm past the board edge, and it must be at least {lo} mm. '
                f'{spec["why"]}')
        elif reach > hi:
            fails.append(
                f'{ref} overshoots: its face lands {reach:+.2f} mm past the board edge '
                f'against a {hi} mm limit (the enclosure\'s outer surface is at '
                f'{gap} mm). {spec["why"]}')
        else:
            print(f'  {ref}: {spec["edge"]} edge, face {reach:+.2f} mm past the outline, '
                  f'{gap - reach:.2f} mm behind the enclosure face')

    # 3. the openings the enclosure is cut for
    want = {
        'J3': ('bottom edge, centred', lambda x, y: abs(x) < 1.0 and y < 8.0),
        # board coordinates: the board's right is the owner's left
        'SW1': ('right edge at y 56', lambda x, y: x > 24.0 and abs(y - 56.0) < 2.0),
        'SW2': ('right edge at y 40', lambda x, y: x > 24.0 and abs(y - 40.0) < 2.0),
        'S3': ('right edge at y 22', lambda x, y: x > 24.0 and abs(y - 22.0) < 2.0),
    }
    for ref, (desc, ok) in want.items():
        if ref not in P.FIXED:
            fails.append(f'{ref} has an enclosure opening but no fixed position')
            continue
        x, y, _ = P.FIXED[ref]
        if not ok(x, y):
            fails.append(f'{ref} is at ({x:g}, {y:g}) but the enclosure is cut for it '
                         f'{desc}')

    # 3c. the display ribbon. It cannot move sideways and has little length to spare, and its
    #     connector faces one way only, so J1's x, height and rotation are all fixed by the panel.
    #     Every one of them was wrong until 2026-12-22 and nothing here looked.
    rb, sl = P.RIBBON, P.FPC_SLOT
    jx, jy, jr = P.FIXED['J1']
    if abs(jx - rb['x']) > rb['x_tol']:
        fails.append(f'J1 is at x {jx:g} but the display ribbon arrives at x {rb["x"]:g} and '
                     f'cannot shift sideways')
    if jr % 360 != 270:
        fails.append(f'J1 is rotated {jr:g}; the ribbon needs 270 (pin 1 nearest the slot, odd '
                     f'row on +x)')
    if sl['y_lo'] - jy < rb['min_turn_down']:
        fails.append(f'the ribbon slot must be at least {rb["min_turn_down"]} mm above J1 so the '
                     f'tail can turn back down onto it; it is {sl["y_lo"] - jy:.1f} mm')
    if abs(sl['x'] - jx) > 0.5:
        fails.append(f'the ribbon slot (x {sl["x"]:g}) is not in line with J1 (x {jx:g})')
    spare = rb['usable'] - ((sl['y_lo'] - rb['start_y']) + rb['turn'] + (sl['y_lo'] - jy))
    if not rb['slack'][0] <= spare <= rb['slack'][1]:
        fails.append(f'the ribbon has {spare:.1f} mm to spare reaching J1; allowed '
                     f'{rb["slack"][0]} to {rb["slack"][1]} mm')
    else:
        print(f'  J1: in line with the display ribbon, {spare:.1f} mm of tail to spare')

    try:
        gap = gap_behind_display(os.path.join(ROOT, STEP))
        if gap < rb['parts'] + 0.15:
            fails.append(f'{gap} mm between the display and the board, but the parts on the display\'s '
                         f'ribbon stand {rb["parts"]} mm tall')
        else:
            print(f'  ribbon parts: {rb["parts"]} mm tall in a {gap} mm gap')
    except (OSError, ValueError) as e:
        fails.append(f'could not read the gap behind the display out of {STEP}: {e}')

    # 3d. J1's pad numbering. Odd and even pins sit on opposite rows, and the socket is the mirror
    #     of the panel's header. Numbering them down each row puts +15 V on the wrong pin.
    fp = open(os.path.join(ROOT, 'hardware/lib/Karti.pretty/'
                                 'Panasonic_AXE544127_44P_0.4mm.kicad_mod')).read()
    pads = {m[1]: (float(m[2]), float(m[3])) for m in re.finditer(
        r'\(pad "(\d+)" smd \w+\s+\(at ([-\d.]+) ([-\d.]+)', fp)}
    bad = [n for n in range(1, 45) if pads.get(str(n)) is None
           or abs(pads[str(n)][0] - (-4.2 + 0.4 * ((n - 1) // 2))) > 0.01
           or abs(pads[str(n)][1] - (-1.2 if n % 2 else 1.2)) > 0.01]
    if bad:
        fails.append(f'J1: {len(bad)} of 44 pads are not where the panel\'s connector puts them')

    # 4. the same three controls against the enclosure as it is really cut
    try:
        cut = side_openings(os.path.join(ROOT, STEP))
    except (OSError, ValueError) as e:
        cut = {'left': [], 'right': []}
        fails.append(f'could not read the side openings out of {STEP}: {e}')
    if not (cut['left'] or cut['right']):
        fails.append(f'no side openings found in {STEP}, so the controls were not checked')
    else:
        for ref in ('SW1', 'SW2', 'S3'):
            if ref not in placements:
                fails.append(f'{ref} is not on the board')
                continue
            ex, ey = P.to_enclosure(*placements[ref])
            side = 'left' if ex < 0 else 'right'
            hole = [h for h in cut[side] if h[0] < ey < h[1]]
            if hole:
                print(f'  {ref}: behind the {side}-hand opening at Y {hole[0][0]:g} to '
                      f'{hole[0][1]:g}, seen from the front')
            else:
                fails.append(
                    f'{ref} is on the {side} at Y {ey:g} once the board is in the case, seen '
                    f'from the front, and there is no opening there. Openings: '
                    f'left {cut["left"]}, right {cut["right"]}')

    if ok_under:
        # Computed, not asserted. This sentence used to be a hard-coded string that
        # claimed no inductor or ferrite was among them whatever was among them.
        mag = sorted({r for r in ok_under if re.match(r'^(L|FB)\d', r)})
        tail = ('no inductor or ferrite among them' if not mag
                else '** INCLUDING ' + ', '.join(mag))
        print(f'  {len(set(ok_under))} parts sit under a magnet within the '
              f'{P.MAGNET_MAX_HEIGHT} mm the pocket leaves - {tail}')
    for n in notes:
        print(f'  - {n}')
    if fails:
        print(f'\n** {len(fails)} fit problem(s)')
        for f in fails:
            print(f'   {f}')
        return 1
    print('placement agrees with docs/architecture/pcb-constraints.md')
    return 0


if __name__ == '__main__':
    sys.exit(main())
