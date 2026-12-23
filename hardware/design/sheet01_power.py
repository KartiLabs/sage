"""Sheet 01 — power: USB-C, ESD, charger, battery, power path, rails.

The reviewable source for this sheet. Every connection and every value is here, with its reason,
so the sheet can be checked against datasheets without reading S-expressions. The KiCad sheet is
generated from this and is then a normal file.

Net naming: UPPER_CASE globals cross sheets; names starting with `n_` are local to this sheet.

Changes from the imported design are marked CHANGE with the finding they come from. Everything
else must reproduce the import exactly — `tools/netlist_diff.py` enforces that.
"""

SHEET = '01-power'
# What the title block calls this sheet - a reader sees this, not the file name.
SHEET_TITLE = 'Power: USB-C, charging, rails'

# What each block is called on the drawing. A reader should be able to point at a box
# and say what it does; the reference designator alone does not tell them.
BLOCK_TITLES = {
    'IC2': 'BATTERY CHARGER',
    'IC3': '3V3 REGULATOR',
    'IC4': 'USB ESD',
    'IC5': '1V8 REGULATOR',
    'J3': 'USB-C INPUT',
    'JP1': 'RAIL JUMPER',
    'P1': 'BATTERY',
    'Q1': 'LOAD SWITCH',
    'Q2': 'LOAD SWITCH',
    'S3': 'SHIP-MODE SWITCH',
}

# Design intent printed on the sheet, beside the block it belongs to. The reason a value
# is what it is belongs next to the value - someone at the bench reads the PDF, not this
# file. Keep these short and keep them sourced.
NOTES = [
    ('IC2',
     'Charge current is set by R20. TI: RISET = KISET / IOUT = 540 / 0.5 A = 1080 R; 1k07 fitted.'),
    ('IC2',
     "The TS pin is why this is a BQ24040 and not the MCP73831: R-24 asks for charging only within the cell's safe range, and the MCP73831 has no thermistor input."),
    ('IC4',
     'D+/D- flow THROUGH the clamp - connector on pins 1/3, MCU on 6/4. The import left pin 6 floating, which took the clamp out of circuit.'),
]



