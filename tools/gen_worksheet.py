"""Generate the KiCad drawing sheet (title block frame) for this product.

The frame is the same on the schematic and on the board, so it is generated once from
`karti.yml` and pointed at by the project file. It carries the company wordmark, the
title-block fields, and - when `brand.logo` names a PNG that exists - that logo bitmap.

Deliberately NOT in the design agent. Whose logo belongs on a drawing depends on whose
repository it is; the agent carries the mechanism, the product carries the asset. Anyone
who forks this board gets a frame they can rebrand by replacing one PNG and one line of
karti.yml, which is the point of publishing the sources.

    python3 -I tools/gen_worksheet.py
"""
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import branding  # noqa: E402

OUT = os.path.join(ROOT, 'hardware', 'karti.kicad_wks')
LOGO_MAX_MM = 32.0          # fits the 48 x 12 mm cell at 3:1 without touching its rules


def png_size(path):
    """Width and height in pixels, straight out of the IHDR. No image library needed."""
    with open(path, 'rb') as f:
        head = f.read(24)
    if head[:8] != b'\x89PNG\r\n\x1a\n':
        raise SystemExit(f'{path} is not a PNG')
    return struct.unpack('>II', head[16:24])


def logo_block(b):
    """The bitmap element, or nothing when no logo has been supplied.

    A missing logo is not an error: the frame falls back to the wordmark in text, which
    is what these drawings carry today. It IS reported, so nobody assumes it is there.
    """
    rel = b.get('logo')
    if not rel:
        return '', 'no brand.logo set in karti.yml'
    path = os.path.join(ROOT, rel)
    if not os.path.exists(path):
        return '', f'{rel} not present - drawings carry the wordmark in text instead'
    w, h = png_size(path)
    # KiCad's bitmap scale is relative to 300 dpi. Fit the logo to LOGO_MAX_MM wide.
    scale = (LOGO_MAX_MM / 25.4 * 300.0) / w
    # pngdata is SPACE-SEPARATED HEX in (data "...") lines, not base64. Written as base64
    # the whole bitmap silently fails to draw: the frame renders, the cell is just empty.
    raw = open(path, 'rb').read()
    hexb = ['%02X' % b for b in raw]
    lines = '\n'.join(
        '\t\t\t(data "' + ' '.join(hexb[i:i + 24]) + '")'
        for i in range(0, len(hexb), 24))
    return (f'\t(bitmap\n\t\t(name "logo")\n\t\t(pos 24 28 rbcorner)\n'
            f'\t\t(scale {scale:.6f})\n\t\t(pngdata\n{lines}\n\t\t)\n\t)\n',
            f'{rel} embedded, {w}x{h} px drawn {LOGO_MAX_MM:g} mm wide')


def main():
    b = branding.brand()
    logo, note = logo_block(b)
    # With a logo in the cell beside it, the company name set large in text as well is the
    # same thing twice. Without one, the name IS the branding, so it takes the big line.
    if logo:
        head = ('\t(tbtext "%C0" (name "project") (pos 106 29 rbcorner)\n'
                '\t\t(font bold (size 3.2 3.2)) (justify left))\n'
                f'\t(tbtext "{b["company"]}" (name "company") (pos 106 24.5 rbcorner)\n'
                '\t\t(font (size 1.5 1.5)) (justify left))')
    else:
        head = (f'\t(tbtext "{b["company"]}" (name "company") (pos 106 29 rbcorner)\n'
                '\t\t(font bold (size 3.2 3.2)) (justify left))\n'
                '\t(tbtext "%C0" (name "project") (pos 106 25 rbcorner) (justify left))')
    # Positions are from the bottom-right corner (rbcorner), in mm, as KiCad wants them.
    body = f'''\t(setup
\t\t(textsize 1.5 1.5)
\t\t(linewidth 0.15)
\t\t(textlinewidth 0.15)
\t\t(left_margin 10)
\t\t(right_margin 10)
\t\t(top_margin 10)
\t\t(bottom_margin 10)
\t)
\t(rect (comment "title block") (start 110 34 rbcorner) (end 0 0 rbcorner) (linewidth 0.2))
\t(line (start 110 22 rbcorner) (end 0 22 rbcorner))
\t(line (start 110 16 rbcorner) (end 0 16 rbcorner))
\t(line (start 110 10 rbcorner) (end 0 10 rbcorner))
\t(line (start 110 5 rbcorner) (end 0 5 rbcorner))
\t(line (start 48 22 rbcorner) (end 48 34 rbcorner))
{head}
\t(tbtext "%T" (name "title") (pos 106 19 rbcorner)
\t\t(font bold (size 2.2 2.2)) (justify left))
\t(tbtext "%F" (name "file") (pos 106 13 rbcorner) (font (size 1.3 1.3)) (justify left))
\t(tbtext "Rev %R" (name "rev") (pos 106 7.5 rbcorner) (font bold) (justify left))
\t(tbtext "%D" (name "date") (pos 4 7.5 rbcorner) (justify right))
\t(tbtext "%C1" (name "licence") (pos 106 2.5 rbcorner) (font (size 1.3 1.3)) (justify left))
\t(tbtext "%C3" (name "note") (pos 38 2.5 rbcorner) (font italic (size 1.2 1.2)) (justify right))
{logo}'''
    open(OUT, 'w').write(
        '(kicad_wks\n\t(version 20220228)\n\t(generator "karti_gen_worksheet")\n'
        f'{body})\n')
    print(f'wrote {os.path.relpath(OUT, ROOT)}')
    print(f'  company : {b["company"]}')
    print(f'  logo    : {note}')


if __name__ == '__main__':
    main()
