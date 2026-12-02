"""Board outline and component placement — the reviewable source for the PCB.

Coordinates are BOARD coordinates: x from the board's centre line, y from its BOTTOM edge, y up.
`tools/gen_pcb.py` converts to KiCad's y-down frame at emit time.

The enclosure constraints in `docs/architecture/pcb-constraints.md` are given in ENCLOSURE
coordinates. The board sits centred in the 122 mm envelope, so board_y = enclosure_Y - 2.
"""

BOARD_W, BOARD_H = 65.0, 118.0
THICKNESS = 1.00              # 4 layers; down from the import's 1.766

# --------------------------------------------------------------------------- outline
# 10 mm 45-degree chamfers on three corners as crush zones; the fourth is 6 mm so the board
# cannot be assembled rotated. Mechanical track, PR #4.
CHAMFERS = {'bl': 10.0, 'br': 10.0, 'tl': 10.0, 'tr': 6.0}   # tr is the keying corner

# The panel's ~106 mm FPC folds through here. Enclosure Y 96-99 -> board y 94-97.
FPC_SLOT = dict(x=-20.5, y_lo=94.0, y_hi=97.0, w=14.0)

# Back-shell locating bosses.
# NOTE: pcb-constraints.md gives these at enclosure Y 2.1, which is board y 0.1 - a 5.2 mm hole
# centred 0.1 mm from the board edge, which cannot be right. Placed at board y 6.0 pending the
# mechanical track's correction; flagged in OPEN below.
BOSS_HOLES = [(-20.0, 6.0, 5.2), (20.0, 6.0, 5.2)]

# Battery pocket: 40 x 60 x 4.0 mm cell, co-planar (stack-up Option A).
BATTERY_POCKET = dict(x0=-21.0, x1=21.0, y0=28.0, y1=90.0)

# --------------------------------------------------------------------------- keep-outs
# Magnet pockets intrude 2.0 mm + yoke into the cavity, so nothing taller than 2.0 mm may sit
# under one. Enclosure Y 14/39/64/89 -> board y 12/37/62/87, columns at x +/-26.
# Columns at X +/-26. Do NOT move them inward without checking the battery: the cell
# occupies X +/-20 under the pocket, and a 10 mm magnet at X 22 reaches X 17 - 4 mm over
# the cell, in a space the pocket leaves 2.0 mm of and the cell needs 4.0. That change was
# proposed to clear SW2 and withdrawn when the battery was checked.
#
# UNRESOLVED: the magnet at (26, 37) overlaps SW2 at (27.5, 40). See check_fit.py and
# docs/architecture/pcb-constraints.md - it needs a decision, not a nudge.
MAGNETS = [(sx * 26.0, y) for sx in (-1, 1) for y in (12.0, 37.0, 62.0, 87.0)]
MAGNET_R = 5.5                     # 10 mm disc plus margin

MAGNET_MAX_HEIGHT = 2.0

# 3V3 pads that cannot take a stitching via beside them, and why. gen_pcb places a via
# just outside each 3V3 pad so the pad reaches the In2 plane; where that is impossible the
# generator stops rather than shipping an unconnected supply pad. These two are deliberate:
# both need a fan-out track into open copper first, which is interactive routing, not
# stitching. Anything NOT listed here that cannot be served is a fault, not a decision.
VIA_BY_HAND = {
    ('U1', '45'): 'a 0.25 x 0.875 mm pin on the TPS65185 QFN, boxed in by U1\'s own '
                  'exposed pad and L1 - fan out into open copper, then via',
    ('R7', '2'):  'EPD-side congestion: TP34, C29, C5 and R36 surround it - fan out first',
    ('R3', '2'):  'wedged against the battery pocket wall - no legal via position within '
                  '3x the keep-out once the 0.5 mm copper-to-edge rule is applied to the '
                  'pocket cut-out; fan out away from the pocket, then via',
}


# The ESP32-S3's antenna. Nothing metallic within 15 mm; the steel yoke edge is the binding
# constraint at 18.0 mm (pcb-constraints.md section 3).
ANTENNA_KEEPOUT = dict(x0=-9.0, x1=9.0, y0=112.0, y1=118.0)

