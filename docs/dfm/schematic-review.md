# Schematic review 01 — Karti Frame mono

Date: 2026-12-01. Reviewed against the EVT confidence bar: **well above 99 % that the electronics
work as expected, with only minor tweaks for filtering and communications.**

Method: netlist export, pin-by-pin comparison against each device's datasheet, plus ERC. Every
finding below is reproducible from `hardware/EPD-Magnet.kicad_sch` with the tools in `tools/`.

---

## Verdict

**The design is not currently reviewable to a 99 % standard, and the gap is not the ERC count.**

ERC errors went 37 → 22 in this pass, and the remaining 22 are benign. But the review turned up
four defects that no checker would ever report, and one of them silently removes five pins of the
e-paper PMIC from the design. That ratio — four invisible defects against zero meaningful ERC
errors — is the finding. **Treat the ERC number as a hygiene metric, not as evidence.**

See §5 for the decision this forces.

---

## 1. Stop-ship

| # | Finding | Consequence |
|---|---|---|
| S1 | **Only unit 1 of the TPS65185 symbol is placed.** The embedded symbol has two units; unit 2 is absent from the schematic. Pins **11, 13, 20, 38, 39** are not drawn, not connected and not checked. | Five pins of the e-paper PMIC are unhandled. Depending on what they are, the PMIC may not start, may mis-regulate, or may have floating inputs. ERC reports this only as one "missing unit" *warning*. |
| S2 | **J1 pin mapping is pairwise odd/even swapped** against the E Ink pin table (all 44 pins, no exceptions). | +15 V onto the panel's −15 V pin (abs max +0.3 V) on first power-up. Panel destroyed, and every panel after it. Detail in `docs/architecture/panel-ET047TC1.md` §2.3. |
| S3 | **R-24 is not implemented.** P1 is a 2-pin battery connector (VBATT, GND) — no NTC pin. The MCP73831 has no thermistor input and no enable pin, so there is no path to sense cell temperature and no way to inhibit charging. | The PRD requires charging only within the cell's safe range, and the product is specified to operate to −18 °C. Charging Li-ion below 0 °C plates lithium. This is a **safety** gap, not a feature gap. |

### S3 — options

| Option | Change | Cost |
|---|---|---|
| **A (recommended)** | 3-pin battery connector + NTC in the pack + a charger with a TS input (BQ24040 class) | One connector change, one IC swap, an NTC in the pack |
| B | Keep the MCP73831, add a FET in series with its VDD, gate it from an ESP32 ADC reading an NTC | More parts, and charging depends on firmware being awake and correct |
| C | Document the limitation and ship | Not acceptable for a consumer Li-ion product |

---

## 2. Changes the circuit needs

| # | Finding | Why it matters |
|---|---|---|
| C1 | **No 1.8 V rail; the panel's SPI waveform flash is unwired.** | The waveform is matched to the panel lot. A generic one is how banding appears — this is **R-01**, the product's headline claim. |
| C2 | **The panel's own thermistor is unused.** The TPS65185 TS pin is fed by R18, an NCP18 NTC *on the board*; the panel's thermistor sits unconnected at J1. | TS drives VCOM and waveform temperature compensation. The temperature that matters is the panel's, not a board sensor's, sealed in an enclosure next to a warm ESP32. Affects R-01 and the cold-behaviour tier of R-35. **This corrects `panel-ET047TC1.md` §3, which said the thermistor path already exists — a thermistor exists, but it is the wrong one.** |
| C3 | **IC4 (USBLC6-2SC6) pin 6 is floating.** D+ enters pin 1 and does not flow through to pin 6; D− uses both its pins. | ESD clamping is less effective when the signal does not flow through the device. This is the one remaining `pin_not_connected` error. Low severity, trivial fix. |
| C4 | **U1 exposed pad (pin 49) sits on the negative rail node**, with PBKG. | Plausibly correct — the substrate of a part generating negative rails belongs at the most negative potential — but it must be confirmed against the TI datasheet, because it means the PCB thermal pad is an **isolated negative-rail island, not ground**. Getting that wrong in layout shorts the negative rail to ground. |

---

## 3. Confirmed correct

Checked and good, so they need no further attention:

- **USB-C CC1/CC2** have 5.1 kΩ pull-downs (R22, R23) — correct UFP sink termination.
- **Charge current** 500 mA (R20 = 2 kΩ, MCP73831 1000 V/R).
- **Power path** Q1/Q2/D5/S3/R21 is coherent: VBUS feeds VSYS through D5, Q1 isolates the battery
  while USB is present, Q2 is the ship-mode load switch, R21 discharges the VBUS node so Q1's gate
  falls on unplug.
- **ESP32-S3 bus mapping** is sane: panel data on IO6–IO11/IO17/IO18, control on IO12–IO16, native
  USB on IO19/IO20, I²C on IO39/IO40, buttons on IO4/IO5 (both RTC GPIOs, so they wake from deep
  sleep as the brief requires), EN and IO0 with proper RC and pull-ups.
- **Battery sense** divider R6/R8 (1 M/1 M) into IO1 with C8 filtering — 2.1 V at 4.2 V cell, inside
  the ADC range.
- **TPS65185 discharge pins** (VPOS_DIS, VNEG_DIS, VEE_DIS, VDDH_DIS) connect to their rails through
  jumpers R25–R28. Correct, and the reason those nets look bare in the netlist.
