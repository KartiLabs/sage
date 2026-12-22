"""Board outline and component placement — the reviewable source for the PCB.

Coordinates are BOARD coordinates: x from the board's centre line, y from its BOTTOM edge, y up.
`tools/gen_pcb.py` converts to KiCad's y-down frame at emit time.

The enclosure constraints in `docs/architecture/pcb-constraints.md` are given in ENCLOSURE
coordinates. The board sits centred in the 122 mm envelope, so board_y = enclosure_Y - 2.

X FLIPS BETWEEN THE TWO. Board x is seen looking at the parts (F.Cu); enclosure X is seen
looking at the display. The parts face the back, so the board goes in turned over and
enclosure_X = -board_x. 'right' in this file is the board's right, the owner's LEFT.
"""

BOARD_W, BOARD_H = 65.0, 118.0
THICKNESS = 1.00              # 4 layers; down from the import's 1.766

# --------------------------------------------------------------------------- outline
# 10 mm 45-degree chamfers on three corners as crush zones; the fourth is 6 mm so the board
# cannot be assembled rotated. Mechanical track, PR #4.
CHAMFERS = {'bl': 10.0, 'br': 10.0, 'tl': 10.0, 'tr': 6.0}   # tr is the keying corner

# The panel's tail comes up behind the display on the bare side of the board, goes through this
# slot and turns back DOWN onto J1. The slot is ABOVE J1 on purpose: the connector is on the face
# of the tail that ends up toward the board, and only a turn back down keeps it that way. Going on
# up from a slot below J1, as this did until 2026-12-22, presents the wrong face.
# 9 mm wide: the tail is under 7 mm there. 3 mm tall: the stiffened connector end goes through it.
FPC_SLOT = dict(x=23.7, y_lo=99.8, y_hi=102.8, w=9.0)

# Where the ribbon ends up, worked out from E Ink's drawing (which stays out of this repo).
# Checked by tools/check_fit.py. docs/architecture/pcb-constraints.md section 12.
RIBBON = dict(
    x=23.6,             # the tail cannot shift sideways, so J1's x IS this number
    x_tol=0.5,
    usable=111.1,       # mm of tail to the middle of the connector, once round the display's edge
    start_y=1.5,        # board y where that length starts
    turn=3.0,           # through the board and round
    slack=(1.0, 4.0),   # spare length allowed; it sits as a slightly taller loop at the slot
    min_turn_down=7.5,  # slot edge to J1 centre: half the stiffened end, plus room to bend
)

# Back-shell locating bosses.
# NOTE: pcb-constraints.md gives these at enclosure Y 2.1, which is board y 0.1 - a 5.2 mm hole
# centred 0.1 mm from the board edge, which cannot be right. Placed at board y 6.0 pending the
# mechanical track's correction; flagged in OPEN below.
BOSS_HOLES = [(-20.0, 6.0, 5.2), (20.0, 6.0, 5.2)]

# Battery pocket: 40 x 60 x 4.0 mm cell, co-planar (stack-up Option A).
BATTERY_POCKET = dict(x0=-21.0, x1=21.0, y0=28.0, y1=90.0)

def to_enclosure(x, y):
    """Board coordinates to enclosure coordinates: turned over, and 2 mm up."""
    return -x, y + 2.0


# --------------------------------------------------------------------------- edge mounts
# A part on a board edge carries two facts a footprint does not: which way it ACTUATES or
# MATES, and how far that face has to REACH. Nothing in a .kicad_mod says either -
# SW_SPST_TL3342's F.Fab is symmetric in both axes - so a switch aimed at the middle of the
# board passes every geometric check there is. It did, until Ty looked at the render.
#
# The board sits inside the enclosure envelope: X +/-35.0 against a 65.0 mm board, and
# board_y = enclosure_Y - 2. So the outer surface is GAP mm beyond the board edge.
ENCLOSURE = dict(
    gap_x=2.5,      # board edge (x +/-32.5) to the enclosure's outer surface
    gap_y=2.0,      # board edge (y 0 / 118) to the outer surface
    wall=1.5,       # side-wall thickness. OPEN with the mechanical track: constraints
                    # item 2 states a 1.0 mm FRONT bezel wall and the side wall has never
                    # been given. 1.5 mm assumed here; if it moves, button reach moves.
)

