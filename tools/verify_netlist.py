#!/usr/bin/env python3
"""Check the EXPORTED netlist against the design tables, pin for pin.

Why this exists, separately from netlist_diff.py:

netlist_diff.py compares the exported netlist against the imported baseline and asks
"did connectivity change?". It deliberately canonicalises two-pin non-polarised parts
and accepts a declared-changes list. Both are right for that job and both are blind
spots for this one: a declared wildcard such as TP* hides a test point that landed on
the wrong net, and canonicalisation hides a part wired backwards.

This tool asks the other question: "does the schematic KiCad actually exported say what
the design tables say?" It reads the tables as the source of truth and the netlist as
the thing under test, so a generator bug has nowhere to hide.

The checks, in the order a bench failure would bite:

  1. Every polarised or multi-pin connection is pin-for-pin identical to the table.
     A diode, FET or connector wired backwards passes ERC and reconciles in a diff.
  2. Every test point sits on the net it is labelled with. A test point that lies is
     worse than no test point: it sends the person with the meter the wrong way.
  3. Every rail jumper is genuinely in series - its two ends on different nets. A
     jumper shorted across itself looks identical on a sheet and interrupts nothing
     when lifted, which defeats the reason the jumpers are there.
  4. No two-pin part is shorted across itself, for the same reason.

Usage:  python3 -I tools/verify_netlist.py <exported.net>
Exits non-zero on any failure, so it can gate a commit or CI.
"""
import importlib.util
import os
import re
import sys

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
DESIGN = os.path.join(ROOT, 'hardware/design')

# Pin order carries meaning everywhere EXCEPT on genuinely symmetric parts, so this is a
# list of what NOT to check. It used to be the other way round - a list of polarised
# prefixes - and the list quietly left out P, JP and LED. P1 is the battery solder pads
# (pin 1 VBATT_CELL, pin 2 BATT_TS, pin 3 GND): swapping pin 1 and pin 3 shorts a lithium
# pouch across its own tab, and this tool printed "netlist matches the design tables".
# Naming the exceptions fails safe - a new prefix is checked until someone says otherwise.
SYMMETRIC = ('R', 'C', 'FB', 'TP')


def load_sheets():
    mods = []
    for f in sorted(os.listdir(DESIGN)):
        if not re.match(r'sheet0\d_.*\.py$', f):
            continue
        mods.append(_load_source(f[:-3], os.path.join(DESIGN, f)))
    return mods


def read_netlist(path):
    """{ref: {pin: net}} from a kicad_sexpr netlist.

    Net names are hierarchical (/01-power/n_TS) for sheet-local nets and bare for
    globals, so only the last segment is compared.
    """
    s = open(path).read()
    if '(nets' not in s:
        sys.exit(f"{path}: no (nets block - is this a KiCad netlist?")
    out = {}
    for blk in re.split(r'\n\t\t\(net\n', s.split('(nets', 1)[1])[1:]:
        m = re.search(r'\(name "([^"]+)"\)', blk)
        if not m:
            continue
        name = m.group(1).split('/')[-1]
        for ref, pin in re.findall(r'\(ref "([^"]+)"\)\s*\n\s*\(pin "([^"]+)"\)', blk):
            out.setdefault(ref, {})[pin] = name
    return out


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__.strip().splitlines()[-2])
    netof = read_netlist(sys.argv[1])
    mods = load_sheets()
    fails = []

    # what the tables ask for, and what KiCad actually exported
    fp_table = {row[0]: (row[3] if len(row) > 3 else '')
                for m in mods for row in m.PARTS}
    raw = open(sys.argv[1]).read()
    fp_net = {m.group(1): m.group(2) for m in re.finditer(
        r'\(comp\s*\(ref "([^"]+)"\)(?:(?!\(comp ).)*?\(footprint "([^"]*)"\)', raw, re.S)}

    def disp(n):
        """The name the net is DRAWN with, which is the name KiCad puts in the netlist.

        The n_ prefix keys a net as sheet-local in the design tables and is stripped before
        it reaches paper (R6, gen_schematic.disp). This file compares the table against the
        netlist, so it has to compare like with like - otherwise every stripped net reads
        as a mismatch: 'table says n_BORDER, netlist says BORDER' twelve times over.

        Stripping cannot merge two nets here either, because gen_schematic refuses to draw
        a design where it would.
        """
        return n[2:] if n and n.startswith('n_') else n

    # ---- 1. polarised and multi-pin parts, pin for pin ------------------------------
    checked = 0
    for m in mods:
        for key, net in m.NETS.items():
            if net is None:
                continue
            ref, pin = key.rsplit('.', 1)
            pre = re.match(r'^([A-Za-z_]+)', ref).group(1)
            if pre in SYMMETRIC:
                continue
            checked += 1
            got = netof.get(ref, {}).get(pin)
            if got != disp(net):
                fails.append(f"{ref} pin {pin}: table says {net}, netlist says {got}")
    print(f"polarised / multi-pin connections pin-for-pin : {checked - len([f for f in fails])}"
          f"/{checked} ok")

    # ---- 2. test points on the net they are labelled with ---------------------------
    tps = [(r, n) for m in mods for r, n in getattr(m, 'TEST_POINTS', [])]
    tp_bad = [(r, n, netof.get(r, {}).get('1')) for r, n in tps
              if netof.get(r, {}).get('1') != disp(n)]
    print(f"test points on their declared net            : {len(tps) - len(tp_bad)}/{len(tps)} ok")
    fails += [f"{r}: labelled {n} but sits on {g}" for r, n, g in tp_bad]

    # ---- 3. rail jumpers genuinely in series ----------------------------------------
    jrs = [(r, u, d) for m in mods for r, u, d in getattr(m, 'RAIL_JUMPERS', [])]
    jr_bad = []
    for ref, up, dn in jrs:
        a, b = netof.get(ref, {}).get('1'), netof.get(ref, {}).get('2')
        if a is None or b is None or a == b:
            jr_bad.append(f"{ref}: ends are {a} and {b} - lifting it interrupts nothing")
    print(f"rail jumpers in series                       : {len(jrs) - len(jr_bad)}/{len(jrs)} ok")
    fails += jr_bad

    # ---- 4. nothing shorted across itself -------------------------------------------
    shorted = [f"{ref}: both pins on {list(pins.values())[0]}"
               for ref, pins in netof.items()
               if len(pins) == 2 and len(set(pins.values())) == 1]
    print(f"two-pin parts shorted across themselves      : {len(shorted)}")
    fails += shorted

    # ---- 5. the footprint KiCad exported is the one the table asks for ---------------
    # Once the .kicad_sch is hand-owned the Footprint field stops following the design
    # table, and nothing else notices: the netlist is about connectivity, and the board
    # generator believes whatever the netlist says. A part laid out on last week's land
    # pattern is exactly the class of defect this file exists to catch.
    fp_bad = []
    for ref, want in fp_table.items():
        got = fp_net.get(ref)
        if got is None:
            continue
        if want and got != want:
            fp_bad.append(f"{ref}: table says {want}, netlist says {got}")
    print(f"footprints match the design tables           : "
          f"{len(fp_net) - len(fp_bad)}/{len(fp_net)} ok")
    fails += fp_bad

    if fails:
        print(f"\n** {len(fails)} problem(s) **")
        for f in fails:
            print(f"   {f}")
        sys.exit(1)
    print("\nnetlist matches the design tables.")


if __name__ == '__main__':
    main()
