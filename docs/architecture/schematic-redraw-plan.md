# Schematic redraw — plan

Decision: **Ty chose a native redraw (Option 2)** on 2026-12-01, over verify-in-place.
Rationale and evidence: `docs/dfm/schematic-review.md` §5.

The cost of Option 2 was priced at "5–7 days, discards the layout work." **The second half of that
is nearly free here** — the board has zero routed traces, ~30 footprints outside the outline, and
every part on the wrong layer, so the placement was going to be redone regardless. Option 2 is
therefore a better buy than it looked when priced.

---

## 1. The safety net, built first

The main risk of a redraw is transcribing 424 connections and getting one wrong — trading a known
defect for an unknown one.

`tools/netlist_diff.py` compares two netlists by **connectivity alone**, ignoring net names, net
codes, UUIDs and sheet layout, all of which change in a redraw and none of which matter. It takes
an `--expected` list so that intended changes are declared up front and anything else is reported
as unexplained.

Baseline to reproduce: **112 nets, 424 pin connections.**

Validated two ways before being trusted: identical-input self-test, and a real before/after across
the annotation commit, which correctly reported identical connectivity.

**The redraw is not done until `netlist_diff` reports zero unexplained differences.** That run is
the gate evidence, not the ERC count.

---

## 2. Library plan

The root cause being fixed is provenance: 212 embedded symbols with no library backing. So every
symbol in the redraw comes from KiCad's official libraries, or from a Karti library we author and
own with the datasheet cited in the symbol's description.

### From KiCad stock — no authoring, no risk

| Part | Symbol | Library |
|---|---|---|
| ESP32-S3-WROOM-1 | `ESP32-S3-WROOM-1` | RF_Module |
| Charger | `MCP73831-2-OT` | Battery_Management |
| USB ESD | `USBLC6-2SC6` | Power_Protection |
| USB-C | `USB_C_Receptacle_*` | Connector |
| I/O expander | `TCA9535DBR` | Interface_Expansion — already the named alternate in `parts.md` |
| 1.8 V LDO *(new)* | `AP2112K-1.8` | Regulator_Linear — already a named alternate |
| 3.3 V LDO | `AP2112K-3.3` or `XC6220B331MR` | Regulator_Linear — see §5.2 |
| Test points, jumpers, passives | `TestPoint`, `Jumper_2_Bridged`, `R`, `C`, `L` | Device / Connector |

### Karti library — must be authored, each against its datasheet

| Part | Why custom | Risk |
|---|---|---|
| **TPS65185RGZR** | Not in stock libs | **Highest.** 48 pins + EP, and the part at the centre of defect S1. Author from the TI datasheet, all 49 pins in one unit |
| **AXE544127** | Not in stock libs | **Highest.** The part at the centre of S2. See §4 |
| **W25N01GV** (1 Gbit SPI NAND) | Not in stock libs | Low — 8-pin SOIC/USON, simple |
| RT9080-33GJ5 | Not in stock libs | Low — but see §5.2, we may not need it |
| E-Switch TL3342 / TL3330, C&K JS102011SAQN, JST PH, Würth LEDs/inductors | Not in stock, or footprint-specific | Low |

**Rule for every authored symbol:** pin numbers and names transcribed from the manufacturer
datasheet, datasheet URL and revision in the symbol's Description field, and a second pass that
reads the symbol back against the datasheet. The whole point of the redraw is that symbols are
trustworthy; an authored symbol nobody checked is the same debt in a new file.

---

## 3. Sheet structure

One flat A4-user sheet of 212 symbols is part of why the import is unreadable. Hierarchical sheets,
each small enough to review in one screen:

| Sheet | Contents |
|---|---|
| `01-power` | USB-C, ESD, charger, battery, power path, ship switch, 3.3 V LDO, **1.8 V LDO**, battery sense, charge LED |
| `02-mcu` | ESP32-S3 module, boot/reset, **SPI NAND**, **panel-flash level shifter**, buttons, status LED, UART header, I²C pull-ups |
| `03-epd` | TPS65185 (all 49 pins), rail passives, VCOM, charge pumps, I/O expander, panel connector J1, panel-side jumpers |

The PMIC was briefly split onto a `04-pmic` sheet of its own (2026-12-01) because U1's
decoupling had nowhere to sit beside the pins it serves. That was working around the
generator by changing the document: U1 and J1 are one power chain, and splitting them hid
the rails behind global labels. Bulk decoupling now draws as a comb in its own block, so
the chain reads U1 -> rails -> panel on a single sheet and the split was reverted.

Each sheet is a grid of **titled functional blocks** (`EPD PMIC`, `EPD PANEL CONNECTOR`,
`I/O EXPANDER`, ...), named in each design table's `BLOCK_TITLES`. A reader should be able
to point at a box and say what it does.

