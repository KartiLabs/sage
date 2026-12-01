"""Pin data for the Karti symbol library — the reviewable source.

This file, not the generated .kicad_sym, is what you check against a datasheet. Each row is
(pin_number, pin_name, electrical_type, side, slot) where `slot` orders pins down a side and a
gap in the numbering leaves visual space between functional groups.

Electrical types: power_in power_out input output bidirectional open_collector passive no_connect

Regenerate with:  python3 tools/gen_symbols.py
Every symbol below was transcribed from the datasheet named in its `datasheet` field, then read
back against it a second time. Do not edit the generated library by hand.
"""

SYMBOLS = {}

# ---------------------------------------------------------------- TPS65185 (e-paper PMIC)
# TI SLVSAQ8G, Feb 2011 - rev Sept 2017. 48-pin VQFN (RGZ) + exposed thermal pad.
# Single unit deliberately: this design already lost five pins to an unplaced second unit.
# PBKG (22) and the thermal pad (49) are NOT grounds - TI: connect to VN, and explicitly
# "Do not connect the thermal pad to ground." They are grouped with the negative rails so the
# symbol itself makes that obvious.
SYMBOLS['TPS65185RGZR'] = dict(
    ref='U', datasheet='https://www.ti.com/lit/ds/symlink/tps65185.pdf',
    description='E-paper display PMIC, VPOS/VNEG/VGG/VEE/VCOM, I2C, 48-VQFN (TI SLVSAQ8G)',
    footprint='Package_DFN_QFN:VQFN-48-1EP_7x7mm_P0.5mm_EP5.15x5.15mm',
    keywords='epaper eink pmic display bias vcom',
    width=63.5,
    # Pins the automated read-back cannot parse, checked by hand instead.
    manual_verify={
        11: "TI pin table lists N/C as '11, 13, 20, 38, 39' wrapped over three lines",
        13: "same N/C row", 20: "same N/C row", 38: "same N/C row", 39: "same N/C row",
        49: "Thermal pad. TI: internally tied to PBKG, connect to VN, DO NOT connect to ground",
    },
    pins=[
        # ---- LEFT: supplies in
        (10, 'VIN',       'power_in',  'L',  0),
        (24, 'VIN_P',     'power_in',  'L',  1),
        (45, 'VIN3P3',    'power_in',  'L',  2),
        # ---- LEFT: digital control
        ( 5, 'WAKEUP',    'input',     'L',  4),
        (21, 'PWRUP',     'input',     'L',  5),
        (12, 'VCOM_CTRL', 'input',     'L',  6),
        (17, 'SCL',       'input',     'L',  7),
        (18, 'SDA',       'bidirectional', 'L', 8),
        # ---- LEFT: positive chain inputs
        (42, 'VB',        'input',     'L', 10),
        (43, 'VPOS_IN',   'power_in',  'L', 11),
        (37, 'VDDH_IN',   'power_in',  'L', 12),
        (33, 'VDDH_FB',   'input',     'L', 13),
        # ---- LEFT: negative chain inputs.  PBKG/EP live here on purpose.
        (26, 'VN',        'input',     'L', 15),
        ( 4, 'VNEG_IN',   'power_in',  'L', 16),
        (27, 'VEE_IN',    'power_in',  'L', 17),
        (31, 'VEE_FB',    'input',     'L', 18),
        (22, 'PBKG~(to~VN)',  'passive', 'L', 19),
        (49, 'EP~(to~VN)',    'passive', 'L', 20),
        # ---- LEFT: VCOM + analog
        (16, 'VCOM_PWR',  'power_in',  'L', 22),
        (14, 'VCOM_DIS',  'input',     'L', 23),
        (47, 'TS',        'input',     'L', 24),
        ( 1, 'VREF',      'passive',   'L', 25),
        ( 7, 'INT_LDO',   'passive',   'L', 26),
        # ---- RIGHT: rail outputs
        (46, 'V3P3',      'power_out', 'R',  0),
        (44, 'VPOS',      'power_out', 'R',  1),
        ( 3, 'VNEG',      'power_out', 'R',  2),
        (15, 'VCOM',      'output',    'R',  3),
        # ---- RIGHT: status
        ( 2, '~{INT}',    'open_collector', 'R', 5),
        (23, 'PWR_GOOD',  'open_collector', 'R', 6),
        # ---- RIGHT: positive chain switching
        (40, 'VB_SW',     'output',    'R',  8),
        (34, 'VDDH_D',    'output',    'R',  9),
        (36, 'VDDH_DRV',  'output',    'R', 10),
        (35, 'VDDH_DIS',  'input',     'R', 11),
        (19, 'VPOS_DIS',  'input',     'R', 12),
        # ---- RIGHT: negative chain switching
        (25, 'VN_SW',     'output',    'R', 14),
        (30, 'VEE_D',     'output',    'R', 15),
        (28, 'VEE_DRV',   'output',    'R', 16),
        (29, 'VEE_DIS',   'input',     'R', 17),
        ( 9, 'VNEG_DIS',  'output',    'R', 18),
        # ---- RIGHT: not internally connected (TI pin table)
        (11, 'NC',        'no_connect', 'R', 20),
        (13, 'NC',        'no_connect', 'R', 21),
        (20, 'NC',        'no_connect', 'R', 22),
        (38, 'NC',        'no_connect', 'R', 23),
        (39, 'NC',        'no_connect', 'R', 24),
        # ---- BOTTOM: true grounds only
        ( 8, 'AGND1',     'power_in',  'B',  0),
        (48, 'AGND2',     'power_in',  'B',  1),
        ( 6, 'DGND',      'power_in',  'B',  2),
        (41, 'PGND1',     'power_in',  'B',  3),
        (32, 'PGND2',     'power_in',  'B',  4),
    ])