# --------------------------------------------------------------------------- parts
# (ref, lib_id, value, footprint, note)
PARTS = [
    # ---- USB-C input
    ('J3',  'Connector:USB_C_Receptacle_USB2.0_16P', 'USB-C', 'Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal',
     'Only external port. Bottom edge of the board, centred - fixed by the enclosure'),
    ('R22', 'Device:R', '5k1', 'Resistor_SMD:R_0603_1608Metric', 'CC1 pull-down, UFP sink termination'),
    ('R23', 'Device:R', '5k1', 'Resistor_SMD:R_0603_1608Metric', 'CC2 pull-down'),
    ('IC4', 'Power_Protection:USBLC6-2SC6', 'USBLC6-2SC6', 'Package_TO_SOT_SMD:SOT-23-6',
     'CHANGE (review C3): D+ now flows THROUGH pins 1->6 instead of leaving pin 6 floating'),
    ('C36', 'Device:C', '10u', 'Capacitor_SMD:C_0805_2012Metric', 'VBUS bulk'),
    ('R21', 'Device:R', '4k7', 'Resistor_SMD:R_0603_1608Metric',
     'Discharges VBUS in about 0.1 s so Q1 turns on at unplug. 100k took 2 s and browned out 3V3'),

    # ---- Charger.  CHANGE (review S3 / X8): MCP73831 -> BQ24040, which has a TS pin.
    # R-24 asks for charging only within the cell's safe range. The MCP73831 has no thermistor
    # input and no enable, so R-24 could not be met at all.
    ('IC2', 'Karti:BQ24040DSQ', 'BQ24040', 'Package_DFN_QFN:Texas_DSQ0010A_WSON-10-1EP_2x2mm_P0.4mm_EP0.9x1.5mm',   # TO AUTHOR - not in KiCad stock
     'Li-ion charger with JEITA temperature-limited charging'),
    # CHANGE (layout): was a hand-authored Karti:TI_DSQ land pattern whose exposed pad
    # touched all nine signal pads - every one of them shorted to GND, which no ERC or
    # netlist check can see because it is geometry, not connectivity. KiCad ships TI's own
    # DSQ0010A pattern with 0.2 mm of clearance; the hand-authored one also numbered the
    # pads the wrong way round. Deleted rather than repaired.
    ('R20', 'Device:R', '1k07', 'Resistor_SMD:R_0603_1608Metric',
     'ISET. TI: RISET = KISET/IOUT = 540/0.5 = 1080R for 500 mA fast charge'),
    ('R35', 'Device:R', '2k', 'Resistor_SMD:R_0603_1608Metric',
     'PRE-TERM. TI: 2k gives termination at IOUT/10 (50 mA) and precharge at IOUT/5 (100 mA)'),
    ('R36', 'Device:R', '250k', 'Resistor_SMD:R_0603_1608Metric',
     'TS to GND. TI: stops the part entering TTDM mode when a pack with a thermistor is removed '
     '- which happens constantly on an EVT bench'),
    ('JP1', 'Jumper:SolderJumper_3_Open', 'ISET2', 'Jumper:SolderJumper-3_P1.3mm_Bridged12_Pad1.0x1.5mm',
     'ISET2 input current limit: high = 500 mA, float = 100 mA, low = ISET. Bridged high as built: '
     'an open jumper floats, which is 100 mA and can time out before the cell is full'),
    ('C41', 'Device:C', '10u', 'Capacitor_SMD:C_0805_2012Metric', 'Charger IN bypass, TI 1-10uF'),
    ('C42', 'Device:C', '10u', 'Capacitor_SMD:C_0805_2012Metric', 'Charger OUT bypass, TI 1-10uF'),

    # ---- Battery.  CHANGE (decision D2 + X8): the 2-pin JST S2B-PH-K-S is deleted - it was
    # ~6.0 mm tall against a 4.3 mm cavity, the single tallest part on the board. Replaced by
    # three keyed solder pads, because R-24's NTC needs a third conductor.
    ('P1',  'Connector_Generic:Conn_01x03', 'BATT B+/NTC/B-', 'Karti:Batt_Pads_3P_Keyed',
     'Soldered cell leads. Pack carries a 10k NTC at 25C'),
    ('C35', 'Device:C', '10u', 'Capacitor_SMD:C_0805_2012Metric', 'VBATT bulk'),
    ('C37', 'Device:C', '100n', 'Capacitor_SMD:C_0603_1608Metric', 'VBATT local'),

    # ---- Power path (unchanged from the import - reviewed and found coherent)
    ('D5',  'Device:D_Schottky', 'B5819W', 'Diode_SMD:D_SOD-123', 'VBUS feeds VSYS'),
    ('Q1',  'Transistor_FET:Q_PMOS_GSD', 'DMG2305UX', 'Package_TO_SOT_SMD:SOT-23',
     'Isolates the battery while USB is present'),
    ('Q2',  'Transistor_FET:Q_PMOS_GSD', 'DMG2305UX', 'Package_TO_SOT_SMD:SOT-23', 'Ship-mode load switch'),
    ('S3',  'Switch:SW_SPDT', 'JS102011SAQN', 'Button_Switch_SMD:SW_SPDT_CK_JS102011SAQN',
     'Ship mode. Board right edge (left seen from the front), Y 24 - fixed by the enclosure'),

    # ---- Rails.  X7 swapped the RT9080 for an AP2112K so no symbol had to be drawn, on condition
    # that its quiescent current fitted. It does not: 55 uA typical against a ~30 uA sleep target
    # for the whole product. Back to the RT9080 (2 uA) on 2026-12-22. Same pin order, so the
    # AP2112K symbol is kept as the drawing; the VALUE is the part to buy.
    ('IC3', 'Regulator_Linear:AP2112K-3.3', 'RT9080-33GJ5', 'Package_TO_SOT_SMD:TSOT-23-5',
     '3V3, 600 mA, 2 uA quiescent. Input 5.5 V max'),
    ('C14', 'Device:C', '10u', 'Capacitor_SMD:C_0805_2012Metric', '3V3 LDO input'),
    ('C17', 'Device:C', '10u', 'Capacitor_SMD:C_0805_2012Metric', 'VSYS_SW bulk (from the import)'),
    ('C29', 'Device:C', '10u', 'Capacitor_SMD:C_0805_2012Metric', 'VSYS_SW bulk (from the import)'),
    ('C39', 'Device:C', '1u',  'Capacitor_SMD:C_0603_1608Metric', '3V3 LDO input local'),
    ('C2',  'Device:C', '10u', 'Capacitor_SMD:C_0805_2012Metric', '3V3 LDO output'),
    ('C3',  'Device:C', '100n','Capacitor_SMD:C_0603_1608Metric', '3V3 LDO output local'),
    ('C4',  'Device:C', '100n','Capacitor_SMD:C_0603_1608Metric', '3V3 local (from the import)'),

    # ---- CHANGE (review C1 / X4): new 1.8 V rail. The panel carries its own SPI flash holding
    # the waveform for that lot, on a 1.8 V supply. Without it we run a generic waveform, which
    # is how banding appears - and R-01 is the claim the product is sold on.
    # EN is driven from the MCU so the rail is off in sleep.
    ('IC5', 'Regulator_Linear:AP2112K-1.8', 'AP2112K-1.8', 'Package_TO_SOT_SMD:SOT-23-5',
     'Panel waveform flash supply, gated by the MCU'),
    ('C43', 'Device:C', '1u',  'Capacitor_SMD:C_0603_1608Metric', '1V8 input'),
    ('C44', 'Device:C', '1u',  'Capacitor_SMD:C_0603_1608Metric', '1V8 output'),

    # ---- Charge indicator. R-17 wants charging / charged / low battery; this is the charging
    # one, lit only while USB is present, and LED1 on sheet 02 is the other.
    ('LED2','Device:LED', 'CHARGE', 'LED_SMD:LED_0603_1608Metric', 'Front light pipe, shared window'),
    ('R19', 'Device:R', '1k', 'Resistor_SMD:R_0603_1608Metric', 'LED2 series'),
    # The BQ24040's ~CHG is an OPEN COLLECTOR. Without this it can only ever pull low:
    # when charging stops it goes high-impedance and CHG_STAT floats, because the only
    # other thing on the node is LED2's cathode through R19, and an LED below its forward
    # voltage conducts nothing. The MCU could not read it and TP11 read nothing either.
    # LED2's anode is VBUS, not 3V3, so D6 keeps the LED branch off the MCU pin: without it, USB
    # in with the ship switch off fed about 3 mA backwards into an unpowered ESP32.
    ('D6', 'Device:D_Schottky', 'B5819W', 'Diode_SMD:D_SOD-123', 'Lets ~CHG pull IO3 low, blocks VBUS from reaching it'),
    ('R41', 'Device:R', '10k', 'Resistor_SMD:R_0603_1608Metric',
     '~CHG pull-up: open collector into IC1 IO3, and drives GPIO3 so the strap is not floating'),

    # ---- Battery sense
    ('R6',  'Device:R', '1M', 'Resistor_SMD:R_0603_1608Metric', 'VBATT divider high side'),
    ('R8',  'Device:R', '1M', 'Resistor_SMD:R_0603_1608Metric', 'VBATT divider low side'),
    ('C8',  'Device:C', '100n','Capacitor_SMD:C_0603_1608Metric', 'ADC filter'),
]

