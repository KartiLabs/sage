#!/usr/bin/env python3
"""Build a netlist from the sheet design tables, so it can be diffed against the import.

This answers "did the transcription change anything I did not intend?" before a single schematic
file is generated. Emits the same kicadsexpr shape tools/netlist_diff.py reads.

Usage: python3 tools/sheets_to_netlist.py out.net hardware/design/sheet*.py
"""
import importlib.util, os, sys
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




def load(path):
    m = _load_source(os.path.basename(path)[:-3], path)
    return m


def main():
    out, paths = sys.argv[1], sys.argv[2:]
    nets = defaultdict(set)
    for p in paths:
        sh = load(p)
        for key, net in sh.NETS.items():
            if net is None:
                continue
            ref, pin = key.rsplit('.', 1)
            nets[net].add((ref, pin))
        # test points and rail jumpers are real connections too
        for ref, net in getattr(sh, 'TEST_POINTS', []):
            nets[net].add((ref, '1'))
        for ref, up, down in getattr(sh, 'RAIL_JUMPERS', []):
            nets[up].add((ref, '1'))
            nets[down].add((ref, '2'))

    with open(out, 'w') as f:
        f.write('(export (version "E")\n  (nets\n')
        for i, (name, pins) in enumerate(sorted(nets.items()), 1):
            f.write(f'    (net\n      (code "{i}")\n      (name "{name}")\n')
            for ref, pin in sorted(pins):
                f.write(f'      (node\n        (ref "{ref}")\n        (pin "{pin}")\n'
                        f'        (pintype "passive")\n      )\n')
            f.write('    )\n')
        f.write('  )\n)\n')
    print(f"{out}: {len(nets)} nets, {sum(len(v) for v in nets.values())} pin connections")


if __name__ == '__main__':
    main()
