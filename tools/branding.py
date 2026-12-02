"""Branding for generated drawings, read from karti.yml. One definition, three tools.

The schematic generator, the board generator and the drawing-sheet generator all need the
same company, revision, licence and logo path. Deriving that in each of them is how two
copies of a rule drift apart, which has already cost this project a day; so it lives here.

Nothing in this file names a company. Whose logo and whose name belong on a drawing depends
on whose repository it is, so the values come from `karti.yml` and the asset from
`hardware/brand/`.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def brand():
    """The `brand:` block from karti.yml, plus the product name. Flat keys, no yaml dep."""
    out = {'company': '', 'rev': '', 'licence': '', 'logo': '', 'product': '',
           'date': ''}
    inb = False
    try:
        for line in open(os.path.join(ROOT, 'karti.yml')):
            if line.startswith('brand:'):
                inb = True
                continue
            if inb:
                if line[:1] not in (' ', '\t'):
                    break
                if ':' in line and not line.lstrip().startswith('#'):
                    k, v = line.split(':', 1)
                    out[k.strip()] = v.split('#')[0].strip()
            elif line.startswith('name:'):
                out['product'] = line.split(':', 1)[1].split('#')[0].strip()
    except OSError:
        pass
    return out


def title_block(title, n=1, of=1, generated_from=None):
    """The `(title_block ...)` s-expression KiCad prints bottom-right.

    Identical on the schematic and the board, which is the point: a reader comparing the
    two should not have to work out whether they are the same revision.
    """
    b = brand()
    rows = [b['product'], f'Licence: {b["licence"]}' if b['licence'] else '']
    if generated_from:
        rows.append(f'Generated from {generated_from} - do not hand-edit')
    rows.append(f'Sheet {n} of {of}')
    comments = ''.join(f'\t\t(comment {i} "{v}")\n'
                       for i, v in enumerate([r for r in rows if r], start=1))
    # No "today": generated files must be byte-reproducible, and a date that moves with
    # the clock makes every regeneration a diff. The date is brand.date in karti.yml, a
    # revision date somebody sets; with none, the field is simply absent.
    date = f'\t\t(date "{b["date"]}")\n' if b['date'] else ''
    return (f'\t(title_block\n\t\t(title "{title}")\n{date}'
            f'\t\t(rev "{b["rev"]}")\n\t\t(company "{b["company"]}")\n{comments}\t)\n')