# --------------------------------------------------------------------------- connections
# ref.pin -> net
NETS = {
    # USB-C
    # Source side of JR1: the connector feeds VBUS_RAW, the jumper passes it to VBUS.
    'J3.A4': 'VBUS_RAW', 'J3.B9': 'VBUS_RAW', 'J3.B4': 'VBUS_RAW', 'J3.A9': 'VBUS_RAW',
    'J3.A1': 'GND', 'J3.B12': 'GND', 'J3.B1': 'GND', 'J3.A12': 'GND',
    'J3.SH': 'GND',           # one shield pin in the KiCad symbol, not S1..S4
    'J3.A8': None, 'J3.B8': None,   # SBU1/SBU2 unused
    'J3.A5': 'n_CC1', 'J3.B5': 'n_CC2',
    'R22.1': 'n_CC1', 'R22.2': 'GND',
    'R23.1': 'n_CC2', 'R23.2': 'GND',
    # D+/D- flow THROUGH the clamp: connector on 1/3, MCU on 6/4  (CHANGE, C3)
    'J3.A6': 'n_USB_DP_CON', 'J3.B6': 'n_USB_DP_CON',
    'J3.A7': 'n_USB_DM_CON', 'J3.B7': 'n_USB_DM_CON',
    'IC4.1': 'n_USB_DP_CON', 'IC4.6': 'USB_DP',
    'IC4.3': 'n_USB_DM_CON', 'IC4.4': 'USB_DM',
    'IC4.2': 'GND', 'IC4.5': 'VBUS',
    'C36.1': 'VBUS', 'C36.2': 'GND',
    'R21.1': 'VBUS', 'R21.2': 'GND',

    # Charger
    'IC2.1': 'VBUS',          # IN
    'IC2.2': 'n_ISET',        # ISET
    'IC2.3': 'GND',           # VSS
    'IC2.4': 'n_PRETERM',     # PRE-TERM
    'IC2.5': 'CHG_PG',        # PG, open drain -> MCU
    'IC2.6': None,            # NC - TI: do not connect, do not route through
    'IC2.7': 'n_ISET2',       # ISET2
    'IC2.8': 'CHG_STAT',      # CHG, open drain -> MCU
    'IC2.9': 'BATT_TS',       # TS
    'IC2.10': 'VBATT',        # OUT
    'IC2.11': 'GND',          # thermal pad -> VSS and ground plane
    'R20.1': 'n_ISET', 'R20.2': 'GND',
    'R35.1': 'n_PRETERM', 'R35.2': 'GND',
    'R36.1': 'BATT_TS', 'R36.2': 'GND',
    'JP1.1': 'VBUS', 'JP1.2': 'n_ISET2', 'JP1.3': 'GND',
    'C41.1': 'VBUS', 'C41.2': 'GND',
    'C42.1': 'VBATT', 'C42.2': 'GND',

    # Battery
    'P1.1': 'VBATT_CELL', 'P1.2': 'BATT_TS', 'P1.3': 'GND',   # cell side of JR6
    'C35.1': 'VBATT', 'C35.2': 'GND',
    'C37.1': 'VBATT', 'C37.2': 'GND',

    # Power path
    # KiCad D_Schottky numbers pin 1 = K and pin 2 = A, which is the opposite of the Altium
    # symbol this replaces. Drawn straight across, the diode would be reversed and the board
    # would never run from USB. Caught by tools/check_sheet.py.
    'D5.1': 'VSYS_RAW',       # K - source side of JR2
    'D5.2': 'VBUS',           # A
    'Q1.1': 'VBUS', 'Q1.2': 'VSYS_RAW', 'Q1.3': 'VBATT',    # G, S, D - S is source side of JR2
    'S3.1': 'VSYS', 'S3.2': 'SYS_ON', 'S3.3': 'GND',        # NC, COM, NO
    'Q2.1': 'SYS_ON', 'Q2.2': 'VSYS', 'Q2.3': 'VSYS_SW_RAW',   # D is source side of JR3

    # 3V3 rail
    'IC3.1': 'VSYS_SW', 'IC3.2': 'GND', 'IC3.3': 'VSYS_SW', 'IC3.5': '3V3_RAW',
    'C14.1': 'VSYS_SW', 'C14.2': 'GND',
    'C17.1': 'VSYS_SW', 'C17.2': 'GND',
    'C29.1': 'VSYS_SW', 'C29.2': 'GND',
    'C39.1': 'GND', 'C39.2': 'VSYS_SW',
    'C2.1': '3V3', 'C2.2': 'GND',
    'C3.1': 'GND', 'C3.2': '3V3',
    'C4.1': 'GND', 'C4.2': '3V3',

    # 1V8 rail (new)
    'IC5.1': '3V3', 'IC5.2': 'GND', 'IC5.3': 'EPD_1V8_EN', 'IC5.5': '1V8_RAW',
    'C43.1': '3V3', 'C43.2': 'GND',
    'C44.1': '1V8', 'C44.2': 'GND',

    # Charge indicator: BQ24040 CHG is open drain and pulls low while charging
    'LED2.2': 'VBUS', 'LED2.1': 'n_LED2_K',
    'R19.1': 'n_LED2_K', 'R19.2': 'CHG_STAT',
    'D6.1': 'CHG_STAT', 'D6.2': 'CHG_MCU',      # K toward ~CHG
    'R41.1': '3V3', 'R41.2': 'CHG_MCU',

    # Battery sense
    'R6.1': 'ADC_BATT', 'R6.2': 'ADC_DIV',   # JR7 feeds the divider from VBATT
    'R8.1': 'GND', 'R8.2': 'ADC_BATT',
    'C8.1': 'GND', 'C8.2': 'ADC_BATT',
}