**Three sheets, not five.** The planned `04-ui` was small enough to live on `02`, and a separate
`05-test` would have been a list detached from the circuits it probes — test points belong next to
what they measure. Less structure, not more.

Grid discipline: everything on a 1.27 mm grid, no off-grid endpoints, no dangling wires. The import
has 765 off-grid endpoints and 63 dangling wires; neither may appear in the redraw.

---

## 4. J1 — resolved, and the imported board was wrong

> **Wrong, and corrected 2026-12-22.** E Ink numbers the connector side to side, odd and even, exactly
> as the import had it. See `panel-ET047TC1.md` §6. The rest of this section is kept as the record of
> how we got it wrong: we trusted a drawing of a sibling part over the panel's own.

**What we believed on 2026-12-01.** Panasonic numbers the A4S family **sequentially along each row**:

```
row A (y = -1.2):   pin  1 at x = +4.2   ...   pin 22 at x = -4.2
row B (y = +1.2):   pin 23 at x = +4.2   ...   pin 44 at x = -4.2
```

so pin 1 and pin 23 face each other. Established from an Ultra Librarian package for the 40-pin
**AXE540127** (pins 1–20 on one row, 21–40 on the other) and cross-checked against two numbers in
Panasonic's own catalogue: 19 gaps × 0.4 = 7.60 = published B(40), and 21 × 0.4 = 8.40 = published
B(44). The mounting-tab offset agrees against A(40) and A(44) the same way. Extrapolating 40 → 44
pins is therefore arithmetic, not a guess.

**The imported Altium footprint placed odd pins on one row and even on the other.** That is a
different physical arrangement entirely — not the row swap this document previously assumed, but a
scramble, with pad *n* in a completely different place. Built as imported, the panel would have
received supplies on arbitrary pins.

Independent corroboration: read under Panasonic's real convention, E Ink's pin table lays out as

| Row | Signals |
|---|---|
| A (1–22) | VNEG, VPOS, the logic supplies, XCL/XLE/XOE/XSTL, D0–D7, TS1 |
| B (23–44) | VCOM, VGG, VEE, BORDER, CKV, SPV, MODE1, the thermistor return, SPI flash |

Low-voltage logic and the data bus on one row, the high-voltage gate rails on the other. That is
how a panel connector is designed. Under the alternating convention, +22 V VGG would sit in the
same row as the data bus.

**Still open, but no longer stop-ship:** the Ultra Librarian package was for the 40-pin sibling.
The AXE544127 package itself would confirm it directly. The rail jumpers JR10–JR16 and the
bring-up meter check stay regardless — they cost nothing and this is still the connector that
destroys panels if anything about it is wrong.

## 5. Intended changes — scope, named and priced

Everything below is a **deliberate deviation** from the imported netlist and goes in the
`--expected` list. Anything not here that `netlist_diff` reports is a transcription error.

### 5.1 Required — the redraw is wrong without these

| # | Change | From | Cost |
|---|---|---|---|
| X1 | **All 49 TPS65185 pins present**, with 11, 13, 20, 38, 39 drawn as N/C | S1 (downgraded — they are N/C, see review §0) | ~0 — falls out of authoring the symbol from the datasheet |
| X2 | **J1 drawn per the E Ink pin table** | S2 | inside §4 |
| X3 | **USBLC6 D+ routed through pins 1→6** | C3 | minutes |
| X3b | **Real discharge resistor values on VPOS_DIS and VEE_DIS** in place of 0 Ω jumpers | N1 | minutes |

### 5.2 Recommended — my defaults unless Ty says otherwise

| # | Change | From | Cost | Note |
|---|---|---|---|---|
| X4 | **Add a 1.8 V rail (AP2112K-1.8) and wire the panel's SPI waveform flash** (4 GPIOs) | C1 | ~0.5 d | This is R-01, the headline claim |
| X5 | **Move the TPS65185 TS input to the panel's own thermistor**; keep the board NTC as a DNP fallback | C2 | ~0.25 d | The panel's temperature is the one that matters |
| X6 | **Add the 1 Gbit SPI NAND** (W25N01GV) | punch item 2 | ~0.5 d | Already agreed |
| X7 | **Replace RT9080 with AP2112K-3.3** — *undone 2026-12-22: 55 µA on its own is more than the whole sleep budget* | library | 0 | Removes an authored symbol *and* its risk; AP2112 is already a named alternate. **Check Iq against the sleep budget before accepting** — this is the one place where the convenient choice might cost battery life |

### 5.3 Needs Ty's decision

| # | Change | From | Cost |
|---|---|---|---|
| X8 | **R-24: 3-pin battery connection + NTC in pack + BQ24040-class charger** | S3 | ~1 d, changes a part and the BOM |

