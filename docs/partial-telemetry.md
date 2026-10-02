# Partial MQTT telemetry port

Selected changes from [upstream PR #27](https://github.com/branko-lazarevic/esysunhome/pull/27)
(head `51a62759b7680e86995a5b3d7e049c00e623f816`) were ported onto this fork at
`6baacf9`, preserving its daily battery energy and sensor state-class fixes.

## Commits and revert points

| Commit | Change |
| --- | --- |
| `08b8ed8` | Derive operating mode only from `systemRunMode`, including mode zero; start the select unknown and publish missing-mode availability updates. |
| `f8d50d6` | Preload diagnostics in the executor, correct the coordinator type import, and export `TelemetryData`. |
| `456db8e` | Require complete defined PV inputs and all three grid phases for sums; require battery magnitude and status for directional power; remove the raw CT-to-grid alias. |
| `f04898a` | Normalize three-phase flows only when PV, grid, battery direction, and load are present together. |
| `d8b975c` | Preserve zero-valued aliases, omit invalid SOC, and discard `None` measurements. |
| `d615a2e` | Additional fix beyond the PR: prefer observed zero PV/battery/load values over fallback sources. |
| `1310451` | Ignore unknown-only packets and add bounded DEBUG truncation diagnostics. |
| `509d52f` | Copy published telemetry into a snapshot and exercise coordinator/entity reporting. |

Use `git revert <commit>` to undo a change. Later telemetry commits build on the
input guards; when undoing several related changes, revert newest first. Runtime
behavior and its regression tests are kept together where possible.

## Reporting contract

The coordinator merges updates into its last-good cache. Missing readings must
therefore be omitted rather than synthesized as zeros. Genuine zero readings are
valid, including daily counter resets, SOC, and operating mode zero.

PV totals require all PV inputs defined in the device protocol, or a directly
reported total. Battery magnitude can update without status, but directional
battery readings require status in the same packet. Three-phase normalization
requires all source readings together. The significant-grid-reading preference
is retained from existing behavior.

Complete recognized segments preceding a truncated segment remain usable.
Empty and unknown-only packets do not update entity state. Truncation logs show
at most the first 64 payload bytes, excluding the outer header's user ID.

## Verification

Validation used Python 3.14.3, Home Assistant 2026.9.4,
pytest-homeassistant-custom-component 0.13.367, and pytest 9.0.3:

```sh
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements.test.txt -r requirements.txt
.venv/bin/python -m pytest -q --no-cov
```

The final suite passes 63 tests, covering mode retention, actual zero readings,
partial input dependencies, byte truncation boundaries, diagnostics export,
immutable telemetry snapshots, coordinator/entity reporting, and the fork's
existing battery counter behavior. Each code commit was also tested in an
isolated archived checkout.

Device validation remains necessary: observe regular packets, operating mode,
and power readings after restarting the integration. Stricter dependencies can
retain stale totals if required registers always arrive in separate packets.
This port retains existing connection availability and does not add per-sensor
expiry. No inverter command behavior or live device configuration was changed.
