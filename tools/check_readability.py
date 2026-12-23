#!/usr/bin/env python3
"""Measure how readable the schematic sheets are, and ratchet the numbers down.

The spec is docs/architecture/schematic-readability.md. This tool measures the rules it can
measure honestly from the .kicad_sch files and says, out loud, which rules it does NOT
measure - because a checker that reports only what it can see, without naming its blind
spots, reads exactly like a clean bill of health. That is how gate 5 came to print
"all schematic gates passed" having measured none of the drawing quality.

It is a RATCHET, not a pass/fail on the spec. Every count below is where the drawing stands
today, and the gate is:

  measured > baseline  ->  FAIL. The drawing got less readable; that is a regression.
  measured < baseline  ->  FAIL. It got better - put the new number in BASELINE so the
                           improvement is locked in and cannot be given back.
  measured = baseline  ->  pass.

Report-only was the alternative and it rots: nothing has to act on a report, so nothing does.
A ratchet cannot rot. It also cannot turn CI red on the day it lands, which matters because
this backlog is written down and scheduled rather than accepted.

Usage:  python3 -I tools/check_readability.py hardware/01-power.kicad_sch ...
"""
import collections
import math
import re
import sys

GRID = 2.54
MIN_LABEL_PITCH = 3.81          # R1: 1.5 grid units between stacked labels
FRAME = (594.0, 420.0)          # A2
COVER_LO, COVER_HI = 0.55, 0.80  # R3

# Where the drawing stands at 104d9a2. Lower these as the work lands; never raise them
# without saying in the commit message what was traded for it.
BASELINE = {
    '01-power': {'tight_labels': 9,  'internal_names': 0,  'dup_titles': 0, 'nested_boxes': 1},
    '02-mcu':   {'tight_labels': 35, 'internal_names': 0,  'dup_titles': 0, 'nested_boxes': 0},
    '03-epd':   {'tight_labels': 46, 'internal_names': 0,  'dup_titles': 0, 'nested_boxes': 0},
}

# Rules this tool does NOT measure, and why. Printed every run, on purpose.
NOT_MEASURED = {
    'R2 box fits its contents':
        'needs each symbol\'s drawn extent, which lives in the library and not in the sheet. '
        'Until the generator emits block extents, a box that is too wide and one that is too '
        'narrow look identical from here.',
    'R4 page order follows signal order':
        'the generator already computes FLOW_REPORT and nothing reads it. Wiring that up is '
        'step 1 of the layout work, not a parse of the output.',
    'R7 text never overlaps graphics':
        'same reason as R2 - the overlap is against symbol bodies this tool cannot see. '
        'TEXTOVL and BOXOVL inside gen_schematic.py can see it.',
    'R8 bookkeeping strips are rectangular':
        'needs to know which blocks are strips. That is a property of the design tables.',
    'R9 notes sit beside what they explain':
        'needs the note-to-block association, which only the generator has. The double-border '
        'half of R9 IS measured here, as nested_boxes.',
}

# KiCad puts optional flag fields - (exclude_from_sim no), (shape input), (fields_autoplaced
# yes) - between the string and the (at ...). An "[^(]*" gap CANNOT cross them, because they
# contain a "(" themselves. Written that way, TEXT matched nothing at all and the duplicate
# title count read 0 on a sheet that carries two boxes titled "IC2  NOTE". Skip whole
# (key value) fields instead, and see test_matches_what_is_there() below.
_FLAGS = r'(?:\s*\([a-z_]+ [a-z_]+\))*\s*'
TEXT = re.compile(r'\(text\s+"((?:[^"\\]|\\.)*)"' + _FLAGS +
                  r'\(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\)')
RECT = re.compile(r'\(rectangle\s*\(start ([-\d.]+) ([-\d.]+)\)\s*\(end ([-\d.]+) ([-\d.]+)\)')


def labels(src):
    """Net labels with a position: (name, x, y, rotation)."""
    out, seen = [], set()
    for kind in ('global_label', 'hierarchical_label', 'label'):
        pat = re.compile(r'\(%s\s+"((?:[^"\\]|\\.)*)"' % kind + _FLAGS +
                         r'\(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\)')
        for m in pat.finditer(src):
            key = (m.group(1), m.group(2), m.group(3))
            if key in seen:
                continue
            seen.add(key)
            out.append((m.group(1), float(m.group(2)), float(m.group(3)), float(m.group(4))))
    return out


