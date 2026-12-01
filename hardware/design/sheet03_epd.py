"""Sheet 03 — EPD: panel connector and the I/O expander that drives the PMIC.

The TPS65185 and its rail generation moved to sheet 04 on 2026-12-01; see that file for
the converter passives, the feedback networks and the thermistor note.
"""

SHEET = '03-epd'

PARTS = [

    # ---- I/O expander.  CHANGE (library): PCA9535PW -> TCA9535DBR, already the named alternate
    # in parts.md, same pinout, and in KiCad stock so no symbol has to be authored.
    ('U2',  'Interface_Expansion:TCA9535DBR', 'TCA9535DBR', 'Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm',
     'Drives the PMIC control lines; the MCU has no spare GPIOs for them'),
    ('R10', 'Device:R', '10k',  'Resistor_SMD:R_0603_1608Metric', 'U2 /INT pull-up'),

    # ---- Panel connector
    ('J1',  'Karti:AXE544127_ET047TC1', 'AXE544127', 'Karti:Panasonic_AXE544127_44P_0.4mm',
     'STOP-SHIP: pad-1 row convention unresolved. Meter VPOS/VNEG here before mating a panel'),
    ('R24', 'Device:R', '0R', 'Resistor_SMD:R_0603_1608Metric', 'XOE tie high'),
    ('R32', 'Device:R', '0R', 'Resistor_SMD:R_0603_1608Metric', 'BORDER to VCOM'),
    ('R33', 'Device:R', '0R', 'Resistor_SMD:R_0603_1608Metric', 'MODE1 tie high'),
    ('R34', 'Device:R', '0R', 'Resistor_SMD:R_0603_1608Metric', 'Panel AGND to GND'),
]

NETS = {

    # ---- I/O expander
    'U2.24': '3V3', 'U2.12': 'GND', 'U2.22': 'SCL', 'U2.23': 'SDA',
    'U2.21': 'GND', 'U2.2': 'GND', 'U2.3': 'GND',          # A0 A1 A2 -> 0x20
    'U2.1': 'n_IOX_INT', 'R10.1': 'n_IOX_INT', 'R10.2': '3V3',
    'U2.4': 'TPS_PWRUP', 'U2.5': 'TPS_WAKE', 'U2.6': 'TPS_PGOOD',
    'U2.7': 'TPS_nINT', 'U2.8': 'TPS_COM_CTRL',
    # P05-P07 fed the removed J4 header. Marked no-connect rather than left as isolated labels,
    # so ERC can tell a deliberate spare from a forgotten one. Eleven spare pins in total.
    'U2.9': None, 'U2.10': None, 'U2.11': None,

    # ---- Panel connector, in E INK pin numbering
    # Panel side of JR10-JR16: every rail reaches the connector through its own jumper, so
    # all of them can be lifted and metered before a panel is ever mated.
    'J1.1': 'VNEG_PANEL', 'J1.2': 'VPOS_PANEL',
    'J1.3': 'GND', 'J1.4': 'GND', 'J1.6': 'GND', 'J1.8': 'GND', 'J1.9': 'GND',
    'J1.5': '1V8_PANEL',               # CHANGE (X4): panel SPI flash supply
    'J1.7': 'EPD_3V3_PANEL',
    'J1.10': 'EPD_XCL', 'J1.11': 'EPD_XLE',
    'J1.12': 'n_XOE', 'R24.2': 'n_XOE', 'R24.1': 'EPD_3V3',
    'J1.13': 'EPD_XSTL',
    'J1.14': 'EPD_DB0', 'J1.15': 'EPD_DB1', 'J1.16': 'EPD_DB2', 'J1.17': 'EPD_DB3',
    'J1.18': 'EPD_DB4', 'J1.19': 'EPD_DB5', 'J1.20': 'EPD_DB6', 'J1.21': 'EPD_DB7',
    # The panel's thermistor sits on its OWN net and reaches the PMIC only through R29.
    # It used to share n_TS with the PMIC pin, which made R29 a short across itself:
    # unfitting it would have interrupted nothing, and the C2 remedy depends on being
    # able to choose between the panel sensor and the board NTC on the bench.
    'J1.22': 'n_TS_PANEL',
    'J1.23': None,                     # NC
    'J1.24': 'VCOM_PANEL', 'J1.26': 'VCOM_PANEL',
    'J1.25': 'VGG_PANEL', 'J1.27': 'VGG_PANEL',
    'J1.28': 'GND', 'J1.29': 'GND', 'J1.34': 'GND', 'J1.35': 'GND',
    'J1.30': 'n_BORDER', 'J1.32': 'n_BORDER', 'R32.2': 'n_BORDER', 'R32.1': 'VCOM',
    'J1.31': 'VEE_PANEL', 'J1.33': 'VEE_PANEL',
    'J1.36': 'EPD_CKV', 'J1.37': 'EPD_SPV',
    'J1.38': 'n_MODE1', 'R33.2': 'n_MODE1', 'R33.1': 'EPD_3V3',
    'J1.39': None,                     # TS3 unused; TS1 + AGND is the pair in use
    'J1.40': 'n_PANEL_AGND', 'R34.2': 'n_PANEL_AGND', 'R34.1': 'GND',
    # CHANGE (X4): the panel's own waveform flash, through the level shifter on sheet 02
    'J1.41': 'EPDF_CLK', 'J1.42': 'EPDF_CS', 'J1.43': 'EPDF_MOSI', 'J1.44': 'EPDF_MISO',
    'J1.45': 'GND', 'J1.46': 'GND', 'J1.47': 'GND', 'J1.48': 'GND',
}