- **TPS65185 is the right PMIC** for this panel's rail set.

---

## 4. Analysis: does the LDO cover Wi-Fi peaks?

**Yes on current, but the system is headroom-limited, not current-limited.** That is the more
useful answer.

IC3 is an RT9080-33GJ5 (600 mA class). The 3.3 V load at worst case is the ESP32-S3 Wi-Fi transmit
peak (~355 mA for the WROOM-1) plus the TPS65185's 3.3 V input, plus the panel's VDD — which the
panel datasheet lists as **TBD** — plus the PCA9535. Call it ~380–400 mA. The LDO covers that with
roughly 1.5× margin.

The real constraint is dropout. VSYS_SW comes from the cell through two series P-FETs:

| Cell voltage | Approx. LDO input | 3.3 V rail |
|---|---|---|
| 4.2 V | ~4.16 V | 3.3 V ✓ |
| 3.6 V | ~3.56 V | 3.3 V ✓ |
| 3.4 V | ~3.36 V | marginal |
| 3.0 V | ~2.96 V | **cannot regulate** |

The ESP32-S3-WROOM-1 wants 3.0–3.6 V, so the practical cutoff is around a 3.4 V cell. **R-22's
brown-out threshold must be set from this, not from the cell's datasheet minimum**, and it costs
roughly the bottom 10–15 % of the cell's capacity. With the 3.3× margin the power budget already
has on R-21, that is affordable — but it should be a decision, not a discovery at EVT.

**The LDO choice itself is right.** A buck would recover that 21 % conversion loss during active
periods, but this device is ~99.9 % asleep, so quiescent current dominates and an LDO wins — with
the bonus of no switching noise near the radio.

Two caveats, stated because the 99 % bar demands it: the RT9080's exact dropout and quiescent
figures, and the ESP32-S3 peak, are **from datasheets I have not re-read in this pass** — verify
before freezing the brown-out threshold. The panel's VDD current is TBD in E Ink's own document,
so the worst case cannot be closed on paper at all and must be measured at EVT.

---

## 5. The decision this forces

Four defects in §1 and §2 were invisible to ERC. They were found by reading the netlist against
datasheets — and found only where I happened to look. **That is the problem.**

The root cause is provenance. All 212 symbols are embedded from the Altium import with no library
backing (`lib_symbol_issues` × 212). S2 was found only because the panel datasheet forced a check
of J1; the same class of error could sit in any of the other 211 symbols and **no checker would
ever see it**. Add 63 wire endpoints dangling in space and 765 off-grid endpoints — where
connections hold by coordinate coincidence rather than by grid, so ordinary edits can silently
break them — and the file is not a trustworthy basis for a 99 % claim.

### Options, priced

| | Approach | Effort | Gets to 99 %? | Readable files? |
|---|---|---|---|---|
| **1** | **Verify in place.** Scripted pin-map check of every IC against its datasheet; place the missing TPS65185 unit; resolve all 63 dangling endpoints; re-grid; replace the ~15 IC symbols with KiCad library symbols (passives stay). | **3–4 days** | **Yes** — and it produces the audit trail as a by-product | Mostly |
| 2 | **Redraw natively** from the verified netlist with a library we own. | 5–7 days | Yes | Fully |
| 3 | **Patch to ERC-clean** and move on. | 0.5 days | **No** | No |

**Recommendation: Option 1.** It reaches the confidence bar, keeps the placement work, and the
per-device pin-map check *is* the evidence the gate needs. Option 2 buys cleaner files at the cost
of a week and the risk of fresh transcription errors in a netlist that is mostly correct. Option 3
makes the schematic quieter without making it right, which is the failure mode to avoid.

### Why the remaining 22 ERC errors were not patched in this pass

21 are `power_pin_not_driven` and need PWR_FLAGs. `tools/add_power_flags.py` is written and tested
in dry-run; it places flags at the exact pin coordinates ERC reports.

It was **not run**. Dropping 15 flags onto the TPS65185's pins with no wires is not where a human
would draw them, and it would make the schematic harder to read in exchange for a lower number —
precisely the technical debt we have agreed not to create. Under Option 1 or 2 these flags get
placed properly, once per net, where a reviewer expects them. The 22nd error is C3, a real fix.

---

## 6. ERC: before and after

| | Before | After | Change |
|---|---|---|---|
| **Errors** | **37** | **22** | **−15** |
| unresolved_variable | 15 | 0 | −15 (Altium title-block variables defined in the project) |
| power_pin_not_driven | 21 | 21 | held — see §5 |
| pin_not_connected | 1 | 1 | C3, a real fix |
| Warnings | 1041 | 1041 | unchanged |
| **Total** | **1078** | **1063** | **−15** |

Also fixed, with no ERC change: **99 power symbols annotated** from `#PWR?` to unique references
(`tools/annotate_power.py`). The schematic was never annotated after the import, which is why the
netlist export warned and why those symbols were invisible to earlier net analysis.

## 7. Tools added

| Tool | Does |
|---|---|
| `tools/annotate_power.py` | Annotates symbols whose reference ends in `?`. KiCad's CLI has no annotate command. Idempotent. |
| `tools/add_power_flags.py` | Adds PWR_FLAGs at the pin coordinates ERC reports. Idempotent. **Written, dry-run tested, deliberately not applied — see §5.** |
