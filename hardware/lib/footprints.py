"""Pad data for the Karti footprint library — the reviewable source.

Same contract as `symbols.py`: this table is what you check against a datasheet, and
`tools/gen_footprints.py` renders it into `Karti.pretty/`. Do not edit the generated files.

A wrong land pattern is the most expensive mistake on a board — the part does not solder, and you
find out at EVT with everything else already populated. So each entry records **where its geometry
came from**, and `source` is one of:

  'vendor'  — transcribed from the manufacturer's own recommended land pattern. Trust it.
  'derived' — computed from published package dimensions using IPC-style rules. Legitimate, but it
              is our arithmetic, not theirs. Check one against a real part before fab.
  'karti'   — our own design, answerable to nobody else's drawing.

Pads: (number, x, y, width, height). SMD rect on F.Cu/F.Paste/F.Mask unless noted.
"""

FOOTPRINTS = {}

# ---------------------------------------------------------------- BQ24040, TI DSQ (WSON-10 2x2)
# Transcribed from TI SLUS941H "LAND PATTERN EXAMPLE", drawing DSQ0010A:
#   10X (0.2) pad width, 10X (0.5) pad length, 8X (0.4) pitch,
#   (1.9) across the rows outer-edge to outer-edge, EP (0.9) x (1.5).
# Row centres therefore sit at +/- (1.9 - 0.5)/2 = +/- 0.70.
# Pins 1-5 down the left, 6-10 up the right, counterclockwise from the pin-1 index.
FOOTPRINTS['TI_DSQ_WSON-10-1EP_2x2mm_P0.4mm'] = dict(
    source='vendor',
    reference='https://www.ti.com/lit/ds/symlink/bq24040.pdf  (SLUS941H, drawing DSQ0010A)',
    descr='WSON-10 2x2mm, 0.4mm pitch, exposed pad 0.9x1.5mm. TI DSQ package, land pattern per datasheet',
    tags='WSON SON DSQ BQ24040',
    body=(2.0, 2.0),
    courtyard=(3.0, 2.6),
    pads=(
        [(str(n), -0.70, round(0.8 - 0.4 * i, 3), 0.5, 0.2) for i, n in enumerate([1, 2, 3, 4, 5])] +
        [(str(n), 0.70, round(-0.8 + 0.4 * i, 3), 0.5, 0.2) for i, n in enumerate([6, 7, 8, 9, 10])] +
        [('11', 0.0, 0.0, 0.9, 1.5)]
    ),
    ep_vias=('11', 0.3, 4),            # thermal vias under the exposed pad: pitch, count
)

# ---------------------------------------------------------------- battery solder pads
# Our own design. Three keyed pads for the cell's flying leads: B+, NTC, B-.
# Deliberately not a connector - the JST it replaces was ~6.0 mm tall against a 4.3 mm cavity,
# the tallest part on the board. R-24 needs the NTC, hence three conductors rather than two.
# Keying: B+ is a 2.2 mm round pad, the other two are 2.0 mm square, so a lead soldered to the
# wrong pad is visible rather than merely wrong.
FOOTPRINTS['Batt_Pads_3P_Keyed'] = dict(
    source='karti',
    reference='Karti Labs; cell leads soldered direct. See docs/architecture/stack-up.md',
    descr='Three keyed solder pads for a Li-ion cell: B+ (round), NTC, B- (square). No connector',
    tags='battery solder pad li-ion NTC',
    body=(10.0, 4.0),
    courtyard=(11.0, 5.0),
    pads=[
        ('1', -3.0, 0.0, 2.2, 2.2),    # B+   round, see round_pads
        ('2',  0.0, 0.0, 2.0, 2.0),    # NTC
        ('3',  3.0, 0.0, 2.0, 2.0),    # B-
    ],
    round_pads=['1'],
    silk_text=[('B+', -3.0, -2.2), ('T', 0.0, -2.2), ('B-', 3.0, -2.2)],
)