# ref -> what the part has to reach, and with which face.
#   edge   : which board edge it serves
#   face   : the outermost point of the actuating / mating face, in FOOTPRINT coordinates,
#            read off the manufacturer drawing or the footprint's own F.Fab - not guessed
#   reach  : (min, max) millimetres BEYOND the board edge that face must land in
#   why    : so the next person knows what the window is protecting
#
# Pads are a different constraint and stay the other side of the line: validate_pads()
# keeps every pad ON the board, this table pushes the BODY off it. Conflating the two is
# what put a USB-C mouth 0.5 mm inside the outline and called it correct.
EDGE_MOUNT = {
    'J3': dict(edge='bottom', face=(0.0, 3.675), reach=(0.8, 1.6),
               why='USB-C mouth. Must clear the enclosure wall so a plug seats, and must '
                   'not stand proud of the outer surface. The limit is copper, not plastic: '
                   'the shell legs reach footprint local y +1.975, so at reach 1.2 they sit '
                   'exactly on the 0.5 mm copper-to-edge rule'),
    'S3': dict(edge='right', face=(-1.25, 3.80), reach=(1.4, 2.5),
               why='Ship-mode slider is moved by a finger, so the knob has to enter the '
                   'wall cut-out, not stop behind it'),
    'SW1': dict(edge='right', face=(0.0, 2.15), reach=(0.3, 1.0),
                why='KMS2xxGP actuator protrudes only 0.75 mm past its own body and its '
                    'pads sit close behind, so it cannot reach the wall. It does not need '
                    'to: the enclosure rib bridges the rest (constraints item 4)'),
    'SW2': dict(edge='right', face=(0.0, 2.15), reach=(0.3, 1.0), why='as SW1'),
}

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
    # Structural: this pad cannot take a via beside it whatever else moves, because of the
    # package it is on. Keyed by (ref, pad).
    ('U1', '45'): 'a 0.25 x 0.875 mm pin on the TPS65185 QFN, boxed in by U1\'s own '
                  'exposed pad and L1 - fan out into open copper, then via',
}

# Everything else that cannot be served is congestion, and WHICH 0603 ends up in the tight
# spot changes every time the packer runs - naming refs here was brittle for exactly one
# regeneration. What must never happen silently is the count collapsing: the first version
# of the via loop placed ZERO of 26 and printed a cheerful total. So the guard is a budget,
# not a list. Every unserved pad is still named on every run; they are a fan-out task on the
# routing list, which is work this board needs anyway.
VIA_BY_HAND_BUDGET = 4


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
    'L1': (5.3, 5.0, 0.0, 0.0),       # WE-LQS 4018 courtyard; pads are smaller than the body
    'L2': (5.3, 5.0, 0.0, 0.0),
    'D5': (4.1, 2.8, 0.0, 0.0),       # SOD-123: pads 3.6 x 1.7, body and leads wider
}

# --------------------------------------------------------------------------- fixed placement
# (ref, x, y, rotation).  Everything here is fixed by the enclosure or by a design decision;
# everything else is packed into the regions below.
FIXED = {
    # --- set by enclosure openings (pcb-constraints.md section 2)
    # y 4.2 put the mouth 0.525 mm INSIDE the outline. 2.6 puts it 1.075 mm past the
    # edge - 0.9 mm behind the enclosure's outer face - with the forward shell legs
    # 0.625 mm from the edge against a 0.5 mm rule. Checked by EDGE_MOUNT.
    'J3':   (0.0, 2.6, 0),         # USB-C, bottom edge, centred, mouth overhanging
    # rot 90, not 270: at 270 the actuator points at the middle of the board. The
    # x limit is copper - pads reach footprint local y +0.80, so 30.7 leaves them
    # 0.5 mm from the edge and the actuator 0.35 mm past it.
    'SW1':  (30.7, 56.0, 90),      # NEXT   - board right (owner's left), actuating +X
    'SW2':  (30.7, 40.0, 90),      # PREV   - board right (owner's left), actuating +X
    # At 270 the knob pointed inward and stopped 9.75 mm short of the edge.
    'S3':   (30.5, 22.0, 90),      # ship switch - knob into the wall cut-out, +X
    'LED1': (-8.0, 13.5, 0),       # status.  NOTE: cannot sit at X 0 - the USB-C body is there
    'LED2': (8.0, 13.5, 0),        # charge

    # --- set by the radio
    'IC1':  (0.0, 104.0, 0),       # pads must clear the pocket top at y 90 AND the top edge       # module centred, antenna end flush with the top edge

    # --- set by the panel FPC
    # In line with the tail, long axis ALONG it, pin 1 nearest the slot and the odd row on the
    # +x side. 90 would seat the panel's connector the wrong way round.
    'J1':   (23.6, 92.0, 270),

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
    'U1':   (-19.5, 101.0, 0),     # TPS65185. Swapped sides with J1 on 2026-12-22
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
    dict(name='epd',    x0=-31.5, x1=-9.5, y0=91.0, y1=116.5, max_h=None),   # PMIC and its rails
    dict(name='epd_r',  x0=9.5,   x1=31.5, y0=91.0, y1=116.5, max_h=None),   # panel connector side
    dict(name='side_l', x0=-30.5, x1=-22.0, y0=28.0, y1=90.0, max_h=MAGNET_MAX_HEIGHT),
    dict(name='side_r', x0=22.0,  x1=30.5, y0=28.0, y1=90.0, max_h=MAGNET_MAX_HEIGHT),
    # Strip between the battery pocket and the EPD block; low parts and test pads only.
    dict(name='mid',    x0=-19.0, x1=19.0, y0=90.8, y1=93.5, max_h=MAGNET_MAX_HEIGHT),
]

