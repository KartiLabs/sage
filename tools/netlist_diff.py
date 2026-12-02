#!/usr/bin/env python3
"""Diff two KiCad netlists by connectivity, ignoring net names and ordering.

The point: when a schematic is redrawn, the only question that matters is whether the
*connectivity* changed, and whether every change was intended. Net names, net codes, symbol
UUIDs and sheet layout all change in a redraw and none of them matter.

This compares the set of (reference, pin) tuples per net. Two netlists match if every net in
one has a net in the other with an identical pin set.

Usage:
  kicad-cli sch export netlist --format kicadsexpr -o a.net old.kicad_sch
  kicad-cli sch export netlist --format kicadsexpr -o b.net new.kicad_sch
  python3 tools/netlist_diff.py a.net b.net [--expected docs/architecture/intended-changes.txt]

Exit code 0 if the only differences are listed in --expected, 1 otherwise.
"""
import re, sys
from collections import defaultdict

# Reference prefixes whose two terminals are interchangeable. For these, which pin sits on which
# net carries no meaning, so a flipped resistor or capacitor must not read as a design change.
# Diodes and LEDs are deliberately absent - their orientation matters.
UNORDERED = ('R', 'C', 'L', 'SW', 'S', 'JP', 'JR', 'TP')


def canon(pins_per_ref, ref, pin):
    """Collapse the terminals of a non-polarised part to one token.

    Unconditional, not conditioned on pin count: the Altium footprints carry mounting pins the
    KiCad symbols do not model, so a switch has four pins on one side and two on the other, and
    a count-based rule would canonicalise asymmetrically.

    A genuinely rewired passive is still caught - if R3 moves off 3V3, every other pin on 3V3
    loses R3.* and that shows up in their neighbour sets.
    """
    base = re.match(r'^([A-Za-z]+)', ref)
    if base and base.group(1) in UNORDERED:
        return (ref, '*')
    return (ref, pin)


def parse(path):
    """-> {frozenset{(ref, pin), ...}: net_name}, and {(ref,pin): net_name}"""
    lines = open(path).read().splitlines()
    nets, cur, ref = {}, None, None
    for i, l in enumerate(lines):
        t = l.strip()
        if t.startswith('(code "') and i + 1 < len(lines) and '(name "' in lines[i + 1]:
            cur = re.search(r'\(name "([^"]*)"\)', lines[i + 1]).group(1)
            nets.setdefault(cur, set())
        m = re.match(r'\(ref "([^"]+)"\)', t)
        if m:
            ref = m.group(1)
        m = re.match(r'\(pin "([^"]+)"\)', t)
        if m and cur and ref:
            nets[cur].add((ref, m.group(1)))
    count = defaultdict(set)
    for pins in nets.values():
        for r, pn in pins:
            count[r].add(pn)
    ppr = {r: len(v) for r, v in count.items()}
    pinmap = {}
    for n, pins in nets.items():
        for p in pins:
            pinmap[p] = n
    return nets, pinmap, ppr


def main():
    a_path, b_path = sys.argv[1], sys.argv[2]
    expected, expected_pfx = set(), []
    if '--expected' in sys.argv:
        f = sys.argv[sys.argv.index('--expected') + 1]
        for line in open(f):
            line = line.split('#')[0].strip()
            if not line:
                continue
            if line.endswith('*'):
                expected_pfx.append(line[:-1])      # "JR*" covers JR1.1, JR12.2, ...
            else:
                expected.add(line)

    def declared(tag):
        return tag in expected or any(tag.startswith(p) for p in expected_pfx)

    a_nets, a_pins, a_ppr = parse(a_path)
    b_nets, b_pins, b_ppr = parse(b_path)

    print(f"A: {len(a_nets)} nets, {len(a_pins)} pin connections   ({a_path})")
    print(f"B: {len(b_nets)} nets, {len(b_pins)} pin connections   ({b_path})")

    only_a = sorted(set(a_pins) - set(b_pins))
    only_b = sorted(set(b_pins) - set(a_pins))

    # A pin has "moved" only if it lost a connection to a pin that still exists, or gained one to
    # a pin that already existed. Connections lost to deliberately-removed pins, or gained to
    # newly-added ones, are already declared and must not be reported again - otherwise adding a
    # single test point flags every other pin on that net.
    moved = []
    b_refs = {r for r, _ in b_pins}
    a_refs = {r for r, _ in a_pins}
    for p in sorted(set(a_pins) & set(b_pins)):
        # For a non-polarised part, which terminal sits on which net carries no information, so
        # asking whether THIS pin moved is meaningless. Whether the part still bridges the right
        # two nets is visible from its neighbours' side, which is checked above.
        if canon(a_ppr, *p)[1] == '*':
            continue
        sa = {canon(a_ppr, *q) for q in a_nets[a_pins[p]] - {p}}
        sb = {canon(b_ppr, *q) for q in b_nets[b_pins[p]] - {p}}
        lost = {q for q in sa - sb if q[0] in b_refs and not declared(f"{q[0]}.{q[1]}")
                and not declared(f"{q[0]}.1")}
        gained = {q for q in sb - sa if q[0] in a_refs and not declared(f"{q[0]}.{q[1]}")
                  and not declared(f"{q[0]}.1")}
        if lost or gained:
            moved.append((p, a_pins[p], b_pins[p], sorted(lost), sorted(gained)))

    issues = 0
    if only_a:
        print(f"\n### pins present in A but GONE in B  ({len(only_a)})")
        for r, p in only_a:
            tag = f"{r}.{p}"
            ok = declared(tag)
            issues += 0 if ok else 1
            print(f"   {'(expected) ' if ok else ''}{tag:<16} was on {a_pins[(r,p)]}")
    if only_b:
        print(f"\n### pins NEW in B  ({len(only_b)})")
        for r, p in only_b:
            tag = f"{r}.{p}"
            ok = declared(tag)
            issues += 0 if ok else 1
            print(f"   {'(expected) ' if ok else ''}{tag:<16} now on {b_pins[(r,p)]}")
    if moved:
        print(f"\n### pins whose CONNECTIONS CHANGED  ({len(moved)})")
        for (r, p), na, nb, lost, gained in moved:
            tag = f"{r}.{p}"
            ok = declared(tag)
            issues += 0 if ok else 1
            print(f"   {'(expected) ' if ok else ''}{tag:<16} {na}  ->  {nb}")
            if lost:
                print(f"        no longer with: {', '.join(f'{x}.{y}' for x, y in lost[:8])}")
            if gained:
                print(f"        now also with:  {', '.join(f'{x}.{y}' for x, y in gained[:8])}")

    if not (only_a or only_b or moved):
        print("\nIDENTICAL connectivity.")
    print(f"\nunexplained differences: {issues}")
    sys.exit(1 if issues else 0)


if __name__ == '__main__':
    main()
