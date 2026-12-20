# A three-day independent follow-up

Build a separate small project: **IMU fault detection with delayed recovery**.

Day 1 — replicate or challenge:
- Execute TiltLab from a clean folder and confirm the default mixed-condition results.
- Change the seed range and record mean errors.
- Draw the two confidence terms as functions of their inputs. Explain the 1 g assumption.

Day 2 — create one new design:
- Add a confidence mechanism using a moving average or hysteresis rather than instantaneous gating.
- Add longer disturbance and larger bias scenarios to a separate script; compare fixed, adaptive, and your new variant.
- Keep the same test samples for all methods. Do not select only favorable trials.

Day 3 — communicate results:
- Write the method and reasons for any thresholds you chose.
- Plot error, gain, and recovery time.
- Report failure cases, not just percentage improvement.
- Record a brief demo explaining the trade-off in your own words.

If the new design fails, that is a valid result. A well-explained failure can show stronger engineering judgment than a cherry-picked success.