# Parts that must go in a named region regardless of packing order.
REGION_HINT = {
    # TPS65185 rail passives belong with the PMIC
    **{r: 'epd' for r in ('L1 L2 D1 D2 D3 D4 C7 C10 C11 C12 C13 C15 C16 C18 C19 C20 C21 C22 '
                          'C23 C24 C25 C26 C27 C28 C30 C31 C32 C33 C40 R11 R12 R13 R14 '
                          'R15 R16 R17 R18 R25 R26 R27 R28').split()},
    # what belongs at the connector rather than at the PMIC
    **{r: 'epd_r' for r in ('R24 R29 R32 R33 R34 JR10 JR11 JR12 JR13 JR14 JR15 '
                            'JR16').split()},
    'D6': 'power',
    **{r: 'epd_r' for r in 'C4 C6 C38'.split()},
    # parts that serve the chips on the two side strips
    **{r: 'side_l' for r in 'C45 C46 C47 R9 R37 R38 R39 R40'.split()},
    **{r: 'side_r' for r in 'C34 R10'.split()},
    # display test points stay at the display end, and out of the crowded strip by the USB-C
    **{f'TP{n}': 'side_r' for n in range(29, 46)},
    **{r: 'power' for r in ('C1 C2 C3 C5 C8 C9 C14 C17 C29 C35 C36 C37 C39 C41 C42 '
                            'C43 C44 D5 Q1 Q2 R1 R2 R5 R6 R7 R8 R9 R19 R20 R21 R22 R23 R35 R36 '
                            'JP1').split()},
}

# Where a region's overflow goes first. Without this it went to the first region in the list, which
# put PMIC feedback resistors 100 mm away beside the USB-C.
REGION_SPILL = {'epd': ['side_l', 'epd_r'], 'epd_r': ['side_r'], 'side_r': ['epd_r', 'side_l'],
                'side_l': ['side_r']}

