"""Sheet 03 — EPD: TPS65185 PMIC, rail generation, VCOM, I/O expander, panel connector.

Reviewable source for this sheet. Conventions as sheet 01.

Two things to read before reviewing this sheet:

1. **J1 is drawn to E Ink's pin numbering**, not the imported schematic's. The two disagree by an
   odd/even row swap. Applying that swap to the imported netlist makes all 44 pins land on
   sensible E Ink functions - the data bus comes out in order, the VGG, VCOM and BORDER pairs
   land together, every ground lands on a ground. That is proof the original designer worked
   from the E Ink pinout; they just used a symbol whose rows were mirrored. See REMAP below.

2. **The pad-1 row convention is still unresolved** and is the project's only stop-ship item.
   Drawing to E Ink's numbering is the right choice because the panel is the part that dies, but
   it does not settle it. The rail jumpers below are what contain it: every panel rail can be
   lifted and metered before a panel is ever mated.
"""

# The PMIC was briefly split onto a sheet of its own (2026-12-01) because its
# decoupling had nowhere to sit beside the pins it serves. That was working around
# the generator by changing the document: U1 and J1 are one power chain, and
# splitting them hid the rails behind global labels. Bulk decoupling now draws as a
# comb in its own block, so the chain reads U1 -> rails -> panel on one sheet.

SHEET = '03-epd'
# What the title block calls this sheet - a reader sees this, not the file name.
SHEET_TITLE = 'E-paper: PMIC, rails and panel'

# What each block is called on the drawing. A reader should be able to point at a box
# and say what it does; the reference designator alone does not tell them.
BLOCK_TITLES = {
    'D3': 'VEE CHARGE PUMP',
    'D4': 'VDDH CHARGE PUMP',
    'J1': 'EPD PANEL CONNECTOR',
    'U1': 'EPD PMIC',
    'U2': 'I/O EXPANDER',
}

# Design intent printed on the sheet, beside the block it belongs to. The reason a value
# is what it is belongs next to the value - someone at the bench reads the PDF, not this
# file. Keep these short and keep them sourced.
NOTES = [
    ('U1',
     'LAYOUT: the thermal pad is PBKG, NOT ground. TI: connect it to VN with a short wide trace and do not connect it to ground. It is an isolated negative-rail island on the PCB.'),
    ('U1',
     'R26 and R27 are resistors, not jumpers. TI asks for a RESISTOR from VPOS_DIS to VPOS and from VEE_DIS to VEE; a jumper puts no limit on the discharge current. Values still to VERIFY.'),
    ('J1',
     "The panel carries its own NTC on TS1, so board thermistor R18 is DNP. Two in parallel read half the resistance and defeat the PMIC's thermal protection."),
]



