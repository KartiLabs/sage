#!/usr/bin/env python3
"""Prove the design tables still reproduce the committed drawing, without overwriting it.

Gate 5 has been dark since the sheets became hand-owned. The reason was real: the only way
it knew to check was to run the generator, and the generator overwrites all three sheets.
So the choice looked like "lose the hand work" or "check nothing", and check-nothing won.

It is a false choice. Regenerate into a COPY of the repo and compare. The committed sheets
are never touched, and we learn the thing actually worth knowing: whether the tables and
the drawing still agree, and whether layout.py still describes the composition.

What this gates:
  1. the generator runs at all, exit 0 - which now includes "layout.py matches the drawing"
  2. the regenerated netlist is connectivity-identical to the committed one

What it deliberately does NOT gate: byte-equality of the sheets. The committed files are
hand-owned and post-processed (add_power_flags.py rewrites in_bom), so they will never be
byte-identical to a fresh generation, and demanding it would make this fail forever for a
reason nobody can act on. Connectivity is the property that matters and it is exact.

Usage:  python3 -I tools/check_regen.py hardware/EPD-Magnet.kicad_sch
Set KICAD_CLI to override how kicad-cli is found.
"""
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def kicad_cli():
    env = os.environ.get('KICAD_CLI')
    if env:
        return env
    found = shutil.which('kicad-cli')
    if found:
        return found
    mac = '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
    if os.path.exists(mac):
        return mac
    sys.exit('kicad-cli not found. Put it on PATH or set KICAD_CLI.')


def run(cmd, cwd=None):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)


def main(committed):
    cli = kicad_cli()
    fails = []
    with tempfile.TemporaryDirectory(prefix='sage-regen-') as tmp:
        work = os.path.join(tmp, 'repo')
        # copy_function=copy keeps this fast and drops metadata we do not need; the point
        # is a throwaway tree the generator may scribble on.
        shutil.copytree(ROOT, work, ignore=shutil.ignore_patterns(
            '.git', 'out', '__pycache__', '*.pyc'))

        r = run([sys.executable, '-I', 'tools/gen_schematic.py', '--force'], cwd=work)
        print(r.stdout[-1500:] if r.stdout else '(generator printed nothing)')
        if r.returncode != 0:
            # A generator that CRASHES leaves the files untouched, which looks exactly
            # like "nothing drifted" to anything that only compares files afterwards.
            # That is why this checks the exit code first and says what it said.
            fails.append(f'the generator exited {r.returncode}. Until it runs, nothing '
                         f'below was measured.\n' + (r.stderr or '').strip()[-800:])
            return report(fails)

        regen = os.path.join(work, 'hardware', 'EPD-Magnet.kicad_sch')
        a, b = os.path.join(tmp, 'committed.net'), os.path.join(tmp, 'regen.net')
        for src, dst in ((os.path.join(ROOT, committed), a), (regen, b)):
            e = run([cli, 'sch', 'export', 'netlist', '-o', dst, src])
            if e.returncode != 0 or not os.path.exists(dst):
                fails.append(f'could not export a netlist from {src}: '
                             f'{(e.stderr or e.stdout).strip()[-300:]}')
        if fails:
            return report(fails)

        d = run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'netlist_diff.py'), a, b])
        print(d.stdout)
        if d.returncode != 0 or 'IDENTICAL connectivity' not in d.stdout:
            fails.append('the regenerated schematic does NOT have the same connectivity as '
                         'the committed one. Either the design tables have moved without '
                         'the drawing, or the drawing was edited by hand without the '
                         'tables. The diff above names every net.')
    return report(fails)


def report(fails):
    if fails:
        print()
        for f in fails:
            print(f'  FAIL: {f}')
        sys.exit(1)
    print('  the design tables reproduce the committed drawing, and layout.py describes '
          'the composition it draws.')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('usage: check_regen.py <hardware/EPD-Magnet.kicad_sch>')
    main(sys.argv[1])
