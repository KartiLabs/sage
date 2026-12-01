#!/usr/bin/env python3
"""Validate a sheet data file against the real symbol libraries.

Catches the transcription error a redraw is most likely to make: a stock KiCad symbol numbering
its pins differently from the Altium symbol it replaces. Reads every lib_id the sheet uses,
resolves its pins, and reports pins connected that do not exist, pins that exist but are left
unconnected, and the name of every pin so numbering can be eyeballed against intent.

Usage: python3 tools/check_sheet.py hardware/design/sheet01_power.py
"""
import importlib.util, os, re, sys, glob
from collections import defaultdict

KICAD = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols'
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
    spec = importlib.util.spec_from_file_location('sheet', path)
    sh = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sh)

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
    print(f"problems: {problems}")
    sys.exit(1 if problems else 0)


if __name__ == '__main__':
    main()