# --------------------------------------------------------------------------- EVT provisions
# Ty, 2026-12-01: EVT is where the electronics must be easiest to troubleshoot and correct on the
# bench. Test pads cost board area, not parts. The series jumpers are how EVT exit criterion 8
# (measure sleep and active currents) is actually performed - without them, measuring a 30 uA
# sleep current per rail means cutting traces.
TEST_POINTS = [
    # WHICH NETS EARN A TEST POINT (2026-12-02). Ty: some of these were "added to be
    # added, rather than useful". The rule applied, so the next one can be argued with:
    #
    #   A net earns a pad when the pad is the ONLY practical access to it, or when the net
    #   carries something you must watch over time - a rail, or a waveform. It does NOT
    #   earn one when a connector, jumper or switch that is FITTED DURING EVT already
    #   presents that same net on a pad you can touch.
    #
    # Six were removed on that rule, not on a count: TP8 (second GND - TP7 is the scope
    # reference), TP10 (SYS_ON - a static level on S3's own 3-pad land pattern), TP15/TP16
    # (n_EN, n_BOOT - S1 and S2 exist to drive exactly those nets and their pads are the
    # access), TP17/TP18 (UART_TX, UART_RX - J2 IS the UART header; you are already plugged
    # into it). Numbers are NOT reused: a gap is cheaper than a renumber on a fabricated
    # board, and it leaves a trace that something was removed.
    #
    # Deliberately kept, because the rule says so and someone will ask:
    #   TP27/TP28  spare GPIOs that go nowhere else - that is the point. A bench wire is
    #              how a function gets added without a respin.
    #   TP43-TP45  panel control lines. J1 is a 0.4 mm 44-way FPC; it cannot be probed.
    #   TP24/TP25  two chip selects on one SPI bus - without both you cannot tell which
    #              device the bus is talking to.
    # KiCad parses a reference as <prefix><number>; a name like TP_VBUS has no number,
    # so the whole schematic counted as unannotated. The probed net is the label - it is
    # emitted as the symbol's Value and is what shows on the sheet and the silkscreen.
    # Numbered explicitly rather than auto-assigned: inserting one here must not silently
    # renumber every test point downstream of it on a board that is already fabricated.
    ('TP1', 'VBUS'),
    ('TP2', 'VSYS'),
    ('TP3', 'VSYS_SW'),
    ('TP4', 'VBATT'),
    ('TP5', '3V3'),
    ('TP6', '1V8'),
    ('TP7', 'GND'),  # GND1
    ('TP9', 'ADC_BATT'),
    ('TP11', 'CHG_STAT'),  # CHG
    ('TP12', 'CHG_PG'),  # PG
    ('TP13', 'BATT_TS'),
    ('TP14', 'EPD_1V8_EN'),  # 1V8_EN
]

