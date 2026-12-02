"""Sheet 02 — MCU: ESP32-S3 module, SPI NAND, panel-flash level shifter, UI, programming.

Reviewable source for this sheet. Conventions as sheet 01.

The GPIO budget on this sheet is the tightest thing in the design — see BUDGET at the bottom.
"""

SHEET = '02-mcu'
# What the title block calls this sheet - a reader sees this, not the file name.
SHEET_TITLE = 'MCU: ESP32-S3, storage, level shifting'

# Footprint pads the symbol deliberately does not model. Anything NOT listed here is a
# footprint/symbol mismatch and fails the gate - that is the scrambled-footprint class of
# defect, which passes ERC and the netlist check and kills the board.
UNMODELLED_PADS = {
    # U3's WSON-8 exposed pad. Winbond gives the pinout only as a drawing and rev L does
    # not state whether the pad should be grounded or left floating, so it is left
    # UNCONNECTED rather than tied to a net on a guess - an unconnected pad is never a
    # short, a wrongly grounded one can be. OPEN: read the rev L package section and
    # decide before EVT.
    'U3': ['9'],
}


# What each block is called on the drawing. A reader should be able to point at a box
# and say what it does; the reference designator alone does not tell them.
BLOCK_TITLES = {
    'IC1': 'ESP32-S3 MODULE',
    'J2': 'UART HEADER',
    'U3': 'SPI NAND FLASH',
    'U4': 'LEVEL SHIFTER',
}

# Design intent printed on the sheet, beside the block it belongs to. The reason a value
# is what it is belongs next to the value - someone at the bench reads the PDF, not this
# file. Keep these short and keep them sourced.
NOTES = [
    ('IC1',
     'IO0 is a strapping pin: held low at reset the module enters the serial bootloader. S2 pulls it down, R5 holds it up.'),
    ('U4',
     'Shifts the panel waveform flash bus between the 3V3 MCU side and the 1V8 panel side.'),
]



