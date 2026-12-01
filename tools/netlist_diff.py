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
    pinmap = {}
    for n, pins in nets.items():
        for p in pins:
            pinmap[p] = n
    return nets, pinmap


def main():
    a_path, b_path = sys.argv[1], sys.argv[2]
    expected = set()
    if '--expected' in sys.argv:
        f = sys.argv[sys.argv.index('--expected') + 1]
        for line in open(f):
            line = line.split('#')[0].strip()
            if line:
                expected.add(line)

    a_nets, a_pins = parse(a_path)
    b_nets, b_pins = parse(b_path)

    print(f"A: {len(a_nets)} nets, {len(a_pins)} pin connections   ({a_path})")
    print(f"B: {len(b_nets)} nets, {len(b_pins)} pin connections   ({b_path})")

    only_a = sorted(set(a_pins) - set(b_pins))
    only_b = sorted(set(b_pins) - set(a_pins))

    # A pin is "moved" if it exists in both but its net's pin-set differs.
    moved = []
    for p in sorted(set(a_pins) & set(b_pins)):
        sa = a_nets[a_pins[p]] - {p}
        sb = b_nets[b_pins[p]] - {p}
        if sa != sb:
            moved.append((p, a_pins[p], b_pins[p], sorted(sa - sb), sorted(sb - sa)))

    issues = 0
    if only_a:
        print(f"\n### pins present in A but GONE in B  ({len(only_a)})")
        for r, p in only_a:
            tag = f"{r}.{p}"
            ok = tag in expected
            issues += 0 if ok else 1
            print(f"   {'(expected) ' if ok else ''}{tag:<16} was on {a_pins[(r,p)]}")
    if only_b:
        print(f"\n### pins NEW in B  ({len(only_b)})")
        for r, p in only_b:
            tag = f"{r}.{p}"
            ok = tag in expected
            issues += 0 if ok else 1
            print(f"   {'(expected) ' if ok else ''}{tag:<16} now on {b_pins[(r,p)]}")
    if moved:
        print(f"\n### pins whose CONNECTIONS CHANGED  ({len(moved)})")
        for (r, p), na, nb, lost, gained in moved:
            tag = f"{r}.{p}"
            ok = tag in expected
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
