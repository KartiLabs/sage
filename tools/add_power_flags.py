#!/usr/bin/env python3
"""Add PWR_FLAG symbols to nets that ERC reports as 'power_pin_not_driven'.

The Altium import left every supply net sourced from a connector, a passive or the
TPS65185's own switching outputs, so KiCad sees no power_out pin driving them. PWR_FLAG is
the standard assertion that a net really is driven.

Rather than compute pin geometry, this reads the exact coordinate ERC already reports for
each offending pin and drops a PWR_FLAG there, so the flag lands on the right net by
construction.

Idempotent: a location that already has a PWR_FLAG is skipped.

Usage:
  kicad-cli sch erc --format json --severity-all -o out/erc.json <sch>
  python3 tools/add_power_flags.py <sch> out/erc.json [--dry-run]
"""
import json, re, sys, uuid

LIB_SYMBOL = '''\t\t(symbol "power:PWR_FLAG"
\t\t\t(power)
\t\t\t(pin_numbers
\t\t\t\t(hide yes)
\t\t\t)
\t\t\t(pin_names
\t\t\t\t(offset 0)
\t\t\t\t(hide yes)
\t\t\t)
\t\t\t(exclude_from_sim no)
\t\t\t(in_bom no)
\t\t\t(on_board yes)
\t\t\t(property "Reference" "#FLG"
\t\t\t\t(at 0 1.905 0)
\t\t\t\t(hide yes)
\t\t\t\t(effects
\t\t\t\t\t(font
\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(property "Value" "PWR_FLAG"
\t\t\t\t(at 0 3.556 0)
\t\t\t\t(effects
\t\t\t\t\t(font
\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(property "Footprint" ""
\t\t\t\t(at 0 0 0)
\t\t\t\t(hide yes)
\t\t\t\t(effects
\t\t\t\t\t(font
\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(property "Datasheet" ""
\t\t\t\t(at 0 0 0)
\t\t\t\t(hide yes)
\t\t\t\t(effects
\t\t\t\t\t(font
\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(property "Description" "Special symbol for telling ERC where power comes from"
\t\t\t\t(at 0 0 0)
\t\t\t\t(hide yes)
\t\t\t\t(effects
\t\t\t\t\t(font
\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(symbol "PWR_FLAG_0_0"
\t\t\t\t(pin power_out line
\t\t\t\t\t(at 0 0 90)
\t\t\t\t\t(length 0)
\t\t\t\t\t(name "pwr"
\t\t\t\t\t\t(effects
\t\t\t\t\t\t\t(font
\t\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t\t)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t\t(number "1"
\t\t\t\t\t\t(effects
\t\t\t\t\t\t\t(font
\t\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t\t)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t\t(symbol "PWR_FLAG_0_1"
\t\t\t\t(polyline
\t\t\t\t\t(pts
\t\t\t\t\t\t(xy 0 0) (xy 0 1.27) (xy -1.016 1.905) (xy 0 2.54) (xy 1.016 1.905) (xy 0 1.27)
\t\t\t\t\t)
\t\t\t\t\t(stroke
\t\t\t\t\t\t(width 0)
\t\t\t\t\t\t(type default)
\t\t\t\t\t)
\t\t\t\t\t(fill
\t\t\t\t\t\t(type none)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t)
'''

INSTANCE = '''\t(symbol
\t\t(lib_id "power:PWR_FLAG")
\t\t(at {x} {y} 0)
\t\t(unit 1)
\t\t(exclude_from_sim no)
\t\t(in_bom no)
\t\t(on_board yes)
\t\t(dnp no)
\t\t(fields_autoplaced yes)
\t\t(uuid "{u1}")
\t\t(property "Reference" "#FLG{n:02d}"
\t\t\t(at {x} {ylab} 0)
\t\t\t(hide yes)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(property "Value" "PWR_FLAG"
\t\t\t(at {x} {yval} 0)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(property "Footprint" ""
\t\t\t(at {x} {y} 0)
\t\t\t(hide yes)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(property "Datasheet" ""
\t\t\t(at {x} {y} 0)
\t\t\t(hide yes)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(property "Description" ""
\t\t\t(at {x} {y} 0)
\t\t\t(hide yes)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(pin "1"
\t\t\t(uuid "{u2}")
\t\t)
\t\t(instances
\t\t\t(project "EPD-Magnet"
\t\t\t\t(path "/{sheet}"
\t\t\t\t\t(reference "#FLG{n:02d}")
\t\t\t\t\t(unit 1)
\t\t\t\t)
\t\t\t)
\t\t)
\t)
'''

def main():
    sch_path, erc_path = sys.argv[1], sys.argv[2]
    dry = '--dry-run' in sys.argv
    src = open(sch_path).read()
    erc = json.load(open(erc_path))

    coords = []
    for sheet in erc.get('sheets', []):
        for v in sheet.get('violations', []):
            if v['type'] != 'power_pin_not_driven':
                continue
            for it in v.get('items', []):
                p = it.get('pos')
                if p:
                    coords.append((round(p['x'], 4), round(p['y'], 4), it.get('description', '')))

    # dedupe by location
    seen, targets = set(), []
    for x, y, d in coords:
        if (x, y) in seen:
            continue
        seen.add((x, y))
        targets.append((x, y, d))

    # skip any location that already carries a PWR_FLAG
    existing = set()
    for m in re.finditer(r'\(lib_id "power:PWR_FLAG"\)\s*\n\s*\(at ([-\d.]+) ([-\d.]+)', src):
        existing.add((round(float(m.group(1)), 4), round(float(m.group(2)), 4)))
    targets = [t for t in targets if (t[0], t[1]) not in existing]

    print(f"power_pin_not_driven locations: {len(seen)}   new flags to add: {len(targets)}")
    for x, y, d in targets:
        print(f"   ({x}, {y})  {d[:70]}")
    if dry or not targets:
        return

    sheet_uuid = re.search(r'\(uuid "([0-9a-f-]{36})"\)', src).group(1)
    m = re.search(r'\(path "/([0-9a-f-]{36})"', src)
    if m:
        sheet_uuid = m.group(1)

    start = len(re.findall(r'"#FLG\d+"', src)) // 2
    blocks = ''.join(
        INSTANCE.format(x=x, y=y, ylab=round(y + 1.905, 4), yval=round(y + 3.556, 4),
                        u1=uuid.uuid4(), u2=uuid.uuid4(), n=start + i + 1, sheet=sheet_uuid)
        for i, (x, y, _) in enumerate(targets))

    if '(lib_id "power:PWR_FLAG")' not in src:
        i = src.index('\t(lib_symbols\n')
        j = i + len('\t(lib_symbols\n')
        src = src[:j] + LIB_SYMBOL + src[j:]

    # append instances just before the final closing paren of the file
    k = src.rstrip().rfind('\n)')
    src = src[:k + 1] + blocks + src[k + 1:]
    open(sch_path, 'w').write(src)
    print(f"wrote {sch_path}")

if __name__ == '__main__':
    main()
