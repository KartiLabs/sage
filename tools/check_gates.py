"""The checks that must pass before a schematic change is reviewable. Exits non-zero.

These are the ones that have actually caught defects on this project, and none of them is
ERC's error count. Every short produced here so far - a 0R jumper across itself, a collapsed
thermistor divider, n_TS into n_TS_PANEL, n_BOOT into GND, GND into ADC_BATT - was either
invisible to ERC or reported by it as a WARNING, under a summary line reading zero errors.

Usage:  python3 -I tools/check_gates.py out/erc.json out/sage.net
"""
import json
import re
import subprocess
import sys
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ERC severities KiCad calls warnings that are really errors for us. A merged net is a short,
# whatever the report grades it.
FATAL_WARNINGS = {'multiple_net_names'}


def schematic_source():
    """'generated' (the tool owns the .kicad_sch) or 'hand' (a person does)."""
    for line in open(os.path.join(ROOT, 'karti.yml')):
        m = re.match(r'\s+schematic_source:\s*(\w+)', line)
        if m:
            return m.group(1)
    return 'generated'


def main():
    erc_path, net_path = sys.argv[1], sys.argv[2]
    fails = []

    # 1. The committed sheets must match the design tables. UUIDs are deterministic, so a
    #    regeneration with no source change is a byte-for-byte no-op; anything else means the
    #    .kicad_sch was hand-edited or the tables moved without the drawing being rebuilt.
    #    Hash the files, do not read git status: a sheet that was ALREADY modified shows the
    #    same status line before and after, so the drift would go unnoticed.
    def sheet_hashes():
        import hashlib
        hw = os.path.join(ROOT, 'hardware')
        return {f: hashlib.sha256(open(os.path.join(hw, f), 'rb').read()).hexdigest()
                for f in sorted(os.listdir(hw)) if f.endswith('.kicad_sch')}

    if schematic_source() == 'hand':
        print('schematic_source: hand - the sheets are a person\'s work, so they are NOT '
              'regenerated or compared against the generator. Everything else still runs; '
              'gate 3 (netlist against the design tables) is what guards them now.')
    else:
        before = sheet_hashes()
        gen = subprocess.run([sys.executable, '-I', 'tools/gen_schematic.py'],
                             cwd=ROOT, capture_output=True, text=True)
        if gen.returncode != 0:
            # Without this the gate is blind in the worst way: a generator that CRASHES
            # leaves the sheets untouched, which looks exactly like "no drift".
            fails.append('tools/gen_schematic.py failed to run:\n'
                         + (gen.stderr or gen.stdout).strip()[-800:])
        changed = [f for f, h in sheet_hashes().items() if before.get(f) != h]
        if changed:
            fails.append('these sheets do not match the design tables - regenerating '
                         'changed them, so they were hand-edited or the tables moved '
                         'without a rebuild: ' + ', '.join(changed))

    # 1b. And prove the output does not depend on WHEN it was generated. A title-block date
    #     taken from the clock made every regeneration a diff, and the drift check above
    #     only noticed once the day rolled over - it passed on the laptop and failed in CI
    #     four hours later. Generate again in a timezone a day ahead and compare.
        mid = sheet_hashes()
        env = dict(os.environ, TZ='Pacific/Kiritimati')       # UTC+14
        subprocess.run([sys.executable, '-I', 'tools/gen_schematic.py'],
                       cwd=ROOT, capture_output=True, text=True, env=env)
        moved = [f for f, h in sheet_hashes().items() if mid.get(f) != h]
        if moved:
            fails.append('the generated sheets change with the CLOCK, so they can never '
                         'match what is committed: ' + ', '.join(moved)
                         + '. A drawing date is a revision date, not the run time.')

    # 2. ERC, with merged nets treated as errors rather than warnings.
    erc = json.load(open(os.path.join(ROOT, erc_path)))
    # FATAL_WARNINGS only works if the report CONTAINS warnings. Exported with
    # --severity-error alone it cannot, and this gate would have reported a clean ERC
    # while the merged-net rule it exists for found nothing to read.
    inc = erc.get('included_severities')
    if inc is not None and 'warning' not in [str(x).lower() for x in inc]:
        fails.append(f'{erc_path} was exported without warnings (severities: {inc}), so '
                     f'the {sorted(FATAL_WARNINGS)} rule had nothing to read. Re-export '
                     f'with --severity-warning.')
    bad = [v for s in erc.get('sheets', []) for v in s.get('violations', [])
           if v['severity'] == 'error' or v['type'] in FATAL_WARNINGS]
    for v in bad:
        fails.append(f"ERC {v['severity']} {v['type']}: {v.get('description', '')[:120]}")

    # 3. The netlist against the design tables, pin for pin. This is the check that has found
    #    what ERC did not.
    r = subprocess.run([sys.executable, '-I', 'tools/verify_netlist.py', net_path],
                       cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0 or 'netlist matches the design tables' not in r.stdout:
        fails.append('netlist does not match the design tables:\n' + r.stdout.strip())

    # 4. Each design table's own self-consistency.
    design = os.path.join(ROOT, 'hardware/design')
    for f in sorted(os.listdir(design)):
        if not f.startswith('sheet'):
            continue
        r = subprocess.run([sys.executable, '-I', 'tools/check_sheet.py',
                            f'hardware/design/{f}'], cwd=ROOT, capture_output=True, text=True)
        if r.returncode != 0 or 'problems: 0' not in r.stdout:
            # splitlines()[-1] on an empty stdout raises IndexError, so a check_sheet that
            # CRASHED killed this gate with a traceback instead of naming the sheet.
            tail = (r.stdout.strip() or r.stderr.strip() or '(no output)').splitlines()[-1]
            fails.append(f'{f}: ' + tail)

    # 4b. Every land pattern clears itself and matches its symbol. A footprint whose
    #     exposed pad touches the signal pads is a dead part, and nothing upstream of the
    #     board can see it: it is geometry, not connectivity.
    r = subprocess.run([sys.executable, '-I', 'tools/check_footprints.py', net_path],
                       cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        fails.append('footprints:\n' + r.stdout.strip())

    # 5. The drawing-quality numbers the generator reports. These are the ones worth zero;
    #    "parts not adjacent to their pin" deliberately is not among them.
    #
    #    This gate went hollow and said nothing about it. gen_schematic.py now REFUSES to
    #    run on hand-owned sheets - it exits 1 and writes the refusal to stderr - so
    #    r.stdout was empty, no line matched, no failure was appended, and the suite
    #    printed "all schematic gates passed" having measured none of this. A gate that
    #    cannot run has to say so; silence is the one thing it must never do.
    r = subprocess.run([sys.executable, '-I', 'tools/gen_schematic.py'],
                       cwd=ROOT, capture_output=True, text=True)
    metrics = [line for line in r.stdout.splitlines()
               if 'runs off the' in line or 'hiding a short' in line
               or 'block boxes that overlap' in line]
    if schematic_source() == 'hand':
        print('gate 5: PARTLY MEASURED. gen_schematic refuses to run on hand-owned sheets, '
              'so sheet overflow, text hiding a short and block-box overlap are still not '
              'checked by anything here - read the PDF for those. Label crowding, duplicate '
              'block titles, internal net names on the drawing and double-bordered notes ARE '
              'measured, by tools/check_readability.py, which runs as its own CI step. '
              'Spec and the rules neither tool covers: '
              'docs/architecture/schematic-readability.md.')
    elif r.returncode != 0:
        fails.append('gate 5 could not run gen_schematic.py (exit '
                     f'{r.returncode}), so the drawing-quality numbers were not '
                     'measured:\n' + (r.stderr or r.stdout).strip()[-400:])
    elif not metrics:
        fails.append('gate 5 ran gen_schematic.py but found none of the drawing-quality '
                     'lines it checks. Either the generator stopped reporting them or '
                     'this gate is reading for text that no longer exists - it is not '
                     'evidence of a clean drawing either way.')
    else:
        for line in metrics:
            if 'runs off the' in line or 'hiding a short' in line:
                fails.append(line.strip().lstrip('! '))
            if "block boxes that overlap" in line:
                n = int(line.split(':')[1].split()[0])
                if n:
                    fails.append(f'{n} block boxes overlap another block box')

    if fails:
        print('FAILED\n')
        for f in fails:
            print(f'  - {f}')
        return 1
    print('all schematic gates passed')
    return 0


if __name__ == '__main__':
    sys.exit(main())
