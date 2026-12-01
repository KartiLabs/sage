#!/usr/bin/env python3
"""Annotate unannotated symbols (references ending in '?') in a KiCad 10 schematic.

The Altium import left every power-port symbol as '#PWR?'. KiCad's CLI has no annotate
command, so this does it as a text edit: each top-level symbol block whose Reference ends
in '?' gets the next free number for its prefix, rewritten in both the Reference property
and the instances path.

Idempotent: already-annotated symbols are left alone.

Usage: python3 tools/annotate_power.py hardware/EPD-Magnet.kicad_sch [--dry-run]
"""
import re, sys

def top_level_blocks(src, tag):
    """Yield (start, end) of each '\\t(<tag>\\n' block at one tab of indent."""
    for m in re.finditer(r'\n\t\(' + tag + r'\n', src):
        i = m.start() + 1
        depth = 0
        for j in range(i, len(src)):
            if src[j] == '(':
                depth += 1
            elif src[j] == ')':
                depth -= 1
                if depth == 0:
                    yield i, j + 1
                    break

def main():
    path = sys.argv[1]
    dry = '--dry-run' in sys.argv
    src = open(path).read()

    blocks = list(top_level_blocks(src, 'symbol'))

    # Highest number already used per prefix, so re-runs don't collide.
    used = {}
    for a, b in blocks:
        m = re.search(r'\(property "Reference" "([^"]*?)(\d+)"', src[a:b])
        if m:
            used[m.group(1)] = max(used.get(m.group(1), 0), int(m.group(2)))

    edits, counts = [], {}
    for a, b in blocks:
        blk = src[a:b]
        m = re.search(r'\(property "Reference" "([^"]*)\?"', blk)
        if not m:
            continue
        prefix = m.group(1)
        used[prefix] = used.get(prefix, 0) + 1
        new = f'{prefix}{used[prefix]:02d}'
        old = f'{prefix}?'
        # Only the two places the reference appears inside this block.
        nb = blk.replace(f'(property "Reference" "{old}"', f'(property "Reference" "{new}"')
        nb = nb.replace(f'(reference "{old}")', f'(reference "{new}")')
        if nb != blk:
            edits.append((a, b, nb))
            counts[prefix] = counts.get(prefix, 0) + 1

    for prefix, n in sorted(counts.items()):
        print(f"  {prefix}? -> {prefix}NN : {n} symbols")
    print(f"total annotated: {sum(counts.values())}")

    if dry or not edits:
        return
    for a, b, nb in reversed(edits):        # reverse so offsets stay valid
        src = src[:a] + nb + src[b:]
    open(path, 'w').write(src)
    print(f"wrote {path}")

if __name__ == '__main__':
    main()
