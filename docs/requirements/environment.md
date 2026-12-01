# Operating environment

Core value: *made for where it lives*. Each line has the test that proves it (DVT unless noted).

| Item | Requirement | How it's verified |
|---|---|---|
| Locations | Fridges, toolboxes, steel cabinets, garages, shelves (on the magnetic foot) | Field trial in EVT/DVT homes |
| Operating — full function | **0 to 38 °C (32–100 °F)** | Chamber, display refresh at both ends |
| Operating — image retained | **−18 to 38 °C (0–100 °F)**: holds the last image, defers refreshes until warm | Chamber: cool below 0 °C, confirm image persists and no refresh is attempted; warm and confirm it updates |
| Storage / shipping | −20 to 60 °C (proposed) | Chamber soak, then functional test |
| Humidity | Up to 90 % RH non-condensing; typical 50–80 % | 85 °C/85 % RH is overkill; 40 °C / 90 % RH 48 h soak |
| Ingress | **IP54** (dust protected, splashes from any direction) | IP5X dust + IPX4 spray test (pre-compliance lab) |
| Drop | **1.8 m onto concrete/tile**, 6 faces + 4 corners, working display after | Drop rig, panel inspection |
| Mounting | Holds through a fridge door slam; holds on the magnetic foot at 15° bump | Slam fixture; pull test (N) |
| ESD | ±4 kV contact / ±8 kV air on enclosure and USB-C | ESD gun (IEC 61000-4-2) |
| Radio | Reliable Wi-Fi when mounted on a fridge door, typical home distances | RSSI on steel vs free air; setup success rate |
| Lifetime | ≥ 5 years (stretch 10): panel refreshes, battery aging, 10k button presses | Datasheet budgets + button cycling |
| Battery | ≥ 6 months per charge at daily refresh + daily calendar poll | Measured sleep/active currents → model |

**Resolved 2026-12-01 (ET047TC1 datasheet v0.1).** The panel is rated **0 to +50 °C operating**, −25 to
+70 °C storage. Storage is covered. The cold end of operating is not, and no e-paper panel in this class
fixes it — 0 °C is the normal commercial limit.

Rather than drop the garage and toolbox use cases the brief names, the requirement is **split in two**, which
matches how the technology behaves: e-paper is bistable, so a cold frame still *shows its picture* — it just
stops changing until it warms. That is a product behaviour worth stating on the box, not a failure.

Gating refreshes on temperature needs only a **small** hardware change. The panel's thermistor already
reaches the TPS65185's TS pin through jumper R29 — but so does a board-mounted NTC (R18), and two
thermistors in parallel read about half the right resistance, so the PMIC currently reads far too hot.
Making R18 DNP leaves the panel's own sensor, which is the one that matters. See
`docs/dfm/schematic-review.md` C2.

At the hot end, E Ink asks for a "radiation structure" to hold the temperature spec. A sealed IP54 plastic
frame in direct sun is worth a thermal check before DVT.

See `docs/architecture/panel-ET047TC1.md` §3.