PARTS = [
    # ---- MCU
    # CHANGE (layout): the stock footprint's 12 thermal vias use a 0.2 mm drill, which is an
    # advanced tier at both fabs. The Karti variant opens them to 0.3 mm - annular 0.15 mm,
    # hole-to-hole 0.69 mm, both inside the house rules - and is otherwise identical to the
    # KiCad stock footprint. The SYMBOL is still the stock one.
    ('IC1', 'RF_Module:ESP32-S3-WROOM-1', 'ESP32-S3-WROOM-1-N16R8',
     'Karti:ESP32-S3-WROOM-1_ThermalVias0.3mm',
     'Pre-certified module; modular FCC/ISED grant (R-40)'),
    ('C38', 'Device:C', '100n', 'Capacitor_SMD:C_0603_1608Metric', 'IC1 3V3 local'),
    ('C6',  'Device:C', '10u',  'Capacitor_SMD:C_0805_2012Metric', 'IC1 3V3 bulk'),

    # ---- Reset / boot.  EVT only: DNP for production, replaced by pads (parts.md).
    ('R1',  'Device:R', '10k',  'Resistor_SMD:R_0603_1608Metric', 'EN pull-up'),
    ('C1',  'Device:C', '100n', 'Capacitor_SMD:C_0603_1608Metric', 'EN RC delay'),
    ('S1',  'Switch:SW_Push', 'EN',   'Button_Switch_SMD:SW_SPST_TL3342', 'EVT only, DNP in production'),
    ('R5',  'Device:R', '10k',  'Resistor_SMD:R_0603_1608Metric', 'IO0 pull-up'),
    ('S2',  'Switch:SW_Push', 'BOOT', 'Button_Switch_SMD:SW_SPST_TL3342', 'EVT only, DNP in production'),

    # ---- SPI NAND.  CHANGE (punch item 2): 1 Gbit soldered storage, >=200 frames (R-03).
    # Standby is 10 uA against a ~30 uA sleep budget, so it gets its own rail jumper (JR8) and
    # the firmware must use deep power-down. Decide on gating once sleep current is measured.
    ('U3',  'Karti:W25N01GV', 'W25N01GV', 'Package_SON:WSON-8-1EP_8x6mm_P1.27mm_EP3.4x4.3mm',
     '1 Gbit SPI NAND, 2.7-3.6 V, shares the SPI bus with the panel flash'),
    ('C45', 'Device:C', '100n', 'Capacitor_SMD:C_0603_1608Metric', 'U3 decoupling'),
    ('R37', 'Device:R', '10k',  'Resistor_SMD:R_0603_1608Metric', 'U3 /CS pull-up, idle high'),
    ('R39', 'Device:R', '10k',  'Resistor_SMD:R_0603_1608Metric',
     'U3 /WP pull-up. Through a resistor, not hard-tied, so write protect can be driven later'),
    ('R40', 'Device:R', '10k',  'Resistor_SMD:R_0603_1608Metric', 'U3 /HOLD pull-up'),

    # ---- Panel waveform flash level shifter.  CHANGE (review C1 / X4).
    # The panel's own SPI flash holds the waveform for that panel lot, and it runs at 1.8 V.
    # The ESP32-S3's GPIOs are 3.3 V with VIH = 0.75*VDD = 2.48 V, so a 1.8 V high would never
    # be read as a high. Level translation is mandatory, not optional - and it is probably why
    # the original design left the flash unconnected.
    ('U4',  'Logic_LevelTranslator:TXB0104PW', 'TXB0104',
     'Package_SO:TSSOP-14_4.4x5mm_P0.65mm',
     'VERIFY: TXB auto-direction with this flash. Alternative is 4x 74LVC1T45, direction-driven'),
    ('R38', 'Device:R', '10k', 'Resistor_SMD:R_0603_1608Metric',
     'U4 OE pull-down: shifter disabled at boot and in sleep, before firmware drives it'),
    ('C46', 'Device:C', '100n', 'Capacitor_SMD:C_0603_1608Metric', 'U4 VCCA (3V3)'),
    ('C47', 'Device:C', '100n', 'Capacitor_SMD:C_0603_1608Metric', 'U4 VCCB (1V8)'),

    # ---- UI
    # CHANGE: TL3330 is TOP-actuated and cannot work on a side-edge opening. TL3342 is the
    # side-actuated part already used for S1/S2, and its 160 gf (1.57 N) is inside the
    # enclosure's <=2.0 N press-force budget.
    ('SW1', 'Switch:SW_Push', 'TL3342 NEXT', 'Button_Switch_SMD:SW_SPST_TL3342',
     'Right side edge, Y 58. IO4 is an RTC GPIO so it wakes from deep sleep (R-15)'),
    ('SW2', 'Switch:SW_Push', 'TL3342 PREV', 'Button_Switch_SMD:SW_SPST_TL3342',
     'Right side edge, Y 42'),
    ('R2',  'Device:R', '10k',  'Resistor_SMD:R_0603_1608Metric', 'NEXT pull-up'),
    ('R7',  'Device:R', '10k',  'Resistor_SMD:R_0603_1608Metric', 'PREV pull-up'),
    ('C5',  'Device:C', '100n', 'Capacitor_SMD:C_0603_1608Metric', 'NEXT debounce'),
    ('C9',  'Device:C', '100n', 'Capacitor_SMD:C_0603_1608Metric', 'PREV debounce'),
    ('LED1','Device:LED', 'STATUS', 'LED_SMD:LED_0603_1608Metric',
     'Front face (X 0, Y 2.2), light pipe. Charging / charged / low battery (R-17)'),
    ('R9',  'Device:R', '1k',   'Resistor_SMD:R_0603_1608Metric', 'LED1 series'),

    # ---- I2C pull-ups (bus shared with the PMIC on sheet 03)
    ('R3',  'Device:R', '4k7',  'Resistor_SMD:R_0603_1608Metric', 'SDA pull-up'),
    ('R4',  'Device:R', '4k7',  'Resistor_SMD:R_0603_1608Metric', 'SCL pull-up'),

    # ---- Programming / debug.  EVT only.
    ('J2',  'Connector_Generic:Conn_01x04', 'UART', 'Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical',
     '3V3 / GND / TX / RX. Pogo pads in production (parts.md)'),
]