# Capacitors that only work beside one particular chip, and that chip. Placed first, as close as
# they will go. Averaging over everything on the same net put them in between, near nothing.
OWNER = {
    'C14': 'IC3', 'C2': 'IC3', 'C3': 'IC3', 'C43': 'IC5', 'C44': 'IC5',
    'C39': 'IC3', 'C42': 'IC2', 'C41': 'IC2', 'C35': 'IC2', 'C37': 'IC2', 'D6': 'IC2',
    'C6': 'IC1', 'C38': 'IC1', 'C4': 'IC1',
    'C45': 'U3', 'C46': 'U4', 'C47': 'U4', 'C34': 'U2',
    # the PMIC, in the order that matters: switching loops, feedback dividers, then the rest
    **{r: 'U1' for r in ('L1 L2 D1 D2 C18 C20 C26 C24 R11 R15 R12 R16 R17 R18 C22 C31 C30 '
                         'C32 C33 C16 C15 D3 D4 C19 C40 C21 C23 R25 R26').split()},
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
    (21.0, 52.5, 23.2, 59.5),       # NEXT
    (21.0, 36.5, 23.2, 43.5),       # PREV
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
    # Horizontal and ABOVE S3, which spans y 18.6 - 25.4. Beside it at x 22-24 is where
    # C39 and TP40 are, and the placer's own answer there was 8.5 mm away - far enough to
    # read as the next part's label.
    (28.0, 28.5, 'SHIP', 1.0, 0, 'F.SilkS'),
    # ON and OFF used to be printed at the two ends of S3, and they were a guess. The
    # schematic fixes the CIRCUIT - pin 1 VSYS, pin 2 SYS_ON (common), pin 3 GND, so the
    # board is live when the common is on pin 1 - but nothing in the schematic, the
    # footprint or the KiCad library says which END of the slider's travel makes that
    # connection. The JS-series drawing that would settle it is behind a 403; the C&K
    # page 2 note reads "C: Common Pin, Shown in Position B" and the position letters are
    # not defined anywhere we can read. A silkscreen that labels the ship switch backwards
    # ships every unit in the wrong state, so this prints nothing until someone ohms out a
    # sample or reads the drawing. Open item 6 in docs/architecture/pcb-constraints.md.

    # --- EVT-only controls on the left edge
    # Inboard is where the 1V8 parts are - C44 and JR16 sat under BOOT and the placer had
    # nowhere to put it - so both labels went outboard. BOOT sits 5.5 mm above S2 because
    # the strip beside S2 is taken; S1 has EN at its own height, so the pairing still reads.
    # Both moved, not just the one that collided: two identical switches labelled on
    # opposite sides of their parts is how a bench tech presses the wrong one.
    # EN is NOT PRINTED. It was at (-19.5, 10.0) and then (-25.5, 13.5), and the second
    # of those was INSIDE S1's 5.1 x 5.1 body - ink under a switch, which the 3D render
    # showed and no check did, because every check looked at pads and a label beside a pad
    # can still be under the part that owns it. With the body and the chamfers both
    # honoured, the nearest clear spot is 7.5 mm inboard, where it reads as some other
    # part's label. There is genuinely no room at this placement.
    #
    # BOOT alone still works: a tech sees BOOT by the upper switch, so the lower one is EN.
    # Weaker than two labels, and better than one label in the wrong place. Find the room
    # when the bottom-left strip is laid out for routing - open item 12.
    (-28.5, 29.0, 'BOOT', 1.0, 90, 'F.SilkS'),

    # --- UART header pin-out. J2 is 1x04 at (-25, 40) and pin 1 is at the ORIGIN with
    # the rest running DOWN from it, so 3V3 is the top pad and GND the bottom one. The
    # first version had this the wrong way round, which would have had someone connect
    # 3V3 to a USB-serial adapter's ground.
    (-29.5, 40.0, '3V3', 1.0, 0, 'F.SilkS'),
    (-29.5, 37.5, 'RX', 1.0, 0, 'F.SilkS'),
    (-29.5, 35.0, 'TX', 1.0, 0, 'F.SilkS'),
    (-29.5, 32.4, 'GND', 1.0, 0, 'F.SilkS'),
    (-28.5, 44.5, 'UART', 1.0, 0, 'F.SilkS'),

    # --- battery pads. P1 is a THREE-pad connector and its pads run along X, not Y:
    # pad 1 VBATT_CELL at x -1.0, pad 2 BATT_TS at x 2.0, pad 3 GND at x 5.0, all at
    # y 25.0. The old marking was a '+' and a '-' stacked vertically at x 8.5, which is
    # clear of all three pads - so they marked nothing, and the one pad somebody would
    # actually get wrong, the thermistor in the MIDDLE, was not marked at all. One
    # label per pad, directly BELOW the pad it names - above is inside the battery pocket.
    # NOT PRINTED, and that is the honest state rather than an oversight. Above the pads
    # is inside the battery pocket; below them the bottom strip is the densest part of the
    # board and the placer found nothing clear within 15 mm of the '+' pad. A '+' that
    # lands 10 mm away names the part next to it, not this one, which is the failure the
    # old marking already had. The back silkscreen is empty but useless here: B.SilkS text
    # renders mirrored, so '+ T -' laid out left to right in board x reads '- T +' from
    # the back, which is how a cell gets soldered in reverse.
    #
    # So: find the room when the bottom strip is laid out for routing. Until then the pad
    # order lives in the design table above and on F.Fab, which the assembly drawing reads.
    # Open item 12 in docs/architecture/pcb-constraints.md.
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
    "GAP BEHIND THE DISPLAY: the ribbon carries capacitors about 1.1 mm tall that end up between the "
    "display and the board, over the USB-C connector's end. The stack-up leaves 0.5 mm. Needs 0.8 mm "
    "more depth: pcb-constraints.md section 12.",
    "Density is 38.2 % of the usable area (1936 mm2 of courtyard against 5066 mm2), so the 42 x 62 "
    "pocket stays and the cell need not shrink. The mechanical track's 46 % estimate was "
    "conservative - most of the new parts are 0402 test pads.",
]