# Series 0R jumpers: (ref, upstream net, downstream net). Lift one to meter that rail in place.
# Each jumper sits IN SERIES: the rail's source feeds <net>_RAW and the jumper passes it to the
# net the loads sit on. An earlier draft had these as stubs off the live rail, which looks the
# same on a schematic and measures nothing.
RAIL_JUMPERS = [
    ('JR1', 'VBUS_RAW',     'VBUS'),      # everything drawn from USB
    ('JR2', 'VSYS_RAW',     'VSYS'),      # system current after the power path merges
    ('JR3', 'VSYS_SW_RAW',  'VSYS_SW'),   # post-ship-switch
    ('JR4', '3V3_RAW',      '3V3'),       # whole 3V3 load, incl. sleep current
    ('JR5', '1V8_RAW',      '1V8'),       # panel flash rail
    ('JR6', 'VBATT_CELL',   'VBATT'),     # true cell current, charger included
    ('JR7', 'VBATT',        'ADC_DIV'),   # lift to take the divider's 2.1 uA out of a measurement
]

# --------------------------------------------------------------------------- open items
OPEN = [
    "FOOTPRINTS TO AUTHOR (Karti library, none exist yet): TI_DSQ_WSON-10-1EP_2x2mm "
    "(BQ24040), WSON-8-1EP_8x6mm (W25N01GV), Panasonic_AXE544127_44P_0.4mm (numbered odd/even, as E Ink draws it), "
    "CK_JS102011SAQN, Batt_Pads_3P_Keyed, L_Wuerth_WE-LQS_4018. Six footprints; stock covers "
    "everything else.",
    "Brown-out threshold: two series P-FETs plus LDO dropout put the practical floor near a "
    "3.4 V cell. R-22 must be set from that, not from the cell datasheet minimum. Costs the "
    "bottom 10-15% of capacity, which the 3.3x margin on R-21 can afford.",
    "The R6/R8 divider draws 2.1 uA continuously - 7% of the sleep budget. JR7 lets it be "
    "measured and lifted; consider a FET gate if the measurement says it matters.",
    "W25N01GV (sheet 02) standby is 10 uA against the same budget. Its supply may want gating "
    "too - decide once sleep current is measured.",
]
