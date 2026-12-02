#!/usr/bin/env python3
"""Validate a sheet data file against the real symbol libraries.

Catches the transcription error a redraw is most likely to make: a stock KiCad symbol numbering
its pins differently from the Altium symbol it replaces. Reads every lib_id the sheet uses,
resolves its pins, and reports pins connected that do not exist, pins that exist but are left
unconnected, and the name of every pin so numbering can be eyeballed against intent.

Usage: python3 tools/check_sheet.py hardware/design/sheet01_power.py
"""
import sys as _sys
_sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import kicad_paths
import importlib.util, os, re, sys, glob
from collections import defaultdict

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



KICAD = kicad_paths.symbol_dir()
LOCAL = {'Karti': 'hardware/lib/Karti.kicad_sym'}


def load_lib(libname):
    path = LOCAL.get(libname) or os.path.join(KICAD, libname + '.kicad_sym')
    return open(path).read() if os.path.exists(path) else None


def symbol_pins(lib_id):
    lib, name = lib_id.split(':', 1)
    src = load_lib(lib)
    if src is None:
        return None, f"library '{lib}' not found"
    m = re.search(r'\n\t\(symbol "' + re.escape(name) + r'"\n', src)
    if not m:
        return None, f"symbol '{name}' not in {lib}"
    i = m.start() + 1
    d = 0
    for j in range(i, len(src)):
        if src[j] == '(':
            d += 1
        elif src[j] == ')':
            d -= 1
            if d == 0:
                break
    blk = src[i:j + 1]
    # inherited symbols (extends) pull pins from the parent
    ext = re.search(r'\(extends "([^"]+)"\)', blk)
    if ext:
        p, e = symbol_pins(lib + ':' + ext.group(1))
        if p:
            return p, None
    pins = {}
    for pm in re.finditer(r'\(pin (\w+) \w+\s*\n\s*\(at [-\d.]+ [-\d.]+ \d+\)\s*\n\s*\(length [\d.]+\)\s*\n'
                          r'\s*\(name "([^"]*)"', blk):
        pass
    for pm in re.finditer(r'\(pin (\w+) \w+(.*?)\(number "([^"]+)"', blk, re.S):
        nm = re.search(r'\(name "([^"]*)"', pm.group(2))
        pins[pm.group(3)] = (nm.group(1) if nm else '?', pm.group(1))
    return pins, None


def main():
    path = sys.argv[1]
    sh = _load_source('sheet', path)

    parts = {p[0]: p for p in sh.PARTS}
    used = {}
    for key in sh.NETS:
        r, pin = key.rsplit('.', 1)
        used.setdefault(r, set()).add(pin)

    problems = 0
    for ref in sorted(parts):
        lib_id = parts[ref][1]
        pins, err = symbol_pins(lib_id)
        if err:
            print(f"  {ref:<6} {lib_id:<48} ** {err} **"); problems += 1; continue
        have = set(pins)
        conn = used.get(ref, set())
        bad = conn - have
        unconn = have - conn
        flag = ''
        if bad:
            flag = f"  ** connects non-existent pins: {sorted(bad)} **"; problems += 1
        print(f"  {ref:<6} {lib_id:<48} {len(have)} pins{flag}")
        if bad or unconn:
            for n in sorted(have, key=lambda x: (len(x), x)):
                mark = '' if n in conn else '   (not connected)'
                print(f"          pin {n:<5} {pins[n][0]:<14} {pins[n][1]}{mark}")
    print(f"\nrefs in NETS with no part entry: "
          f"{sorted(set(used) - set(parts)) or 'none'}")

    # ---- a two-pin part may not have both pins on the same net ----------------------
    # R29, the panel-thermistor jumper, was wired this way: a 0R part shorted across
    # itself. It passes ERC as a connection and reconciles in a netlist diff, but it is
    # not a jumper at all - lifting it interrupts nothing. Every jumper and series part
    # on this board exists so a fault can be isolated on the bench, so a part that
    # cannot be opened is a defect, not a cosmetic issue.
    shorted = []
    for mod in (sh,):
        allnets = dict(mod.NETS)
        for ref, up, dn in getattr(mod, 'RAIL_JUMPERS', []):
            allnets[f'{ref}.1'] = up
            allnets[f'{ref}.2'] = dn
        bypart = {}
        for key, net in allnets.items():
            if net is None:
                continue
            ref, num = key.rsplit('.', 1)
            bypart.setdefault(ref, {})[num] = net
        for ref, pm in sorted(bypart.items()):
            if len(pm) == 2 and len(set(pm.values())) == 1:
                shorted.append((ref, next(iter(pm.values()))))
    if shorted:
        print("\n** two-pin parts shorted across themselves **")
        for ref, net in shorted:
            print(f"   {ref:<6} both pins on {net}")
        problems += len(shorted)
    else:
        print("two-pin parts shorted across themselves: none")
    print(f"problems: {problems}")
    sys.exit(1 if problems else 0)


if __name__ == '__main__':
    main()
