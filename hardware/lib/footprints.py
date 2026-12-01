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
# NOT AUTHORED. Panasonic publishes no recommended land pattern for the A4S series in ACCTB7E,
# and their datasheet states the part carries no top-bottom or left-right orientation marking -
# so neither the pattern nor the pad-1 position can be established from public documents.
#
# This is the connector where getting it wrong destroys panels (see schematic-redraw-plan.md 4),
# so a derived-from-outline guess is not good enough. It needs Panasonic's CAD data.
#
# Until then J1 has no footprint and the board cannot be laid out. That is the correct state:
# an absent footprint stops work, a plausible wrong one does not.
