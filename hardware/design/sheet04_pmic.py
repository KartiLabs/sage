"""Sheet 04 — EPD power: the TPS65185 PMIC and its rail generation.

Split out of sheet 03 on 2026-12-01. U1 owned 39 of that sheet's 51 parts: it was not one
block among several, it was the sheet, and its decoupling had nowhere to sit beside the
pins it serves. The panel connector and the I/O expander stayed behind on 03-epd.

Nets crossing the split (TPS_*, VCOM, EPD_3V3, n_TS_PANEL, the supplies) are emitted as
global labels; the generator works out which nets span sheets rather than being told.
"""

SHEET = '04-pmic'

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
    ('C34', 'Device:C', '100n', 'Capacitor_SMD:C_0603_1608Metric', 'U2 decoupling'),
    ('C22', 'Device:C', '100n', 'Capacitor_SMD:C_0603_1608Metric', 'U1 3V3 decoupling'),
    ('R13', 'Device:R', '10k',  'Resistor_SMD:R_0603_1608Metric', 'PWR_GOOD pull-up'),
    ('R14', 'Device:R', '10k',  'Resistor_SMD:R_0603_1608Metric', 'nINT pull-up'),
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
    **{f'U2.{p}': None for p in range(13, 21)},            # P10..P17 spare
    'C34.1': 'GND', 'C34.2': '3V3',
    'R29.2': 'n_TS_PANEL',
}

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
]