# Where a footprint's pads do not describe its real extent. The ESP32 module's pads span only
# 18.66 mm in y because the antenna end is bare, but the body is 25.5 mm - so parts packed on the
# pad box alone would sit physically underneath the module.
# (ref: width, height, cx, cy) in footprint coordinates, KiCad sense.
BODY_OVERRIDE = {
    'IC1': (18.0, 25.5, 0.0, 12.95 - 25.5 / 2),

    # Measured from each footprint's F.CrtYd, which is what the part really occupies.
    # Packing on the pad box alone put test points and capacitors inside all three:
    # 15 of 17 courtyard overlaps were against P1, S3 and IC1. Packing on courtyards
    # everywhere is correct in principle and this board is too dense for it - it left
    # 5 parts unplaced - so the three that matter are named here instead.
    'P1': (11.0, 5.0, 0.0, 0.0),      # battery solder pads: pads 8.1 x 2.2, body 11 x 5
    'S3': (10.0, 8.75, 0.0, 0.0),     # ship-mode slide switch: pads 7.7 x 4.45
    'J3': (10.64, 8.94, 0.0, 0.0),    # USB-C receptacle: pads 9.64 x 6.23
    # A pin header is NOT centred on its origin: pin 1 sits there and the rest run away
    # from it, so a centred box misses half the part. That is why S2 and J2's pad 4 ended
    # up on top of each other.
    'J2': (3.54, 11.16, 0.0, 3.81),   # UART header: pads 1.7 x 9.32, origin at pin 1
    'J1': (12.3, 4.2, 0.0, 0.0),      # panel FPC: pads 11.31 x 2.91
    'D5': (4.1, 2.8, 0.0, 0.0),       # SOD-123: pads 3.6 x 1.7, body and leads wider
}

# --------------------------------------------------------------------------- fixed placement
# (ref, x, y, rotation).  Everything here is fixed by the enclosure or by a design decision;
# everything else is packed into the regions below.
FIXED = {
    # --- set by enclosure openings (pcb-constraints.md section 2)
    'J3':   (0.0, 4.2, 0),         # USB-C, bottom edge, centred
    'SW1':  (27.5, 56.0, 270),     # NEXT   - right side edge, enclosure Y 58
    'SW2':  (27.5, 40.0, 270),     # PREV   - enclosure Y 42
    'S3':   (27.0, 22.0, 270),     # ship-mode slide switch, enclosure Y 24
    'LED1': (-8.0, 13.5, 0),       # status.  NOTE: cannot sit at X 0 - the USB-C body is there
    'LED2': (8.0, 13.5, 0),        # charge

    # --- set by the radio
    'IC1':  (0.0, 104.0, 0),       # pads must clear the pocket top at y 90 AND the top edge       # module centred, antenna end flush with the top edge

    # --- set by the panel FPC
    'J1':   (-20.5, 99.5, 0),      # beside the module, above the FPC slot

    # --- EVT only, no enclosure opening
    # EN sat at y 10, which put its lower pad straight over the left boss hole at
    # (-20, 6) r 2.6 - the hole is drilled through the land and the joint has nothing to
    # wet. Moving it LEFT is not available: the bottom-left 10 mm chamfer cuts the board
    # away at x -28.5 by y 6. Both buttons move up instead, keeping their 10 mm spacing
    # and still clearing the UART header at y 34.
    'S1':   (-24.0, 13.5, 90),     # EN.  TL3342 pads are 8.0 x 4.8, so these need >8.6 apart
    'S2':   (-24.0, 23.5, 90),     # BOOT
    'J2':   (-25.0, 40.0, 0),      # UART header. Pin 1 is at the origin and the rest run
                               # DOWN from it, so pad 4 lands at y 32.4 - at y 34 that put
                               # pad 4 straight through S2. Pad box is offset +3.81 in y, so this
                               # sits clear of S2 at y 16.5

    # --- blocks placed deliberately rather than packed
    'U1':   (19.0, 101.0, 0),      # TPS65185, clear of the module, HV rails still short
    'IC2':  (-15.0, 19.0, 0),      # charger, near USB-C and the cell pads
    'P1':   (2.0, 25.0, 0),        # battery solder pads, at the pocket's bottom edge
    'IC3':  (14.0, 19.0, 0),       # 3V3 LDO
    'IC5':  (19.0, 19.0, 0),       # 1V8 LDO. Was x 20, which put it inside S3's courtyard
                               # once that courtyard was measured rather than guessed.
                               # Centred in the 16.3 -> 22.1 window IC3 and S3 leave it.
    'U3':   (-25.0, 72.0, 90),     # SPI NAND, 0.75 mm tall so it sits happily under a magnet
    'U2':   (26.0, 72.0, 90),      # I/O expander
    'U4':   (-26.0, 55.0, 90),     # level shifter
    'IC4':  (-11.0, 5.0, 0),       # USB ESD, as close to the connector as it will go
}