**X8 interacts with decision D2.** D2 deleted P1 for soldered pads; R-24 needs a third conductor.
Reconciled: **three keyed solder pads (B+, NTC, B−)**, not a 2-pin pad pair. Both decisions survive.

### 5.4 New scope — from the EVT adaptability requirement

Added 2026-12-01 after the plan was first drawn. **This is scope growth and is named as such.**

| # | Change | Cost |
|---|---|---|
| X9 | **Test point on every rail and every control/strap/handshake signal** — roughly 25–30 pads | ~0.5 d. Pads are copper, so **no BOM cost**, only board area |
| X10 | **Series 0 Ω jumper in every rail** so each can be lifted and its current measured in place | ~0.5 d. ~12 × 0402 on the EVT BOM |
| X11 | **Block isolation jumpers** — panel, PMIC and MCU separable | inside X10 |
| X12 | **Provision for the anticipated tweaks**: series-resistor footprints on the panel data bus, spare decoupling pads, RC/ferrite footprints on rails, strap pull-up/down options | ~0.5 d. Mostly DNP |
| X13 | Keep S1/S2 (EN/BOOT buttons) populated for EVT, **DNP for production** | 0 |

X10 is how EVT exit criterion 8 (measure sleep and active currents) is actually performed. Without
series jumpers, measuring a 30 µA sleep current per rail means cutting traces.

**Variant handling:** one PCB, two BOM variants. EVT populates everything; production depopulates
the jumpers and the EN/BOOT buttons. The COGS delta gets recorded against the $30–35 target rather
than discovered at PVT.

### 5.5 Scope summary

| | Days |
|---|---|
| Library authoring (TPS65185, AXE544127, W25N01GV, switches) | 1.5 |
| Transcription across 5 sheets | 2.0 |
| Required changes (X1–X3) | 0.5 |
| Recommended changes (X4–X7) | 1.25 |
| EVT adaptability (X9–X13) | 1.5 |
| Verification: netlist diff, ERC, pin-map audit, PR | 1.0 |
| **Total** | **~7.75 days** |
| *If X8 is approved* | *+1.0* |

That is above the 5–7 days Option 2 was priced at. **The overrun is X9–X13**, which arrived after
the estimate. Worth it — they are what make the EVT board fixable on a bench — but the schedule
should carry the real number, not the old one.

---

## 6. Traps to avoid in transcription

| Trap | Why |
|---|---|
| **Do not connect IC1 pins 28, 29, 30 (IO35/36/37)** | On the **N16R8** they are used internally by the octal PSRAM. They are unconnected in the import because that is **correct**. A redraw that "helpfully" connects them breaks the module |
| Do not drop the TPS65185 discharge jumpers R25–R28 | They look like stray 2-pin nets but they correctly tie each `*_DIS` pin to its rail |
| **Do not re-point U1's exposed pad to ground** | Confirmed against TI: the pad is internally tied to PBKG and both go to VN with a short wide trace. TI states explicitly *"Do not connect the thermal pad to ground."* The PCB thermal pad is an isolated negative-rail island |
| Keep buttons on RTC GPIOs | IO4/IO5 wake from deep sleep; moving them breaks R-15 |
| Keep CC pull-downs at 5.1 kΩ | Correct UFP sink termination |

---

## 7. Order of work

1. **Safety net** — `netlist_diff`, baseline captured. **Done.**
2. Author and double-check the Karti symbols, TPS65185 and AXE544127 first since they carry the risk.
3. Sheet `01-power`, including the new 1.8 V rail → diff against baseline for that block.
4. Sheet `02-mcu`, including the NAND → diff.
5. Sheet `03-epd`, including all 49 TPS65185 pins and J1 → diff.
6. Sheets `04-ui`, `05-test`.
7. Full `netlist_diff` against the 424-connection baseline, with the `--expected` list.
8. ERC to zero errors, with any remaining warning explained in the gate doc.
9. Pin-map audit per device against datasheets — the artefact the 99 % bar actually rests on.
10. PR with before/after numbers and the diff output.

Each sheet lands as its own commit so review is per block, not per thousand-line file.

---

## 8. Open risks

| # | Risk | Handling |
|---|---|---|
| 1 | **J1 row convention still unresolved** | §4 — managed, not solved. Needs E Ink or a physical panel |
| 2 | Transcription error | `netlist_diff` with an explicit `--expected` list |
| 3 | An authored symbol has a wrong pin | Second-pass read-back against the datasheet; this is the failure mode the whole redraw exists to prevent, so it must not be rushed |
| 4 | The board must be re-linked to the new schematic | Low cost — nothing is routed. Placement is being redone anyway |
| 5 | X9–X13 push the schedule past the original estimate | Named in §5.5. Ty's call whether to trim |
