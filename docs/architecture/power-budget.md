# Power budget (first estimate, to be replaced by EVT measurements)

Assumptions are marked; every number gets measured in EVT (exit criterion 8).

| State | Current (assumed) | Time per day | mAh/day |
|---|---|---|---|
| Deep sleep: ESP32-S3 ~10 µA, LDO Iq, PCA9535, PMIC off, leakage | **~30 µA** (target ≤ 50 µA) | ~24 h | 0.72 |
| Wake + panel full refresh (MCU + PMIC + panel) | ~150 mA | ~4 s | 0.17 |
| Daily calendar poll over Wi-Fi (connect, fetch ICS, render) | ~200 mA | ~10 s | 0.56 |
| **Total** | | | **≈ 1.45 mAh/day** |

| Battery | Usable (80 %) | Estimated life |
|---|---|---|
| 1000 mAh | 800 mAh | ≈ 550 days (~18 months) |
| 1500 mAh | 1200 mAh | ≈ 830 days |
| 2000 mAh | 1600 mAh | ≈ 3 years |

**Finding:** on paper, even 1000 mAh beats the 6-month target by ~3×. **Sleep current dominates**, so the
real risk is a leakage path (PMIC, LEDs, pull-ups, charger reverse current), not the refresh. If EVT confirms
≤ 50 µA sleep, a **smaller, thinner battery** helps both the 12.7 mm thickness and the COGS target.
Li-ion self-discharge (~2–3 %/month) is ignored here and costs a few months at the long end.