# --------------------------------------------------------------------------- packing regions
# Everything not in FIXED is shelf-packed into these, in order. A part is only placed in a region
# whose height limit it respects.
REGIONS = [
    dict(name='power',  x0=-30.5, x1=30.5, y0=5.0,  y1=27.5, max_h=None),
    dict(name='epd',    x0=-30.5, x1=30.5, y0=91.0, y1=111.0, max_h=None),
    dict(name='side_l', x0=-30.5, x1=-22.0, y0=28.0, y1=90.0, max_h=MAGNET_MAX_HEIGHT),
    dict(name='side_r', x0=22.0,  x1=30.5, y0=28.0, y1=90.0, max_h=MAGNET_MAX_HEIGHT),
    # Strip between the battery pocket and the EPD block; low parts and test pads only.
    dict(name='mid',    x0=-19.0, x1=19.0, y0=90.8, y1=93.5, max_h=MAGNET_MAX_HEIGHT),
]

# Parts that must go in a named region regardless of packing order.
REGION_HINT = {
    # TPS65185 rail passives belong with the PMIC
    **{r: 'epd' for r in ('L1 L2 D1 D2 D3 D4 C7 C10 C11 C12 C13 C15 C16 C18 C19 C20 C21 C22 '
                          'C23 C24 C25 C26 C27 C28 C30 C31 C32 C33 C34 C40 R10 R11 R12 R13 R14 '
                          'R15 R16 R17 R18 R24 R25 R26 R27 R28 R29 R32 R33 R34').split()},
    **{r: 'power' for r in ('C1 C2 C3 C4 C5 C6 C8 C9 C14 C17 C29 C35 C36 C37 C38 C39 C41 C42 '
                            'C43 C44 D5 Q1 Q2 R1 R2 R5 R6 R7 R8 R9 R19 R20 R21 R22 R23 R35 R36 '
                            'JP1').split()},
}

# --------------------------------------------------------------------------- silk keep-outs
# Areas the packer must leave empty because a LABEL goes there. Silk that has to be read at
# the bench is a feature of the board, not decoration, and nudging a label out of the way of
# a part it was placed next to defeats the point - the UART pin names ended up over R9 and
# R35 because nothing reserved the strip beside the header.
# (x0, y0, x1, y1) in board coordinates.
SILK_KEEPOUT = [
    (-32.0, 29.0, -26.5, 46.0),     # the UART pin-out strip, left of J2
    (-18.0, 11.0, -8.0, 17.0),      # STATUS, clear of the left boss hole
    (8.0, 11.0, 18.0, 17.0),        # CHARGE, clear of the right boss hole
]

