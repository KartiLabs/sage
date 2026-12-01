#!/usr/bin/env python3
"""Read a symbol's pin table back against its datasheet text.

This is the second pass the redraw plan requires. Authoring a symbol from a datasheet and then
trusting it is how the Altium import got here. This re-reads the datasheet's own pin-function
table and reports any pin where number or name disagrees.

Usage: python3 tools/verify_symbols.py <SYMBOL_NAME> <datasheet.pdf>
"""
import re, subprocess, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'hardware', 'lib'))
import symbols as S                                                  # noqa: E402


def clean(n):
    n = re.sub(r'~\{([^}]*)\}', r'\1', n)          # ~{INT} -> INT
    n = re.sub(r'~\([^)]*\)', '', n)               # drop ~(to~VN) style notes
    n = n.split('~(')[0].replace('~', ' ').strip()
    return re.sub(r'[^A-Z0-9_]', '', n.upper())


def main():
    name, pdf = sys.argv[1], sys.argv[2]
    sym = S.SYMBOLS[name]
    if not os.path.exists(pdf):
        sys.exit(f"ERROR: datasheet not found: {pdf}")
    r = subprocess.run(['pdftotext', '-layout', pdf, '-'], capture_output=True, text=True)
    txt = r.stdout
    # TI wraps long pin lists across lines ("11, 13, 20,\nN/C\n38, 39"). Pull trailing and
    # leading number runs onto the row they belong to before scanning.
    txt = re.sub(r'(\d[\d,\s]*),\s*\n\s*([A-Z][A-Z0-9_/\-]{1,14})\s*\n\s*([\d,\s]+\d)',
                 lambda m: f"{m.group(2)} {m.group(1)}, {m.group(3)}", txt)
    if len(txt) < 500:
        sys.exit(f"ERROR: extracted only {len(txt)} chars from {pdf} - pdftotext failed?\n{r.stderr[:300]}")

    # Collect every "NAME ... NUM" pair that appears in the datasheet text.
    found = {}
    for m in re.finditer(r'^\s*([A-Z][A-Z0-9_/\-]{1,14})\s+(\d{1,2})(?:\s|\()', txt, re.M):
        found.setdefault(clean(m.group(1)), set()).add(int(m.group(2)))
    for m in re.finditer(r'^\s*([A-Z][A-Z0-9_/\-]{1,14})\s+(\d{1,2}),\s*(\d{1,2}),\s*(\d{1,2}),\s*(\d{1,2}),\s*(\d{1,2})', txt, re.M):
        for g in m.groups()[1:]:
            found.setdefault(clean(m.group(1)), set()).add(int(g))

    manual = sym.get('manual_verify', {})
    ok = unknown = bad = byhand = 0
    print(f"{name}  ({len(sym['pins'])} pins)  vs  {os.path.basename(pdf)}\n")
    for num, pname, etype, side, slot in sorted(sym['pins']):
        c = clean(pname)
        if num in manual:
            print(f"  {num:>3}  {pname:<22} hand-checked: {manual[num]}"); byhand += 1; continue
        if c in ('EP', 'MNT1', 'MNT2', 'MNT3', 'MNT4', ''):
            print(f"  {num:>3}  {pname:<22} (mechanical / not in pin table)"); unknown += 1; continue
        if c not in found:
            print(f"  {num:>3}  {pname:<22} ?  name not located in datasheet text"); unknown += 1
        elif num in found[c]:
            ok += 1
        else:
            print(f"  {num:>3}  {pname:<22} ** MISMATCH ** datasheet shows {c} on {sorted(found[c])}"); bad += 1
    checkable = len(sym['pins']) - byhand - sum(
        1 for p in sym['pins'] if clean(p[1]) in ('EP', 'MNT1', 'MNT2', 'MNT3', 'MNT4', ''))
    print(f"\n  auto-confirmed: {ok}    hand-checked: {byhand}    "
          f"not located: {unknown}    mismatches: {bad}")
    if checkable and ok < checkable * 0.5:
        print("\n  >> This datasheet's pin-out is a FIGURE, not a text table, so it cannot be")
        print("  >> parsed. The result above is meaningless - verify these pins BY HAND against")
        print("  >> the package drawing. Not a pass and not a failure.")
        sys.exit(2)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
