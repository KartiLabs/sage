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
    # U3's WSON-8 exposed pad. DECIDED 2026-12-02 (Ty): leave it FLOATING. The rev L
    # datasheet nowhere asks for it to be grounded, and a W25N01GV draws tens of mA -
    # there is no thermal reason to tie it either. An unconnected pad is never a short;
    # a wrongly grounded one can be. Not an open item any more.
    'U3': ['9'],
    # The KMS2xxGP's shield terminal. Switch:SW_Push has pins 1 and 2 and no shield pin,
    # so there is nothing to assign it to without redrawing the symbol. Left unconnected
    # for EVT; TP46/TP47 sit beside the switches so it can be grounded with a bench wire,
    # which is the cheaper way to find out whether it matters. DVT should ground it in
    # copper: a floating metal shield is never better than a grounded one.
    'SW1': ['SH'],
    'SW2': ['SH'],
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
    # 2026-12-02: these were TL3342, and TL3342 is TOP-actuated - a 2.00 mm round actuator
    # in the middle of its top face. It cannot be pressed through a side wall by anything.
    # The note this replaced said TL3330 was the top-actuated one; it is the right-angle
    # one, and the enclosure's travel and force budget was computed from ITS datasheet.
    # C&K KMS2xxGP is side-actuated, has a KiCad land pattern (so no hand-authored
    # footprint), carries locating pegs for repeated horizontal press force, and at
    # 1.42 mm is UNDER the 2.0 mm a magnet pocket leaves - which is also what stops SW1
    # and SW2 fighting the right-hand magnet column. S1/S2 stay TL3342: they are EN/BOOT,
    # EVT-only, have no enclosure opening and are pressed from above with a tool.
    ('SW1', 'Switch:SW_Push', 'KMS2xxGP NEXT', 'Button_Switch_SMD:SW_SPST_CK_KMS2xxGP',
     'Board right edge (left seen from the front), Y 58, actuating +X. IO4 is an RTC GPIO so it wakes from deep '
     'sleep (R-15)'),
    ('SW2', 'Switch:SW_Push', 'KMS2xxGP PREV', 'Button_Switch_SMD:SW_SPST_CK_KMS2xxGP',
     'Board right edge (left seen from the front), Y 42, actuating +X'),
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
    'U4.5': 'SPI_CS',         # A4   - A-side chip select, beside SPI_CLK/MOSI/MISO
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
    'IC1.24': 'SPI_CS',
    'IC1.25': 'n_SHIFT_OE',

    # ---- 1V8 rail enable (sheet 01).  IO45 is a strapping pin: it must be LOW at boot, and
    # low here means the 1.8 V rail is off at boot, which is what we want anyway.
    'IC1.26': 'EPD_1V8_EN',

    # ---- IO35/36/37 are used internally by the N16R8's octal PSRAM. Leave unconnected.
    'IC1.28': None, 'IC1.29': None, 'IC1.30': None,

    # ---- spare, broken out to test pads
    # The last two free GPIOs, spent on the charger's two status outputs (Ty, 2026-12-02).
    # Both are ESP32-S3 STRAPPING pins, and which signal goes on which is not arbitrary:
    #
    # IO46 straps BOOT MODE. Datasheet v2.2 Table 3-3: joint download boot needs GPIO0 = 0
    # AND GPIO46 = 0. Its internal weak pull-down gives bit 0 by default, so an external
    # pull-up here would hold it at 1 and make download boot unreachable whenever ~PG is
    # released - i.e. the BOOT button would stop flashing the board. So CHG_PG gets NO
    # external pull-up: GPIO46 sits at its internal pull-down at reset exactly as it does
    # today, and firmware enables the internal pull-up after boot to read ~PG. ~PG also
    # pulls LOW whenever USB is present, which is the only time you are flashing anyway.
    #
    # IO3 straps the JTAG SOURCE, and Table 3-5 says GPIO3 is IGNORED while
    # EFUSE_STRAP_JTAG_SEL is 0, which is its factory default. It is also the one strapping
    # pin with NO internal pull resistor - section 3.4 says its value "must be controlled by
    # the external circuit that cannot be in a high impedance state" - so R41's pull-up does
    # two jobs: it makes ~CHG readable and it stops GPIO3 floating at reset.
    'IC1.15': 'CHG_STAT',
    'IC1.16': 'CHG_PG',
}

TEST_POINTS = [
    # KiCad parses a reference as <prefix><number>; a name like TP_VBUS has no number,
    # so the whole schematic counted as unannotated. The probed net is the label - it is
    # emitted as the symbol's Value and is what shows on the sheet and the silkscreen.
    # Numbered explicitly rather than auto-assigned: inserting one here must not silently
    # renumber every test point downstream of it on a board that is already fabricated.
    ('TP19', 'SDA'),
    ('TP20', 'SCL'),
    ('TP21', 'SPI_CLK'),
    ('TP22', 'SPI_MOSI'),
    ('TP23', 'SPI_MISO'),
    ('TP24', 'n_NAND_CS'),  # NAND_CS
    ('TP25', 'SPI_CS'),  # MCU-side chip select
    ('TP26', 'n_SHIFT_OE'),  # SHIFT_OE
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
    "SW1/SW2 are C&K KMS2xxGP, side-actuated, 1.42 mm. They were briefly TL3342, which is "
    "TOP-actuated and cannot be pressed through a side wall - the note here claimed the "
    "opposite and the layout built it. Actuation direction now lives in placement.EDGE_MOUNT "
    "and is checked; a footprint does not carry it.",
    "KMS2xxGP's SH shield pad is unconnected for EVT - see UNMODELLED_PADS. Ground it in DVT.",
    "R-17 is MET as of 2026-12-02, and was not before. CHG_PG reached IC2.5 and TP12 and "
    "nothing else - an open-collector output with no pull-up - and CHG_STAT drove the LED but "
    "no MCU pin, so nothing could tell charging from charged. Both now reach the MCU: ~CHG on "
    "IO3 with R41 pulling it up, ~PG on IO46 on the internal pull-up. Firmware has charging "
    "(~CHG low), charged (~PG low, ~CHG high), no source (~PG high) and cell voltage on "
    "ADC_BATT. FIRMWARE MUST enable the internal pull-up on IO46: there is no external one, "
    "on purpose - see the IC1.16 note above.",
]