def blocks(src):
    """Block borders: the rectangles big enough to be a block, not symbol graphics."""
    out = []
    for a, b, c, d in RECT.findall(src):
        x0, x1 = sorted((float(a), float(c)))
        y0, y1 = sorted((float(b), float(d)))
        if x1 - x0 > 20 and y1 - y0 > 10 and x0 > 0 and y0 > 0:
            out.append((x0, y0, x1, y1))
    return out


def titles(src):
    """Text sitting on the top-left corner of ANY rectangle is a title.

    Deliberately not restricted to block-sized rectangles: a title sits on its own small
    tab box, so filtering to blocks first made this read 0 duplicates on a sheet that
    visibly carries two boxes titled "IC2 NOTE".
    """
    tabs = []
    for a, b, c, d in RECT.findall(src):
        x0, x1 = sorted((float(a), float(c)))
        y0, y1 = sorted((float(b), float(d)))
        # A title tab is a short, wide box. Matching on the box TOP missed every one of
        # them: the text is justified "left bottom", so it sits on the tab's BOTTOM edge.
        if 3.0 <= y1 - y0 <= 8.0 and x1 - x0 >= 10.0:
            tabs.append((x0, y0, x1, y1))
    found = []
    for t, x, y, _rot in TEXT.findall(src):
        x, y = float(x), float(y)
        for x0, y0, x1, y1 in tabs:
            if x0 - 1.0 <= x <= x1 + 1.0 and y0 - 1.0 <= y <= y1 + 1.0:
                found.append(t.strip())
                break
    return found


def tight_label_pairs(lbls):
    """R1: labels stacked in a column closer than MIN_LABEL_PITCH."""
    cols = collections.defaultdict(list)
    for name, x, y, rot in lbls:
        cols[(round(x, 1), round(rot))].append((y, name))
    bad = []
    for items in cols.values():
        items.sort()
        for (y1, n1), (y2, n2) in zip(items, items[1:]):
            gap = y2 - y1
            if gap < MIN_LABEL_PITCH - 0.01:
                bad.append((round(gap, 2), n1, n2))
    return sorted(bad)


def nested(boxes):
    """R9: a box drawn inside another with a thin margin - a double border."""
    out = []
    for i, (ax0, ay0, ax1, ay1) in enumerate(boxes):
        for j, (bx0, by0, bx1, by1) in enumerate(boxes):
            if i == j:
                continue
            if bx0 <= ax0 and by0 <= ay0 and bx1 >= ax1 and by1 >= ay1:
                margin = min(ax0 - bx0, ay0 - by0, bx1 - ax1, by1 - ay1)
                if margin <= 3 * GRID:
                    out.append((round(margin, 1), (round(ax0, 1), round(ay0, 1))))
    return sorted(out)


def parser_accounts_for_everything(src, lbls, boxes, ts):
    """Prove the regexes read what the file contains, before trusting any count of zero.

    This is here because the first version of TEXT matched NOTHING - its gap pattern could
    not cross (exclude_from_sim no) - and the duplicate-title count came back 0 on a sheet
    that plainly carries two boxes titled "IC2  NOTE". A silent zero is indistinguishable
    from a pass. So every run compares the parser's yield against a naive count of the token
    in the raw text, and says so when it falls short.
    """
    complaints = []
    raw_text = len(re.findall(r'\(text\s+"', src))
    got_text = len(TEXT.findall(src))
    if got_text < raw_text:
        complaints.append(f'the file holds {raw_text} (text ...) items and TEXT matched '
                          f'{got_text}. Titles and duplicate titles are under-reported.')
    raw_lbl = len(re.findall(r'\((?:global_label|hierarchical_label|label)\s+"', src))
    if len(lbls) < raw_lbl:
        complaints.append(f'the file holds {raw_lbl} label items and the parser read '
                          f'{len(lbls)}. Label spacing and naming are under-reported.')
    raw_rect = len(re.findall(r'\(rectangle\s*\(start', src))
    if len(RECT.findall(src)) < raw_rect:
        complaints.append(f'the file holds {raw_rect} rectangles and RECT matched '
                          f'{len(RECT.findall(src))}. Coverage and nesting are under-reported.')
    if raw_rect and not ts:
        complaints.append('no block titles were read at all, on a sheet that has rectangles. '
                          'R5 cannot be reporting honestly.')
    return complaints