PARTS = [
    # ---- PMIC.  CHANGE (X1): all 49 pins present. The imported symbol had two units and only
    # unit 1 was placed; pins 11, 13, 20, 38, 39 were absent. TI lists them as N/C, so nothing
    # was functionally wrong - but a symbol you cannot audit is the reason for this redraw.
    ('U1',  'Karti:TPS65185RGZR', 'TPS65185RGZR',
     'Package_DFN_QFN:VQFN-48-1EP_7x7mm_P0.5mm_EP5.15x5.15mm',
     'LAYOUT: the thermal pad is PBKG, not ground. TI: connect to VN with a short wide trace, '
     'and DO NOT connect it to ground. It is an isolated negative-rail island on the PCB'),

    # ---- Converter passives (TI reference design; values confirmed against SLVSAQ8G)
    ('L1',  'Device:L', '4u7', 'Karti:L_Wuerth_WE-LQS_4018', 'DCDC2 inverter'),
    ('L2',  'Device:L', '2u2', 'Karti:L_Wuerth_WE-LQS_4018', 'DCDC1 boost'),
    ('D1',  'Device:D_Schottky', 'B5819W', 'Diode_SMD:D_SOD-123', 'DCDC2 catch'),
    ('D2',  'Device:D_Schottky', 'B5819W', 'Diode_SMD:D_SOD-123', 'DCDC1 catch'),
    ('D3',  'Diode:BAT54S', 'BAT54S', 'Package_TO_SOT_SMD:SOT-23', 'VEE charge pump (CP2)'),
    ('D4',  'Diode:BAT54S', 'BAT54S', 'Package_TO_SOT_SMD:SOT-23', 'VDDH charge pump (CP1)'),
    ('C31', 'Device:C', '4u7',  'Capacitor_SMD:C_1206_3216Metric', 'VREF, TI 4.7uF'),
    ('C30', 'Device:C', '4u7',  'Capacitor_SMD:C_1206_3216Metric', 'INT_LDO, TI 4.7uF'),
    ('C18', 'Device:C', '4u7',  'Capacitor_SMD:C_1206_3216Metric', 'VN'),
    ('C26', 'Device:C', '4u7',  'Capacitor_SMD:C_1206_3216Metric', 'VNEG_IN'),
    ('C32', 'Device:C', '4u7',  'Capacitor_SMD:C_1206_3216Metric', 'VCOM_PWR'),
    ('C20', 'Device:C', '4u7',  'Capacitor_SMD:C_1206_3216Metric', 'VB'),
    ('C24', 'Device:C', '4u7',  'Capacitor_SMD:C_1206_3216Metric', 'VPOS_IN'),
    ('C19', 'Device:C', '100n', 'Capacitor_SMD:C_0603_1608Metric', 'VDDH_D, TI 100nF'),
    ('C40', 'Device:C', '100n', 'Capacitor_SMD:C_0603_1608Metric', 'VEE_D, TI 100nF'),
    ('C23', 'Device:C', '100n', 'Capacitor_SMD:C_0603_1608Metric', 'VDDH_DRV pump'),
    ('C21', 'Device:C', '100n', 'Capacitor_SMD:C_0603_1608Metric', 'VEE_DRV pump'),
    ('C11', 'Device:C', '100n', 'Capacitor_SMD:C_0603_1608Metric', 'VPOS local'),
    ('C27', 'Device:C', '4u7',  'Capacitor_SMD:C_1206_3216Metric', 'VPOS bulk'),
    ('C10', 'Device:C', '100n', 'Capacitor_SMD:C_0603_1608Metric', 'VNEG local'),
    ('C28', 'Device:C', '4u7',  'Capacitor_SMD:C_1206_3216Metric', 'VNEG bulk'),
    ('C12', 'Device:C', '100n', 'Capacitor_SMD:C_0603_1608Metric', 'VGG local'),
    ('C25', 'Device:C', '4u7',  'Capacitor_SMD:C_1206_3216Metric', 'VGG bulk'),
    ('C13', 'Device:C', '100n', 'Capacitor_SMD:C_0603_1608Metric', 'VEE local'),
    ('C7',  'Device:C', '4u7',  'Capacitor_SMD:C_1206_3216Metric', 'VEE bulk'),
    ('C16', 'Device:C', '100n', 'Capacitor_SMD:C_0603_1608Metric', 'VCOM local'),
    ('C33', 'Device:C', '4u7',  'Capacitor_SMD:C_1206_3216Metric', 'VCOM bulk, TI 4.7uF'),
    ('C15', 'Device:C', '100n', 'Capacitor_SMD:C_0603_1608Metric', 'EPD_3V3 local'),

    # ---- Feedback networks (TI reference values)
    ('R12', 'Device:R', '1M',    'Resistor_SMD:R_0603_1608Metric', 'VDDH_FB high'),
    ('R16', 'Device:R', '47k5',  'Resistor_SMD:R_0603_1608Metric', 'VDDH_FB low'),
    ('R11', 'Device:R', '1M',    'Resistor_SMD:R_0603_1608Metric', 'VEE_FB high'),
    ('R15', 'Device:R', '52k3',  'Resistor_SMD:R_0603_1608Metric', 'VEE_FB low'),

    # ---- Discharge.  CHANGE (review N1 / X3b): R26 and R27 were 0R jumpers. TI says "connect a
    # RESISTOR" from VPOS_DIS to VPOS and from VEE_DIS to VEE - a jumper puts no limit on the
    # discharge current through those pins. For VDDH_DIS and VNEG_DIS TI asks only for a
    # connection, so R25 and R28 stay as jumpers.
    ('R25', 'Device:R', '0R',  'Resistor_SMD:R_0603_1608Metric', 'VDDH_DIS to VGG - TI: connect'),
    ('R26', 'Device:R', '1k',  'Resistor_SMD:R_0603_1608Metric', 'VEE_DIS to VEE - TI: resistor. VERIFY value'),
    ('R27', 'Device:R', '1k',  'Resistor_SMD:R_0603_1608Metric', 'VPOS_DIS to VPOS - TI: resistor. VERIFY value'),
    ('R28', 'Device:R', '0R',  'Resistor_SMD:R_0603_1608Metric', 'VNEG_DIS to VNEG - TI: connect'),

    # ---- Thermistor.  CHANGE (corrects review C2 - see THERMISTOR note below).
    ('R17', 'Device:R', '43k',  'Resistor_SMD:R_0603_1608Metric',
     'TI linearisation resistor, TS to AGND'),
    ('R18', 'Device:R', 'NCP18XH103F03RB', 'Resistor_SMD:R_0603_1608Metric',
     'Board NTC. DNP - the panel carries its own and two in parallel read half the resistance'),
    ('R29', 'Device:R', '0R',   'Resistor_SMD:R_0603_1608Metric',
     'Links the panel thermistor (J1 TS1) to the PMIC TS pin. FITTED'),

    # ---- I/O expander.  CHANGE (library): PCA9535PW -> TCA9535DBR, already the named alternate
    # in parts.md, same pinout, and in KiCad stock so no symbol has to be authored.
    ('U2',  'Interface_Expansion:TCA9535DBR', 'TCA9535DBR', 'Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm',
     'Drives the PMIC control lines; the MCU has no spare GPIOs for them'),
    ('C34', 'Device:C', '100n', 'Capacitor_SMD:C_0603_1608Metric', 'U2 decoupling'),
    ('C22', 'Device:C', '100n', 'Capacitor_SMD:C_0603_1608Metric', 'U1 3V3 decoupling'),
    ('R10', 'Device:R', '10k',  'Resistor_SMD:R_0603_1608Metric', 'U2 /INT pull-up'),
    ('R13', 'Device:R', '10k',  'Resistor_SMD:R_0603_1608Metric', 'PWR_GOOD pull-up'),
    ('R14', 'Device:R', '10k',  'Resistor_SMD:R_0603_1608Metric', 'nINT pull-up'),

    # ---- Panel connector
    ('J1',  'Karti:AXE544127_ET047TC1', 'AXE544127', 'Karti:Panasonic_AXE544127_44P_0.4mm',
     'STOP-SHIP: pad-1 row convention unresolved. Meter VPOS/VNEG here before mating a panel'),
    ('R24', 'Device:R', '0R', 'Resistor_SMD:R_0603_1608Metric', 'XOE tie high'),
    ('R32', 'Device:R', '0R', 'Resistor_SMD:R_0603_1608Metric', 'BORDER to VCOM'),
    ('R33', 'Device:R', '0R', 'Resistor_SMD:R_0603_1608Metric', 'MODE1 tie high'),
    ('R34', 'Device:R', '0R', 'Resistor_SMD:R_0603_1608Metric', 'Panel AGND to GND'),
]