# ---------------------------------------------------------------- Wuerth WE-LQS 4018 inductor
# Transcribed from Wuerth's own "Recommended land pattern" drawing in the WE-LQS 4018 datasheet:
#   pad 1.2 wide x 3.7 tall, 1.9 between the inner edges.
# Pad centres therefore at +/- (1.9 + 1.2) / 2 = +/- 1.55.
# KiCad stock has several 4018 patterns (Bourns 1.5x3.6 at +/-1.525, Cenker 1.7x3.7 at +/-1.35,
# Changjiang 1.1x3.7 at +/-1.5) - all close, none the same. Substituting one would have been a guess.
FOOTPRINTS['L_Wuerth_WE-LQS_4018'] = dict(
    source='vendor',
    reference='https://www.farnell.com/datasheets/1832882.pdf  (Wuerth WE-LQS 4018, recommended land pattern)',
    descr='Wuerth WE-LQS 4018 shielded power inductor, 4.0x4.0x1.8mm. Land pattern per datasheet',
    tags='inductor power shielded Wuerth WE-LQS 4018',
    body=(4.0, 4.0),
    courtyard=(5.3, 5.0),
    pads=[
        ('1', -1.55, 0.0, 1.2, 3.7),
        ('2',  1.55, 0.0, 1.2, 3.7),
    ],
)

# ---------------------------------------------------------------- Panasonic AXE544127
# Panasonic's numbering for the A4S family is SEQUENTIAL ALONG EACH ROW, not odd/even alternating:
#
#     row A (y = -1.2):   pin  1 at x = +4.2  ...  pin 22 at x = -4.2
#     row B (y = +1.2):   pin 23 at x = +4.2  ...  pin 44 at x = -4.2
#
# so pin 1 and pin 23 face each other across the connector.
#
# Established from an Ultra Librarian package for the 40-pin AXE540127 (pins 1-20 on one row,
# 21-40 on the other) and cross-checked against Panasonic's own dimension table in ACCTB7E:
#   40 pins: 19 gaps x 0.4 = 7.60 = published B(40).   44 pins: 21 x 0.4 = 8.40 = published B(44).
#   40-pin mounting tabs at +/-4.80 give a 9.60 span against A(40) = 10.50, a 0.90 difference;
#   the same difference against A(44) = 11.30 puts the 44-pin tabs at +/-5.20.
# Two independent numbers from Panasonic's own catalogue agree with the geometry, which is why
# extrapolating 40 -> 44 pins is arithmetic rather than a guess.
#
# THIS MEANS THE IMPORTED ALTIUM FOOTPRINT WAS WRONG. It placed odd pins on one row and even on
# the other, which is a different physical arrangement entirely - not a row swap but a scramble.
# See docs/dfm/schematic-review.md.
#
# Still wanted for final confirmation: the Ultra Librarian (or Panasonic) package for AXE544127
# itself rather than the 40-pin sibling.
FOOTPRINTS['Panasonic_AXE544127_44P_0.4mm'] = dict(
    source='derived',
    reference='Ultra Librarian AXE540127 (40-pin sibling) + Panasonic ACCTB7E dimension table A/B',
    descr='Panasonic AXE544127 44-pin 0.4mm board-to-FPC socket. Pins 1-22 row A, 23-44 row B, '
          'pin 1 and pin 23 facing. Extrapolated from the 40-pin package, cross-checked against A and B',
    tags='connector FPC Panasonic A4S AXE544127 44pin',
    body=(11.3, 2.5),
    courtyard=(12.3, 4.2),
    pads=(
        [(str(n), round(4.2 - 0.4 * (n - 1), 3), -1.2, 0.254, 0.508) for n in range(1, 23)] +
        [(str(n), round(4.2 - 0.4 * (n - 23), 3), 1.2, 0.254, 0.508) for n in range(23, 45)] +
        [('45', -5.2, -0.99, 0.9144, 0.9144), ('46', 5.2, -0.99, 0.9144, 0.9144),
         ('47', -5.2, 0.99, 0.9144, 0.9144), ('48', 5.2, 0.99, 0.9144, 0.9144)]
    ),
    silk_text=[('1', 4.9, -2.1)],
)