REMAP = """
J1 is drawn to E Ink's numbering. The imported schematic used a symbol whose rows were mirrored,
so its pin p corresponds to E Ink pin p+1 for odd p and p-1 for even p. Applying that swap to the
imported netlist puts every signal on a sensible E Ink function:

    sch  2 -> E Ink  1  VNEG        sch 13 -> E Ink 14  D0
    sch  1 -> E Ink  2  VPOS        sch 16 -> E Ink 15  D1
    sch  8 -> E Ink  7  VDD 3V3     sch 15 -> E Ink 16  D2   ... through D7
    sch  9 -> E Ink 10  XCL         sch 26 -> E Ink 25  VGG
    sch 12 -> E Ink 11  XLE         sch 28 -> E Ink 27  VGG
    sch 11 -> E Ink 12  XOE         sch 23 -> E Ink 24  VCOM
    sch 14 -> E Ink 13  XSTL        sch 25 -> E Ink 26  VCOM

44 of 44 land correctly. The data bus comes out in order, the duplicated supply pins pair up, and
every ground lands on a ground. A mirrored symbol is the only explanation that fits, which means
the original design was drawn from the E Ink pinout and is right in intent.

What that does NOT settle is whether the imported FOOTPRINT's pad numbering follows Panasonic or
follows that mirrored symbol. If the footprint is mirrored too, the board is correct and only the
symbol's labels were wrong. If it follows Panasonic, the board is wrong and +15 V reaches the
panel's -15 V pin. Drawing to E Ink's numbering with a footprint built from Panasonic's drawing
removes the ambiguity going forward; it does not tell us which way the old board went.
"""

TEST_POINTS = [
    ('TP43', 'n_XOE'),  # XOE
    ('TP44', 'n_MODE1'),  # MODE1
    ('TP45', 'n_BORDER'),  # BORDER
]

# Every panel rail gets a series jumper at the connector. This is what contains the unresolved
# pad-1 risk: lift them all, power up, meter VPOS and VNEG at J1, and only then fit a panel.
RAIL_JUMPERS = [
    ('JR10', 'VPOS',     'VPOS_PANEL'),
    ('JR11', 'VNEG',     'VNEG_PANEL'),
    ('JR12', 'VGG',      'VGG_PANEL'),
    ('JR13', 'VEE',      'VEE_PANEL'),
    ('JR14', 'VCOM',     'VCOM_PANEL'),
    ('JR15', 'EPD_3V3',  'EPD_3V3_PANEL'),
    ('JR16', '1V8',      '1V8_PANEL'),
]

OPEN = [
    "STOP-SHIP: the AXE544127 pad-1 row convention. Resolve from Panasonic CAD data or by buzzing "
    "out pin 1 on a physical panel. Until then, JR10-JR16 stay lifted until VPOS and VNEG have "
    "been metered at J1.",
    "R26/R27 discharge resistor values: 1k is a placeholder. Size them against the rail "
    "capacitance and the DIS pin current rating from SLVSAQ8G.",
    "L1/L2 values: the import carries WE-LQS 4018 parts at 4.7uH and 2.2uH, which match TI's "
    "recommended set. Confirm against the panel's actual rail currents once measured.",
    "U2 P05/P06/P07 go to the debug header and two resistors in the import. Confirm whether they "
    "are still needed or can be dropped - the expander has eight spare pins either way.",
    "L1/L2 must stay out of the magnet columns (pcb-constraints.md) - N52 biases their cores.",
]
