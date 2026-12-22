# Key parts

From the schematic (`hardware/EPD-Magnet.kicad_sch`, 111 parts, 42 line items). Alternates and stock status
to be filled during Concept with the chosen assembler (prefer stocked parts, no consignment).

| Block | Ref | Part | Notes / to check | Alternate (proposed) |
|---|---|---|---|---|
| MCU + radio | IC1 | Espressif ESP32-S3-WROOM-1-N16R8 | Pre-certified module; keep. Antenna keep-out at board edge | ESP32-S3-WROOM-1-N8R8 (less flash) |
| E-paper PMIC | U1 | TI TPS65185RGZR | Panel rails + VCOM; check panel compatibility and sleep current | TPS651851 |
| I/O expander | U2 | NXP PCA9535PWR | | TCA9535 |
| Charger | IC2 | Microchip MCP73831T-2ACI/OT | 500 mA max: ~4 h for 2000 mAh. OK for a 6-month device | TP4054 / BQ21040 |
| 3.3 V LDO | IC3 | Richtek RT9080-33GJ5 | ~2 µA quiescent, 600 mA, 5.5 V max in. Swapped for an AP2112K on 2026-12-01 and swapped back on 2026-12-22 | TPS7A02 (lower current). **Not AP2112K**, 55 µA |
| USB ESD | IC4 | ST USBLC6-2SC6 | | TPD2E2U06 |
| Power path | Q1, Q2 | Diodes DMG2305UX P-FET | | AO3401A |
| Diodes | D1, D2, D5 / D3, D4 | B5819W Schottky / BAT54S | D6 (B5819W) keeps USB power out of IO3 | |
| Inductors | L1, L2 | Würth 74404042047 / 74404042022 | TPS65185 boost/inverter | |
| Panel connector | J1 | Panasonic AXE544127 | Confirmed as the mate for the ET047TC1's own connector | |
| USB-C | J3 | CMP-001-0383-4 (USB4105-style footprint) | Mid-mount vs top-mount affects thickness | GCT USB4105 |
| Headers | J2, J4 | 1×4 and 2×4 headers | Programming/debug; replace with pogo pads for production | Pogo pads |
| Battery | P1 | JST S2B-PH-K-S | | |
| Reset / boot | S1 (EN), S2 (IO0) | E-Switch TL3342 side-press | Development only. Consider pogo pads for production (2 fewer parts, no accidental resets) | Pogo pads |
| User buttons | SW1 (IO4 next), SW2 (IO5 previous) | E-Switch TL3330 | RTC GPIOs, so they wake from deep sleep. RC debounce on board | |
| Slide switch | S3 | C&K JS102011SAQN | Ship-mode cut-off | |
| LEDs | LED1, LED2 | Würth 155124 RS / VS | Need light pipes in enclosure | |
| **Storage** | *new* | 1 Gbit SPI NAND (e.g. Winbond W25N01GV class) | **To add** (Concept decision) | |
| **Panel** | *off-board* | **ET047TC1** 4.7" | Confirm resolution/gray levels, temperature range, supply | |