def measure(path):
    src = open(path).read()
    name = path.split('/')[-1].replace('.kicad_sch', '')
    lbls = labels(src)
    boxes = blocks(src)
    ts = titles(src)
    dups = [t for t, n in collections.Counter(ts).items() if n > 1]
    area = sum((x1 - x0) * (y1 - y0) for x0, y0, x1, y1 in boxes)
    blind = parser_accounts_for_everything(src, lbls, boxes, ts)
    return name, {
        'tight_labels': len(tight_label_pairs(lbls)),
        'internal_names': len({n for n, *_ in lbls if n.startswith('n_')}),
        'dup_titles': len(dups),
        'nested_boxes': len(nested(boxes)),
    }, {
        'labels': len(lbls), 'blocks': len(boxes),
        'coverage': area / (FRAME[0] * FRAME[1]),
        'tight': tight_label_pairs(lbls)[:3],
        'dups': dups,
        'internal': sorted({n for n, *_ in lbls if n.startswith('n_')})[:5],
        'blind': blind,
    }


def main(paths):
    fails, cover_notes = [], []
    print('Schematic readability - docs/architecture/schematic-readability.md\n')
    for p in paths:
        name, counts, detail = measure(p)
        base = BASELINE.get(name)
        for b in detail['blind']:
            fails.append(f'{name}: PARSER BLIND SPOT - {b} Every count below it is a floor, '
                         f'not a measurement. Fix the parser before reading them.')
        print(f'{name}: {detail["labels"]} labels in {detail["blocks"]} blocks, '
              f'{detail["coverage"] * 100:.0f}% of the frame covered')
        if not COVER_LO <= detail['coverage'] <= COVER_HI:
            cover_notes.append(f'{name} covers {detail["coverage"] * 100:.0f}% of the frame '
                               f'(R3 wants {COVER_LO * 100:.0f}-{COVER_HI * 100:.0f}%)')
        for rule, n in sorted(counts.items()):
            want = None if base is None else base.get(rule)
            mark = ' ' if want is None or n == want else ('+' if n > want else '-')
            print(f'   {mark} {rule:16s} {n:3d}' + ('' if want is None else f'   baseline {want}'))
            if want is None:
                fails.append(f'{name} has no baseline. Add one to BASELINE in this file.')
            elif n > want:
                fails.append(f'{name}: {rule} went {want} -> {n}. The drawing got LESS readable. '
                             f'Fix it, or raise the baseline and say in the commit what was '
                             f'traded for it.')
            elif n < want:
                fails.append(f'{name}: {rule} improved {want} -> {n}. Set the baseline to {n} so '
                             f'the improvement is locked in - an unlocked improvement is given '
                             f'back the next time someone touches the generator.')
        for gap, n1, n2 in detail['tight']:
            print(f'       {gap:4.2f} mm between "{n1}" and "{n2}" (R1 wants {MIN_LABEL_PITCH})')
        for d in detail['dups']:
            print(f'       two blocks both titled "{d}" (R5)')
        if detail['internal']:
            print(f'       internal names on the drawing (R6): '
                  f'{", ".join(detail["internal"])}')
        print()

    print('NOT MEASURED by this tool:')
    for rule, why in sorted(NOT_MEASURED.items()):
        print(f'   {rule}')
        print(f'       {why}')
    print()
    for n in cover_notes:
        print(f'   R3 (not gated yet): {n}')

    if fails:
        print()
        for f in fails:
            print(f'  FAIL: {f}')
        sys.exit(1)
    print('\n  every measured count is exactly at its baseline.')


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit('usage: check_readability.py <sheet.kicad_sch> [...]')
    main(sys.argv[1:])
