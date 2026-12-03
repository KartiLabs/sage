#!/usr/bin/env python3
"""Fail the build on any DRC violation that has not been accepted in writing.

Until 2026-12-02 nothing gated DRC at all. CI ran `kicad-cli pcb drc`, printed a table
into the job summary and moved on, so the error count was a thing people read rather than
a thing that stopped anything. That was survivable while the number was 4 and everyone
knew what the 4 were. It stops being survivable the moment the 4 are *accepted*: eight
permanent errors are eight places for a ninth to hide.

So acceptance is recorded here, as data, and everything else fails.

  ERRORS are matched exactly - type, part and COUNT. A fifth hole_clearance on J3 fails
  even though four are accepted, because the fifth is not the one anybody looked at.

  WARNINGS are matched by TYPE only. Their counts move every time a part changes
  (lib_footprint_mismatch tracks the footprint count; via_dangling tracks the via count),
  so gating on exact numbers would cry wolf on every commit. Gating on the SET of types
  still catches a new *kind* of problem, which is the thing worth catching.

A stale acceptance fails too. An entry that matches nothing means the board moved and the
reason written here now describes something that is not there - which is exactly how
VIA_BY_HAND stopped describing the board, and how pcb-constraints.md item 3 came to be
closed backwards. An acceptance that cannot be checked is a comment.
"""
import collections
import json
import re
import sys

# (type, reference, count): why it is accepted, and when it must be looked at again.
# Nothing goes in here without a date and an owner for the revisit.
ACCEPTED_ERRORS = {
    ('hole_clearance', 'J3', 4):
        "GCT USB4105's own land pattern: its NPTH mounting holes sit 0.194 mm from its own "
        "A1/B1/A12/B12 ground pads, against our 0.25 mm house rule. Accepted for EVT by Ty "
        "2026-12-02. The rule was written for PLATED holes; 0.175-0.2 mm to an unplated hole "
        "is routine at JLCPCB and PCBWay. REVISIT AT DVT: confirm with the chosen fab, or "
        "change the receptacle - which moves an enclosure opening, so it is not only "
        "an electrical decision. docs/dfm/pcb.md item 1.",
    ('hole_clearance', 'SW1', 2):
        "C&K KMS2xxGP's own locating pegs, 0.175 mm from its own pad 2 (GND). Same class and "
        "same acceptance as J3, 2026-12-02. REVISIT AT DVT.",
    ('hole_clearance', 'SW2', 2):
        "As SW1 - the same part, the same land pattern. Accepted 2026-12-02. REVISIT AT DVT.",
}

# Warning types that are explained in docs/dfm/pcb.md under "Accepted, with reasons".
ACCEPTED_WARNING_TYPES = {
    'lib_footprint_mismatch':
        "every footprint has its silkscreen stripped except the pin-1 mark, so none matches "
        "its library copy byte-for-byte. That is the point - see the silkscreen section.",
    'via_dangling':
        "stitching and 3V3 vias on a board whose copper pours are not yet filled. They "
        "connect once the zones are poured.",
}

REF = re.compile(r'\bof ([A-Z]+[0-9]+)\b|\bNPTH pad of ([A-Z]+[0-9]+)\b|\b([A-Z]+[0-9]+) pad\b')


def refs_of(violation):
    """Every part reference named anywhere in a violation's items."""
    found = set()
    for item in violation.get('items', []):
        for m in REF.finditer(item.get('description', '')):
            found.add(next(g for g in m.groups() if g))
    return found


def main(path):
    report = json.load(open(path))
    violations = report.get('violations', [])

    errors = [v for v in violations if v['severity'] == 'error']
    warnings = [v for v in violations if v['severity'] == 'warning']

    # --- errors: type + part + count, exactly ------------------------------------------
    seen = collections.Counter()
    unattributed = []
    for v in errors:
        rs = refs_of(v)
        if not rs:
            unattributed.append(v)
            continue
        for r in sorted(rs):
            seen[(v['type'], r)] += 1

    accepted_pairs = {(t, r): n for (t, r, n) in ACCEPTED_ERRORS}
    fails = []

    for (typ, ref), n in sorted(seen.items()):
        want = accepted_pairs.get((typ, ref))
        if want is None:
            fails.append(f'{n} x {typ} on {ref} is NOT accepted anywhere. '
                         f'Fix it, or accept it in tools/check_drc.py with a reason and a '
                         f'revisit date.')
        elif n != want:
            fails.append(f'{typ} on {ref}: {n} found, {want} accepted. The accepted count is '
                         f'exact on purpose - a new one of a known kind is still a new one.')

    for (typ, ref, n) in sorted(ACCEPTED_ERRORS):
        if (typ, ref) not in seen:
            fails.append(f'STALE: {n} x {typ} on {ref} is accepted here but the board no '
                         f'longer reports it. Delete the entry - an acceptance that matches '
                         f'nothing is a comment pretending to be a check.')

    for v in unattributed:
        fails.append(f'{v["type"]}: {v["description"]} - no part reference could be read out '
                     f'of it, so it cannot be matched against an acceptance. Read it by hand.')

    # --- warnings: by type only ---------------------------------------------------------
    wtypes = collections.Counter(v['type'] for v in warnings)
    for typ, n in sorted(wtypes.items()):
        if typ not in ACCEPTED_WARNING_TYPES:
            fails.append(f'{n} x {typ} (warning) is a NEW KIND of warning. Warning counts are '
                         f'allowed to drift; warning types are not.')
    for typ in sorted(ACCEPTED_WARNING_TYPES):
        if typ not in wtypes:
            fails.append(f'STALE: warning type {typ} is accepted here and no longer appears. '
                         f'Delete the entry.')

    # --- report --------------------------------------------------------------------------
    print(f'DRC: {len(errors)} errors, {len(warnings)} warnings, '
          f'{len(report.get("unconnected_items", []))} unconnected, '
          f'{len(report.get("schematic_parity", []))} parity')
    for (typ, ref, n), why in sorted(ACCEPTED_ERRORS.items()):
        print(f'  accepted: {n} x {typ} on {ref}')
        print(f'            {why.split(". ")[0]}.')
    print('  NOTE: this board is placed, not routed, and has no poured copper. Clearance '
          'violations cannot appear where there is no copper, so the error count is a '
          'FLOOR. Re-read these acceptances after routing.')

    if fails:
        print()
        for f in fails:
            print(f'  FAIL: {f}')
        sys.exit(1)
    print('  every DRC item is either accepted in writing or absent.')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('usage: check_drc.py <drc.json>   (from kicad-cli pcb drc --severity-all)')
    main(sys.argv[1])
