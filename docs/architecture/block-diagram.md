# Block diagram

```mermaid
flowchart LR
  USB["USB-C receptacle"] --> ESD["USBLC6-2SC6 ESD"]
  USB --> CHG["MCP73831 charger"]
  CHG --> BAT[("Li-ion 1000–2000 mAh\nJST-PH, NTC")]
  BAT --> SW["Slide switch\n(ship mode)"]
  USB --> PP["Power path\nDMG2305UX / B5819W"]
  SW --> PP
  PP --> LDO["RT9080 3.3 V LDO"]
  LDO --> MCU["ESP32-S3-WROOM-1\nN16R8 · Wi-Fi/BLE"]
  MCU <-->|I²C| IOX["PCA9535\nI/O expander"]
  MCU <-->|I²C| PMIC["TPS65185\ne-paper PMIC"]
  PP --> PMIC
  PMIC -->|"±15/±20 V, VCOM"| EPD["4.7\" e-paper\nED047TC1-class, 16 gray"]
  MCU -->|"8-bit parallel + control"| EPD
  IOX --> EPD
  MCU --> UI["2 buttons · 2 LEDs"]
  MCU -.->|"SPI (to add)"| NAND["Serial NAND\n128 MB frames"]
  MCU -.->|"Wi-Fi AP: setup page"| PHONE(["Phone browser\nrenders + uploads frames"])
  MCU -.->|"Wi-Fi STA: optional"| NET(["iCal link · Karti OTA"])
```

| Block | Role |
|---|---|
| USB-C + ESD | Only external port: charging and recovery flashing. ESD clamp at the connector. |
| Charger + battery | MCP73831 linear charger (≤ 500 mA) into a single-cell pouch with NTC for temperature-safe charging. |
| Power path + switch | Runs from USB when present, battery otherwise; the slide switch cuts the battery for shipping. |
| 3.3 V LDO | RT9080, low quiescent current for long sleep. |
| ESP32-S3 module | Pre-certified Wi-Fi/BLE module (modular FCC/ISED grant). Hosts the setup web page, stores frames, drives the panel. |
| I/O expander | Extra control lines for the panel and PMIC. |
| E-paper PMIC | TPS65185 generates the panel's high-voltage rails and VCOM. Powered only during refresh. |
| Panel | 4.7" 960×540 16-gray parallel e-paper; holds the image with zero power. |
| Storage *(to add)* | Soldered serial NAND (~128 MB) for ~500 frames: no slot, drop-safe, IP-friendly. |
| UI | Two buttons (prev/next/pin, both = setup), charge and low-battery LEDs. |