# ---------------------------------------------------------------- BQ24040 (Li-ion charger, JEITA)
# TI SLUS941H, Sept 2009 - rev Feb 2021. 10-pin 2x2mm WSON (DSQ).
# Pin 6 NC: TI says "Do not make a connection to this terminal ... Do not route through".
# Thermal pad to VSS, but TI: "Do not use the thermal pad as the primary ground input."
SYMBOLS['BQ24040DSQ'] = dict(
    ref='U', datasheet='https://www.ti.com/lit/ds/symlink/bq24040.pdf',
    description='Single-cell Li-ion linear charger, 4.2V, JEITA NTC via TS pin, 10-WSON (TI SLUS941H)',
    footprint='Package_SON:WSON-10-1EP_2x2mm_P0.4mm_EP0.9x1.6mm',
    keywords='charger li-ion battery jeita ntc',
    width=38.1,
    manual_verify={
        11: "Thermal pad. TI: tie to VSS terminal and ground plane, but not as primary ground input",
    },
    pins=[
        ( 1, 'IN',        'power_in',  'L', 0),
        ( 9, 'TS',        'input',     'L', 2),
        ( 2, 'ISET',      'passive',   'L', 4),
        ( 7, 'ISET2',     'input',     'L', 5),
        ( 4, 'PRE-TERM',  'passive',   'L', 6),
        (10, 'OUT',       'power_out', 'R', 0),
        ( 8, '~{CHG}',    'open_collector', 'R', 2),
        ( 5, '~{PG}',     'open_collector', 'R', 3),
        ( 6, 'NC~(do~not~route)', 'no_connect', 'R', 5),
        ( 3, 'VSS',       'power_in',  'B', 0),
        (11, 'EP~(to~VSS)', 'passive', 'B', 1),
    ])

# ---------------------------------------------------------------- W25N01GV (1 Gbit SPI NAND)
# Winbond W25N01GV rev L, May 2018. 8-pad WSON 8x6mm (package code ZE).
SYMBOLS['W25N01GV'] = dict(
    ref='U', datasheet='https://www.winbond.com/resource-files/w25n01gv%20revl%20050918%20unsecured.pdf',
    description='1 Gbit SPI NAND flash, 2.7-3.6V, Dual/Quad SPI, 8-WSON (Winbond rev L)',
    footprint='Package_SON:WSON-8-1EP_8x6mm_P1.27mm',
    keywords='flash nand spi storage',
    width=33.02,
    # Winbond gives the pinout only as Figure 1a (a drawing), so none of it is machine-readable.
    # Every pin below was read by hand from the WSON 8x6mm pad assignment, rev L page 7.
    manual_verify={n: "read by hand from Figure 1a, WSON 8-pad, rev L p.7" for n in range(1, 9)},
    pins=[
        ( 1, '~{CS}',     'input',        'L', 0),
        ( 6, 'CLK',       'input',        'L', 1),
        ( 5, 'DI~(IO0)',  'bidirectional','L', 3),
        ( 2, 'DO~(IO1)',  'bidirectional','L', 4),
        ( 3, '~{WP}~(IO2)','bidirectional','L', 5),
        ( 7, '~{HOLD}~(IO3)','bidirectional','L', 6),
        ( 8, 'VCC',       'power_in',  'T', 0),
        ( 4, 'GND',       'power_in',  'B', 0),
    ])

# ---------------------------------------------------------------- AXE544127 (panel connector)
# Panasonic A4S series, 44-pin 0.4mm socket (ACCTB7E). Mates the ET047TC1's AXE644224 header.
# Pin NAMES come from the E Ink ET047TC1 specification, because the panel is the part that dies
# if the mapping is wrong. Pads 45-48 are the mounting/solder tabs (Y and Z sections, which
# Panasonic notes are electrically connected).
# See docs/architecture/schematic-redraw-plan.md section 4 - the pad-1 row convention is an
# OPEN RISK, managed with rail jumpers and a bring-up meter check, not resolved.
SYMBOLS['AXE544127_ET047TC1'] = dict(
    ref='J', datasheet='https://industry.panasonic.com/global/en/products/control/connector/base-fpc/number/axe544127',
    description='Panasonic AXE544127 44-pin 0.4mm board-to-FPC socket. Mates the E Ink ET047TC1 panel header. Pin FUNCTIONS are not published here - see README',
    footprint='Karti:Panasonic_AXE544127_44P_0.4mm',
    keywords='connector fpc epaper panel panasonic a4s',
    width=38.1,
    # Pins are named P1..P44 on purpose. The mapping of these pins to panel functions comes from
    # E Ink's ET047TC1 specification, which is marked confidential; this repo is public, so the
    # mapping lives in Karti Ops and is applied as net labels on the schematic sheet.
    # Panasonic publishes no pin numbering for this part and it carries no orientation marking:
    # the pad-1 row convention is an OPEN RISK. See docs/architecture/schematic-redraw-plan.md 4.
    manual_verify={n: "Panasonic ACCTB7E: 44 signal pads + 4 mounting tabs; no published numbering"
                   for n in range(1, 49)},
    pins=(
        [(n, f'P{n}', 'passive', 'L', i) for i, n in enumerate(range(1, 25))] +
        [(n, f'P{n}', 'passive', 'R', i) for i, n in enumerate(range(25, 45))] +
        [(n, f'MNT{n-44}', 'passive', 'B', n - 45) for n in range(45, 49)]
    ))
