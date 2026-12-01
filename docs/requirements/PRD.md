# Karti Frame mono · Requirements

Each requirement is testable. P1 = must for EVT/v1, P2 = v1 if cheap, P3 = later.

## Display and content
| ID | Requirement | P | Verify |
|---|---|---|---|
| R-01 | 4.7" monochrome e-paper, 16 gray levels, full refresh with no visible banding or ghosting on the photo test set | P1 | Photo test set, visual + camera |
| R-02 | Photos are resized, cropped and dithered in the phone browser before upload; device stores finished frames | P1 | Upload flow test |
| R-03 | Stores ≥ 200 frames on board (soldered flash) | P1 | Fill test |
| R-04 | Rotation interval user-selectable within 1 h – 7 days; default 24 h | P1 | Settings test |
| R-05 | Settings page shows the estimated battery life for the chosen interval | P1 | Compare to measured model |
| R-06 | Daily calendar view from a private iCal (ICS) link, today's events, at least one layout | P1 | Google + Apple ICS test |
| R-07 | Affirmations as a content type | P2 | |
| R-08 | Notes sent from outside the home | P3 (v2) | |

## Setup, updates, controls
| ID | Requirement | P | Verify |
|---|---|---|---|
| R-10 | Ships showing a setup screen (e-paper holds it with power off) | P1 | Pack-out check |
| R-11 | First power-on enters setup: frame hosts its own Wi-Fi AP + web page; phone guided by on-screen QR | P1 | 5 naive users |
| R-12 | First photo on screen ≤ 5 min from opening the box, no app install | P1 | Timed user test |
| R-13 | Home Wi-Fi optional; needed only for calendar and OTA | P1 | Offline test |
| R-14 | OTA updates from a Karti Labs update server; manual file upload as fallback | P1 | Update + rollback test |
| R-15 | Two buttons: previous / next image, pin current image for today; hold both = setup mode | P1 | Functional |
| R-16 | Slide switch fully disconnects the battery (shipping / storage) | P1 | Off-state current < 1 µA |
| R-17 | LEDs: charging, charged, low battery; off otherwise | P1 | Functional |

## Power
| ID | Requirement | P | Verify |
|---|---|---|---|
| R-20 | USB-C charging only (5 V), single-cell Li-ion 1000–2000 mAh | P1 | |
| R-21 | ≥ 6 months per charge at 1 refresh/day + 1 calendar poll/day | P1 | Current model from EVT measurements |
| R-22 | Low battery: shows a "charge me" screen and shuts down cleanly before brown-out | P1 | Discharge test |
| R-23 | Stable power path: charging while running, plug/unplug, switch off, dead battery all behave | P1 | Power-path test matrix |
| R-24 | Charge only within the cell's safe temperature range (NTC) | P1 | Chamber |

## Mechanical and environment
| ID | Requirement | P | Verify |
|---|---|---|---|
| R-30 | ≤ 12.7 mm thick, minimalist picture-frame look | P1 | Calipers |
| R-31 | Magnets hold through a fridge door slam | P1 | Slam fixture |
| R-32 | Magnetic foot stand: one part, held by the frame's magnets, stable at a bump | P1 | Tip test |
| R-33 | Survives 1.8 m drops onto concrete (6 faces, 4 corners) | P1 | Drop test |
| R-34 | IP54 | P1 | Lab |
| R-35 | Operating, full function 0 to 38 °C; image retained −18 to 38 °C (refreshes deferred below 0 °C); ≤ 90 % RH (see `environment.md`) | P1 | Chamber |
| R-36 | Lifetime ≥ 5 years | P1 | Budgets |

## Compliance and privacy
| ID | Requirement | P | Verify |
|---|---|---|---|
| R-40 | FCC Part 15 + ISED using the ESP32-S3 module's grant; designed for CE/UKCA | P1 | Pre-compliance |
| R-41 | No user data leaves the home (photos, calendar contents); OTA downloads only | P1 | Traffic capture |

## EVT exit criteria (from Ty, expanded)
1. Board works end to end. Bodge wires allowed, each one logged with its fix for rev B.
2. Photos render fully with no banding (R-01).
3. Switch-off and dead-battery cases power the device down cleanly (R-16, R-22).
4. Power path stable across the test matrix (R-23).
5. Mechanical fit-up: board, panel, battery, magnets and foot fit the enclosure prints.
6. *Added:* programming/debug access works with the enclosure partly assembled.
7. *Added:* setup flow works on iPhone and Android from a powered-off frame (R-11).
8. *Added:* sleep and active currents measured; battery model confirms R-21.
9. *Added:* Wi-Fi RSSI and setup success measured with the frame on a real fridge door.
10. *Added:* storage write/read of 200+ frames (R-03).
