# Karti Frame (`sage`)

A thin, battery-powered e-paper display that sticks to any steel surface. It wakes up, pulls whatever it
should show, and goes back to sleep. E-paper holds an image with no power, so a charge should last a long time.

Part of [Karti Labs](https://karti.co). Named for my daughter.

**Phase:** Concept. The schematic is complete (imported from Altium); PCB layout is in progress.
See [docs/gates/01-concept.md](docs/gates/01-concept.md) for where things stand.

## What's on the board

| Block | Part |
|---|---|
| MCU + radio | Espressif ESP32-S3-WROOM-1-N16R8 (Wi-Fi + BLE, 16 MB flash, 8 MB PSRAM) |
| E-paper power | TI TPS65185 PMIC, with Würth 74404042 inductors |
| I/O expansion | NXP PCA9535 |
| Connectors | Panasonic AXE544127 narrow-pitch connector, 2x4 and 1x4 headers |
| Charging | Microchip MCP73831 single-cell Li-ion charger |
| 3.3 V rail | Richtek RT9080-33 LDO, DMG2305UX P-FET power path |
| USB | USB-C receptacle, ST USBLC6-2SC6 ESD protection |
| Battery | JST PH 2-pin, NCP18 NTC thermistor |
| UI | E-Switch TL3342 / TL3330 buttons, JS102011 slide switch, Würth status LEDs |

## Repository layout

```
karti.yml        project manifest (read by karti.co and the design agent)
hardware/        KiCad 10 project: EPD-Magnet.kicad_pro / _sch / _pcb, project-local footprints
mechanical/      enclosure (Fusion 360 + STEP), coming in EVT
firmware/        ESP32-S3 firmware, coming in EVT
docs/            requirements, gate reviews, test plans
tools/           helper scripts
.github/         CI: ERC, DRC, schematic PDF, BOM and renders on every push
```

## Working on it

Open `hardware/EPD-Magnet.kicad_pro` in **KiCad 10.0.x**. Footprints and 3D models are stored inside the
project, so it opens on any machine with no library setup.

Every push runs ERC/DRC and builds the schematic PDF, BOM and a 3D render. Download them from the
**Actions** tab, under the run's artifacts.

## License

Hardware CERN-OHL-S-2.0, software MIT, docs CC BY-SA 4.0. See [LICENSE](LICENSE).
Designed with help from [Robust Product Development](https://rpdevelop.com).
