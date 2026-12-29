# Cost estimate

**Expected BOM: about $50 a unit at 1,000 units (range $35 to $69). Target: $30 to $35 landed. Over target.**

Status: first estimate, 2026-12-29, at Concept. No supplier has quoted. A few of the largest parts were checked
against public listings; everything else is judgment. Totals and ranges only: this repo is public, so part prices
and quotes stay in Karti Ops.

## Against the target, at 1,000 units

| Per unit | Low | Expected | High |
|---|---:|---:|---:|
| Electronics, display and battery | $29 | $40 | $52 |
| Enclosure, magnets, foot, lens and seals | $4 | $7 | $12 |
| Final assembly and packaging | $1.50 | $2.50 | $5 |
| **BOM** | **$35** | **$50** | **$69** |
| Allowance for scrap, inbound freight and duty (assumed 10 / 20 / 30 %) | $3.50 | $10 | $21 |
| **Landed** | **$39** | **$59** | **$90** |
| Left at $55 retail | $16 | −$4 | −$35 |
| Tooling, spread over the first 1,000 (assumed $8k / $15k / $30k) | $8 | $15 | $30 |

Totals are added before rounding. The target is $30 to $35 landed and $50 to $60 retail
([`brief.md`](../requirements/brief.md)). "Left at $55" is before tooling, certification, shipping to the
customer, payment fees, returns and support.

## What it says

1. **The target is missed even at the low end.** The expected case loses money at $55.
2. **The display is the largest single cost.** A volume quote for it would move this estimate more than anything
   else, up or down.
3. **The molded shells are about 3 % of the BOM.** Changing how they are made will not close the gap.

## How each part is made

| Part | EVT (3) | Production |
|---|---|---|
| Front shell, back plate | 3D printed, MJF nylon | Injection molded, PC/ABS |
| Internal steel plate | Laser cut | Stamped |
| Foot | Laser cut and bent | Stamped and bent |
| Gasket, button strip | Cut or cast | Molded silicone |

Nothing in the design needs CNC machining in production. Assuming $10k for the two shell molds, molding becomes
cheaper than CNC after roughly 170 to 350 units, and cheaper than MJF after roughly 540 to 1,500. So the plan is
to print EVT, probably print the 100-unit pilot, and mold for the 1,000.

**Rigidity:** it comes mainly from the steel plate, not the shells, so molding does not give it up. The plate's
battery window leaves it about a third as stiff there, which still has to be measured
([`enclosure-functional.md`](../architecture/enclosure-functional.md) §13).

## Not in the numbers

Certification, firmware and engineering time, the cost of the 3 EVT units, and the 100-unit pilot. Duty rates were
not looked up.

## Next, before the Concept gate

- [ ] Get a volume quote for the display, with supply commitment (Ty; suppliers are Ty's to contact)
- [ ] **Ty decides:** raise the retail price, change the display, or accept the gap in writing
- [ ] Price the full BOM once every capacitor has a rating and part number (`docs/ideas.md` #54)

## At every gate

This file is updated, and its first line is shown to Ty, before any gate passes. A gate over target passes only
with Ty's written decision here.

| Gate | What the cost has to rest on | BOM | Landed | Decision |
|---|---|---:|---:|---|
| 01 Concept | Estimate by block | $50 ($35 to $69) | $59 ($39 to $90) | **open** |
| 02 EVT | Priced BOM, plus what the EVT units actually cost | | | |
| 03 DVT | Supplier quotes, including tooling | | | |
| 04 PVT | Real pilot cost and yield | | | |
| 05 Production | Actual cost, reviewed at every design change | | | |
