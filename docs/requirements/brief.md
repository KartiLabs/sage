# Karti Frame mono · Ideation brief

Source: `interview.md` (2026-11-30). Gate: **00 · Ideation**.

## Problem
The fridge magnet has been static forever. People want to put meaningful things where they'll see them every
day (photos, today's priorities, a reminder that they're loved) without cluttering the fridge.

## Who it's for
- **Fridge-art people:** want sentimental photos that change.
- **Type-B doers:** want today's priorities and calendar in front of them.
- **People who need a lift:** affirmations, and in v2 notes from family.
User and buyer are mostly the same person; also a strong gift (buyer ≠ user).

## What it is
A 4.7" monochrome (16-level grayscale) e-paper picture frame, about 12.7 mm thick, that sticks to any steel surface
or stands on a magnetic foot. It rotates the owner's photos on an interval they choose and can show today's calendar.
Setup and content come from a web page the frame hosts itself; everything stays in the home.

## Must / nice / not
| Must (v1) | Nice (v1 if cheap) | Not (v1) |
|---|---|---|
| Photo rotation, user-set interval, battery-life estimate shown | Affirmations | Notes sent from outside the home (v2, needs relay) |
| Image quality better than the market (no banding, good dithering) | Apple / Outlook calendars | Touch, sound, accounts, Karti cloud for user data |
| Guided setup in ≤ 5 minutes, frozen setup screen in the box | Manual firmware upload | Color (later product: Karti Frame color) |
| Daily calendar view from a private iCal link | | Waterproofing |
| Magnet mount that survives door slams + magnetic foot | | |
| Survives 6 ft drops onto hard floors | | |
| OTA updates from Karti Labs, ≥ 6 months per charge at daily refresh | | |

## Where it lives (summary; full spec in `environment.md`)
Fridges, toolboxes, garages, shelves. −18 to 38 °C, up to 90 % RH, dust and splashes (IP54), 1.8 m drops, 5-year life
(10 stretch).

## Business
| | |
|---|---|
| Target retail | $50–60 |
| Landed cost (Ty's estimate) | $30–35 |
| Volumes | EVT 3 · pilot 100 · year one 1,000 |
| Markets | US + Canada first; design for EU/UK |
| Sourcing | Parts stocked by the chosen assembler (no consignment), with alternates |
| **Channel** | **Direct-to-consumer only at launch** (decided 2026-11-30) |

## Risks
1. **Margin:** $30–35 landed against $50–60 retail is ~1.7×. **Decision:** sell direct-to-consumer only at launch
   (no retailer cut). Still worth driving COGS down; revisit before any retail channel.
2. **Drop survival of a 4.7" glass e-paper panel:** drives the whole enclosure.
3. **Calendar setup friction:** the private iCal link is a desktop-only step for Google.
4. **Panel:** **ET047TC1** (confirmed by Ty). Single source; confirm supply and operating temperature range.

## Success criteria
1. First photo on screen ≤ 5 minutes from opening the box, with no app install.
2. No visible banding or artifacts on a standard photo test set.
3. ≥ 6 months per charge at one refresh per day plus a daily calendar poll.
4. Survives 6 ft drops (DVT protocol) with a working display.
5. Stays put on a fridge through a door slam.

## Recommendation
**Go. Passed by Ty on 2026-11-30.** Clear use case, mostly proven parts, and a schematic already captured. Concept must close the margin
question and prove the drop strategy before EVT layout is finalized.
