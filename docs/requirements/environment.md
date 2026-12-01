# Operating environment

Core value: *made for where it lives*. Each line has the test that proves it (DVT unless noted).

| Item | Requirement | How it's verified |
|---|---|---|
| Locations | Fridges, toolboxes, steel cabinets, garages, shelves (on the magnetic foot) | Field trial in EVT/DVT homes |
| Operating temperature | −18 to 38 °C (0–100 °F) | Temperature chamber, display refresh at both ends |
| Storage / shipping | −20 to 60 °C (proposed) | Chamber soak, then functional test |
| Humidity | Up to 90 % RH non-condensing; typical 50–80 % | 85 °C/85 % RH is overkill; 40 °C / 90 % RH 48 h soak |
| Ingress | **IP54** (dust protected, splashes from any direction) | IP5X dust + IPX4 spray test (pre-compliance lab) |
| Drop | **1.8 m onto concrete/tile**, 6 faces + 4 corners, working display after | Drop rig, panel inspection |
| Mounting | Holds through a fridge door slam; holds on the magnetic foot at 15° bump | Slam fixture; pull test (N) |
| ESD | ±4 kV contact / ±8 kV air on enclosure and USB-C | ESD gun (IEC 61000-4-2) |
| Radio | Reliable Wi-Fi when mounted on a fridge door, typical home distances | RSSI on steel vs free air; setup success rate |
| Lifetime | ≥ 5 years (stretch 10): panel refreshes, battery aging, 10k button presses | Datasheet budgets + button cycling |
| Battery | ≥ 6 months per charge at daily refresh + daily calendar poll | Measured sleep/active currents → model |

Open: confirm °F for the 0–100 range; panel temperature rating must cover −18 °C (most e-paper panels are rated
0–50 °C for operation). **This is a likely conflict to check against the ET047TC1 datasheet.** If the panel
can't refresh below 0 °C, the firmware skips refreshes when cold (the image stays) and the spec says so.