# --------------------------------------------------------------------------- silkscreen
# What goes on F.Silkscreen, and nothing else does. Every reference designator and every
# footprint outline lives on F.Fab instead: at 0.6 mm part spacing 176 silk labels cannot
# coexist, and a board covered in R47/C12 is not easier to work on, it is just busier.
#
# The test for a line here is: does someone at the bench, with the board in front of them
# and no schematic open, need it? Button functions, the UART pin-out, the LED meanings,
# which way the ship switch is ON, and the board's own identity.
#
# (x, y, text, size_mm, rotation). BOARD coordinates, same frame as FIXED above.
# Nothing under 1.0 mm: that is the house minimum and the fab's stroke floor, and
# KiCad's own text_height rule flags anything smaller.
SILK = [
    # --- board identity goes on the BACK. All SMD is on the front, so the back is empty -
    # it is the only place on a board this dense with room for a name, a revision and
    # somewhere to write a serial, and it is where someone turns the board over to look.
    (0.0, 60.0, 'KARTI FRAME', 2.0, 0, 'B.SilkS'),
    (0.0, 56.0, 'EPD-MAGNET  rev A', 1.2, 0, 'B.SilkS'),
    (0.0, 52.0, 'S/N', 1.2, 0, 'B.SilkS'),

    # --- the charge and status LEDs
    (-13.0, 14.0, 'STATUS', 1.0, 0, 'F.SilkS'),
    (13.0, 14.0, 'CHARGE', 1.0, 0, 'F.SilkS'),

    # --- side buttons, beside the part they belong to
    (22.0, 56.0, 'NEXT', 1.0, 90, 'F.SilkS'),
    (22.0, 40.0, 'PREV', 1.0, 90, 'F.SilkS'),
    (22.5, 22.0, 'SHIP', 1.0, 90, 'F.SilkS'),
    (30.5, 18.0, 'OFF', 1.0, 90, 'F.SilkS'),
    (30.5, 26.0, 'ON', 1.0, 90, 'F.SilkS'),

    # --- EVT-only controls on the left edge
    (-19.5, 10.0, 'EN', 1.0, 90, 'F.SilkS'),
    (-19.5, 20.0, 'BOOT', 1.0, 90, 'F.SilkS'),

    # --- UART header pin-out. J2 is 1x04 at (-25, 40) and pin 1 is at the ORIGIN with
    # the rest running DOWN from it, so 3V3 is the top pad and GND the bottom one. The
    # first version had this the wrong way round, which would have had someone connect
    # 3V3 to a USB-serial adapter's ground.
    (-29.5, 40.0, '3V3', 1.0, 0, 'F.SilkS'),
    (-29.5, 37.5, 'RX', 1.0, 0, 'F.SilkS'),
    (-29.5, 35.0, 'TX', 1.0, 0, 'F.SilkS'),
    (-29.5, 32.4, 'GND', 1.0, 0, 'F.SilkS'),
    (-26.0, 44.5, 'UART', 1.0, 0, 'F.SilkS'),

    # --- battery pads, so nobody reverses a cell
    (8.5, 27.0, '+', 1.2, 0, 'F.SilkS'),
    (8.5, 23.0, '-', 1.2, 0, 'F.SilkS'),
]


OPEN = [
    "BOSS HOLES: pcb-constraints.md puts them at enclosure Y 2.1, i.e. board y 0.1, which would "
    "centre a 5.2 mm hole 0.1 mm from the board edge. Placed at y 6.0 here. Needs the mechanical "
    "track's real figure.",
    "LED LIGHT PIPE: the LEDs sit on the component side facing back into the cavity, but the "
    "window is on the FRONT face at enclosure Y 2.2. The pipe has to get round the board edge or "
    "through it. Not resolved in either track - raise with mechanical.",
    "LED WINDOW X: the enclosure puts the status window at X 0, but the USB-C body occupies the "
    "bottom centre of the board. LEDs are at x +/-8 instead, so the window has to move with them "
    "or run two pipes. Raise with mechanical.",
    "FPC SLOT X: the mechanical track gave the slot's Y but not its X. Placed at x -15 to line up "
    "with J1, which puts the panel's tail off-centre. Confirm that suits the fold.",
    "Density is 38.2 % of the usable area (1936 mm2 of courtyard against 5066 mm2), so the 42 x 62 "
    "pocket stays and the cell need not shrink. The mechanical track's 46 % estimate was "
    "conservative - most of the new parts are 0402 test pads.",
]