NETS = {
    # ---- PMIC supplies and grounds
    'U1.10': 'VSYS_SW', 'U1.24': 'VSYS_SW', 'U1.45': '3V3',
    'U1.6': 'GND', 'U1.8': 'GND', 'U1.32': 'GND', 'U1.41': 'GND', 'U1.48': 'GND',
    'U1.14': 'GND',                      # VCOM_DIS: TI - tie to ground to discharge VCOM
    'U1.22': 'n_VN', 'U1.49': 'n_VN',    # PBKG and thermal pad -> VN.  NOT ground.
    'C22.1': 'GND', 'C22.2': '3V3',

    # ---- analog filter pins
    'U1.1': 'n_VREF', 'C31.1': 'GND', 'C31.2': 'n_VREF',
    'U1.7': 'n_INT_LDO', 'C30.1': 'n_INT_LDO', 'C30.2': 'GND',

    # ---- DCDC2 (inverting buck-boost) -> VN
    # KiCad numbers diodes K=1, A=2 - the reverse of the Altium symbol. The NET assignments below
    # keep the physical orientation identical to the import: anode on VN, cathode on VN_SW, which
    # is what an inverting buck-boost needs. Only the pin numbers differ.
    'U1.25': 'n_VN_SW', 'D1.1': 'n_VN_SW', 'L1.1': 'n_VN_SW',   # D1.1 = K
    'L1.2': 'GND',
    'D1.2': 'n_VN',                                              # D1.2 = A
    'U1.26': 'n_VN', 'U1.4': 'n_VN', 'U1.27': 'n_VN', 'U1.16': 'n_VN',
    'C18.1': 'n_VN', 'C18.2': 'GND',
    'C26.1': 'n_VN', 'C26.2': 'GND',
    'C32.1': 'n_VN', 'C32.2': 'GND',

    # ---- DCDC1 (boost) -> VB
    # Same convention note as D1: anode on the switch node, cathode on the output, as a boost
    # needs. Identical orientation to the import.
    'U1.40': 'n_VB_SW', 'D2.2': 'n_VB_SW', 'L2.2': 'n_VB_SW',    # D2.2 = A
    'L2.1': 'VSYS_SW',
    'D2.1': 'n_VB',                                              # D2.1 = K
    'U1.42': 'n_VB', 'U1.43': 'n_VB', 'U1.37': 'n_VB',
    'C20.1': 'GND', 'C20.2': 'n_VB',
    'C24.1': 'GND', 'C24.2': 'n_VB',

    # ---- VDDH charge pump -> VGG (+22V)
    'U1.36': 'n_VDDH_DRV', 'C23.1': 'n_VDDH_DRV',
    'C23.2': 'n_VDDH_C', 'D4.3': 'n_VDDH_C',                     # BAT54S COM
    'U1.34': 'n_VDDH_D', 'D4.1': 'n_VDDH_D', 'C19.1': 'n_VDDH_D', 'C19.2': 'GND',
    'D4.2': 'VGG',
    'U1.35': 'n_VDDH_DIS', 'R25.2': 'n_VDDH_DIS', 'R25.1': 'VGG',
    'U1.33': 'n_VDDH_FB', 'R12.1': 'n_VDDH_FB', 'R16.2': 'n_VDDH_FB',
    'R12.2': 'VGG', 'R16.1': 'GND',
    'C12.1': 'VGG', 'C12.2': 'GND', 'C25.1': 'GND', 'C25.2': 'VGG',

    # ---- VEE charge pump -> VEE (-20V)
    'U1.28': 'n_VEE_DRV', 'C21.1': 'n_VEE_DRV',
    'C21.2': 'n_VEE_C', 'D3.3': 'n_VEE_C',
    'U1.30': 'n_VEE_D', 'D3.2': 'n_VEE_D', 'C40.1': 'n_VEE_D', 'C40.2': 'GND',
    'D3.1': 'VEE',
    'U1.29': 'n_VEE_DIS', 'R26.2': 'n_VEE_DIS', 'R26.1': 'VEE',
    'U1.31': 'n_VEE_FB', 'R11.1': 'n_VEE_FB', 'R15.2': 'n_VEE_FB',
    'R11.2': 'VEE', 'R15.1': 'GND',
    'C13.1': 'VEE', 'C13.2': 'GND', 'C7.1': 'GND', 'C7.2': 'VEE',

    # ---- source rails
    'U1.44': 'VPOS', 'C11.1': 'VPOS', 'C11.2': 'GND', 'C27.1': 'GND', 'C27.2': 'VPOS',
    'U1.19': 'n_VPOS_DIS', 'R27.2': 'n_VPOS_DIS', 'R27.1': 'VPOS',
    'U1.3': 'VNEG', 'C10.1': 'VNEG', 'C10.2': 'GND', 'C28.1': 'GND', 'C28.2': 'VNEG',
    'U1.9': 'n_VNEG_DIS', 'R28.2': 'n_VNEG_DIS', 'R28.1': 'VNEG',

    # ---- VCOM
    'U1.15': 'VCOM', 'C16.1': 'VCOM', 'C16.2': 'GND', 'C33.1': 'VCOM', 'C33.2': 'GND',

    # ---- switched 3.3 V to the panel
    'U1.46': 'EPD_3V3', 'C15.1': 'EPD_3V3', 'C15.2': 'GND',

    # ---- thermistor.  See THERMISTOR note.
    'U1.47': 'n_TS', 'R17.2': 'n_TS', 'R17.1': 'GND',
    'R18.2': 'n_TS', 'R18.1': 'GND',          # DNP
    'R29.1': 'n_TS',                           # panel side arrives via R29, see J1.22

    # ---- PMIC control, via the expander
    'U1.5': 'TPS_WAKE', 'U1.21': 'TPS_PWRUP', 'U1.12': 'TPS_COM_CTRL',
    'U1.23': 'TPS_PGOOD', 'U1.2': 'TPS_nINT',
    'U1.17': 'SCL', 'U1.18': 'SDA',
    'R13.1': 'TPS_PGOOD', 'R13.2': '3V3',
    'R14.1': 'TPS_nINT', 'R14.2': '3V3',

    # ---- TPS65185 pins TI lists as not internally connected
    'U1.11': None, 'U1.13': None, 'U1.20': None, 'U1.38': None, 'U1.39': None,

    # ---- I/O expander
    'U2.24': '3V3', 'U2.12': 'GND', 'U2.22': 'SCL', 'U2.23': 'SDA',
    'U2.21': 'GND', 'U2.2': 'GND', 'U2.3': 'GND',          # A0 A1 A2 -> 0x20
    'U2.1': 'n_IOX_INT', 'R10.1': 'n_IOX_INT', 'R10.2': '3V3',
    'U2.4': 'TPS_PWRUP', 'U2.5': 'TPS_WAKE', 'U2.6': 'TPS_PGOOD',
    'U2.7': 'TPS_nINT', 'U2.8': 'TPS_COM_CTRL',
    # P05-P07 fed the removed J4 header. Marked no-connect rather than left as isolated labels,
    # so ERC can tell a deliberate spare from a forgotten one. Eleven spare pins in total.
    'U2.9': None, 'U2.10': None, 'U2.11': None,
    **{f'U2.{p}': None for p in range(13, 21)},            # P10..P17 spare
    'C34.1': 'GND', 'C34.2': '3V3',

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
    'J1.22': 'n_TS_PANEL', 'R29.2': 'n_TS_PANEL',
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

# --------------------------------------------------------------------------- THERMISTOR
THERMISTOR = """
This corrects review finding C2, which said the panel's own thermistor "sits unconnected at J1".
It is not unconnected - the imported schematic links it to the PMIC's TS pin through jumper R29,
and the panel's AGND through R34. What is actually wrong is worse:

    R18 (NCP18XH103, a 10k NTC on the board) and the panel's thermistor are BOTH on the TS net.

Two 10k NTCs in parallel read about 5k, which the TPS65185 interprets as a far hotter panel than
reality - and TS is what it uses to temperature-compensate VCOM and the waveform. That is exactly
the mechanism that produces the banding R-01 says must not happen, and it would have been very
hard to diagnose from the symptom.

Fix: keep the panel's thermistor (R29 fitted), make the board NTC R18 DNP. The panel's sensor is
the right one anyway - it measures the glass rather than the inside of a sealed enclosure next to
a warm ESP32. R18's footprint stays so a board-only fallback can be fitted if the panel's sensor
turns out to be unusable.
"""

# --------------------------------------------------------------------------- REMAP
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
    # KiCad parses a reference as <prefix><number>; a name like TP_VBUS has no number,
    # so the whole schematic counted as unannotated. The probed net is the label - it is
    # emitted as the symbol's Value and is what shows on the sheet and the silkscreen.
    # Numbered explicitly rather than auto-assigned: inserting one here must not silently
    # renumber every test point downstream of it on a board that is already fabricated.
    ('TP29', 'VPOS'),
    ('TP30', 'VNEG'),
    ('TP31', 'VGG'),
    ('TP32', 'VEE'),
    ('TP33', 'VCOM'),
    ('TP34', 'EPD_3V3'),
    ('TP35', 'n_TS'),  # PANEL_TS
    ('TP36', 'n_VN'),  # VN
    ('TP37', 'n_VB'),  # VB
    ('TP38', 'TPS_PWRUP'),  # PWRUP
    ('TP39', 'TPS_WAKE'),  # WAKE
    ('TP40', 'TPS_PGOOD'),  # PGOOD
    ('TP41', 'TPS_nINT'),  # nINT
    ('TP42', 'TPS_COM_CTRL'),  # COM_CTRL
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