NETS = {
    # ---- supply and ground
    'IC1.2': '3V3_MCU', 'IC1.1': 'GND',   # load side of JR9
    # KiCad's ESP32-S3-WROOM-1 has 41 pins and groups the ground pads; the Altium symbol spread
    # them over 40..49. Caught by tools/check_sheet.py.
    'IC1.40': 'GND', 'IC1.41': 'GND',
    'C38.1': 'GND', 'C38.2': '3V3_MCU',
    'C6.1': 'GND', 'C6.2': '3V3_MCU',

    # ---- reset / boot
    'IC1.3': 'n_EN', 'R1.1': 'n_EN', 'R1.2': '3V3',
    'C1.1': 'GND', 'C1.2': 'n_EN',
    'S1.1': 'n_EN', 'S1.2': 'GND',
    'IC1.27': 'n_BOOT', 'R5.1': 'n_BOOT', 'R5.2': '3V3',
    'S2.1': 'n_BOOT', 'S2.2': 'GND',

    # ---- panel parallel bus (unchanged from the import)
    'IC1.6': 'EPD_DB0', 'IC1.7': 'EPD_DB1', 'IC1.17': 'EPD_DB2', 'IC1.18': 'EPD_DB3',
    'IC1.10': 'EPD_DB4', 'IC1.11': 'EPD_DB5', 'IC1.12': 'EPD_DB6', 'IC1.19': 'EPD_DB7',
    'IC1.9': 'EPD_XCL', 'IC1.8': 'EPD_XLE', 'IC1.20': 'EPD_XSTL',
    'IC1.21': 'EPD_SPV', 'IC1.22': 'EPD_CKV',

    # ---- USB (native) and UART
    'IC1.13': 'USB_DM', 'IC1.14': 'USB_DP',
    'IC1.36': 'UART_RX', 'IC1.37': 'UART_TX',
    # Pin order matches the import deliberately: J2.2 = RX (to RXD0), J2.3 = TX (to TXD0).
    # An existing cable or adapter may assume it, and silently swapping a programming header
    # is a bench afternoon nobody gets back.
    'J2.1': '3V3', 'J2.2': 'UART_RX', 'J2.3': 'UART_TX', 'J2.4': 'GND',

    # ---- I2C to the PMIC (sheet 03)
    'IC1.32': 'SDA', 'IC1.33': 'SCL',
    'R3.1': 'SDA', 'R3.2': '3V3',
    'R4.1': 'SCL', 'R4.2': '3V3',

    # ---- UI
    'IC1.4': 'n_NEXT', 'SW1.1': 'n_NEXT', 'SW1.2': 'GND',
    'R2.1': 'n_NEXT', 'R2.2': '3V3', 'C5.1': 'GND', 'C5.2': 'n_NEXT',
    'IC1.5': 'n_PREV', 'SW2.1': 'n_PREV', 'SW2.2': 'GND',
    'R7.1': 'n_PREV', 'R7.2': '3V3', 'C9.1': 'GND', 'C9.2': 'n_PREV',
    'IC1.38': 'n_LED', 'LED1.2': 'n_LED',      # LED1.2 = A, driven from IO2
    'LED1.1': 'n_LED1_K', 'R9.2': 'n_LED1_K', 'R9.1': 'GND',

    # ---- battery sense (divider on sheet 01)
    'IC1.39': 'ADC_BATT',

    # ---- shared SPI bus: NAND at 3V3 direct, panel flash at 1V8 through U4
    'IC1.23': 'SPI_CLK', 'IC1.34': 'SPI_MOSI', 'IC1.35': 'SPI_MISO',
    'IC1.31': 'n_NAND_CS',
    'U3.6': 'SPI_CLK', 'U3.5': 'SPI_MOSI', 'U3.2': 'SPI_MISO',
    'U3.1': 'n_NAND_CS', 'U3.8': '3V3_NAND', 'U3.4': 'GND',
    'U3.3': 'n_NAND_WP', 'R39.1': 'n_NAND_WP', 'R39.2': '3V3_NAND',
    'U3.7': 'n_NAND_HOLD', 'R40.1': 'n_NAND_HOLD', 'R40.2': '3V3_NAND',
    'R37.1': 'n_NAND_CS', 'R37.2': '3V3',
    'C45.1': '3V3_NAND', 'C45.2': 'GND',

    # ---- level shifter: A side 3V3 (MCU), B side 1V8 (panel flash)
    # Pinout read back from Logic_LevelTranslator:TXB0104PW, not assumed - an earlier draft had
    # GND, OE and the B side all shifted by one. Caught by tools/check_sheet.py.
    'U4.1': '3V3',            # VCCA
    'U4.2': 'SPI_CLK',        # A1
    'U4.3': 'SPI_MOSI',       # A2
    'U4.4': 'SPI_MISO',       # A3
    'U4.5': 'n_EPDF_CS',      # A4
    'U4.6': None,             # NC
    'U4.7': 'GND',            # GND
    'U4.8': 'n_SHIFT_OE',     # OE - low in sleep so the shifter does not load the bus
    'U4.9': None,             # NC
    'U4.10': 'EPDF_CS',       # B4  -> J1 SPI_NCS
    'U4.11': 'EPDF_MISO',     # B3  -> J1 SPI_SDO
    'U4.12': 'EPDF_MOSI',     # B2  -> J1 SPI_SDI
    'U4.13': 'EPDF_CLK',      # B1  -> J1 SPI_SCL
    'U4.14': '1V8',           # VCCB
    'R38.1': 'n_SHIFT_OE', 'R38.2': 'GND',
    'C46.1': '3V3', 'C46.2': 'GND',
    'C47.1': '1V8', 'C47.2': 'GND',
    'IC1.24': 'n_EPDF_CS',
    'IC1.25': 'n_SHIFT_OE',

    # ---- 1V8 rail enable (sheet 01).  IO45 is a strapping pin: it must be LOW at boot, and
    # low here means the 1.8 V rail is off at boot, which is what we want anyway.
    'IC1.26': 'EPD_1V8_EN',

    # ---- IO35/36/37 are used internally by the N16R8's octal PSRAM. Leave unconnected.
    'IC1.28': None, 'IC1.29': None, 'IC1.30': None,

    # ---- spare, broken out to test pads
    'IC1.15': 'n_SPARE_IO3',
    'IC1.16': 'n_SPARE_IO46',
}

TEST_POINTS = [
    # KiCad parses a reference as <prefix><number>; a name like TP_VBUS has no number,
    # so the whole schematic counted as unannotated. The probed net is the label - it is
    # emitted as the symbol's Value and is what shows on the sheet and the silkscreen.
    # Numbered explicitly rather than auto-assigned: inserting one here must not silently
    # renumber every test point downstream of it on a board that is already fabricated.
    ('TP15', 'n_EN'),  # EN
    ('TP16', 'n_BOOT'),  # BOOT
    ('TP17', 'UART_TX'),  # TX
    ('TP18', 'UART_RX'),  # RX
    ('TP19', 'SDA'),
    ('TP20', 'SCL'),
    ('TP21', 'SPI_CLK'),
    ('TP22', 'SPI_MOSI'),
    ('TP23', 'SPI_MISO'),
    ('TP24', 'n_NAND_CS'),  # NAND_CS
    ('TP25', 'n_EPDF_CS'),  # EPDF_CS
    ('TP26', 'n_SHIFT_OE'),  # SHIFT_OE
    ('TP27', 'n_SPARE_IO3'),  # SPARE1
    ('TP28', 'n_SPARE_IO46'),  # SPARE2
]

# In series, as on sheet 01: the NAND and the module each sit behind their own jumper so either
# can be isolated from a sleep-current measurement.
RAIL_JUMPERS = [
    ('JR8', '3V3', '3V3_NAND'),    # lift to take the NAND's 10 uA standby out of a measurement
    ('JR9', '3V3', '3V3_MCU'),     # lift to measure the module alone
]

# --------------------------------------------------------------------------- GPIO budget
# The tightest constraint in the design. 9 GPIOs were free after the imported design; the new
# functions need 9. Sharing one SPI bus between the NAND and the panel flash is what makes it
# fit, and it leaves two spares rather than none.
BUDGET = """
free after the import : IO3 IO46 IO21 IO47 IO48 IO45 IO38 IO41 IO42   (9)
  SPI_CLK    IO21      shared bus
  SPI_MOSI   IO41      shared bus
  SPI_MISO   IO42      shared bus
  NAND /CS   IO38
  EPDF /CS   IO47
  SHIFT OE   IO48      shifter off in sleep
  1V8 EN     IO45      strapping: must be low at boot, which also means the rail is off at boot
  spare      IO3 IO46  broken out to test pads
If the shared bus turns out not to work - different SPI modes, or the shifter cannot keep up -
the fallback is a second CS plus bit-banging the panel flash on the two spares, slowly. The
waveform is read once per boot, so slow is acceptable.
"""

OPEN = [
    "TXB0104 auto-direction on an SPI bus is the usual caveat with TXB parts. Verify against the "
    "panel flash's drive strength; the fallback is 4x 74LVC1T45 with direction driven from a GPIO, "
    "which costs 3 more parts and 1 more GPIO.",
    "Confirm the panel's SPI flash part and its 1.8 V tolerance from E Ink's mechanical drawing "
    "note before committing to the shifter rails.",
    "SW1/SW2 changed from TL3330 to TL3342: TL3330 is top-actuated and will not work against a "
    "side-edge opening. Confirm 160 gf suits the silicone actuator the enclosure specifies.",
    "R-17 asks for charging / charged / low battery indication. One LED plus the BQ24040's CHG "
    "and PG outputs into MCU GPIOs covers it in firmware - confirm that is acceptable, or a "
    "second LED is needed.",
]
