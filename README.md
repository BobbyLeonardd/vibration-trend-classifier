# Vibration trend classifier

Entry for the make.fun bounty [Vibration Trend Classification and Onset Estimation](https://make.fun/bounty/u-quick-pika-95-7579-vibration-trend-classification-8b5c2a08).

`main.py` reads one JSON case (`timestamps`, `values`) from `MAKEFUN_INPUT_DIR` and writes
`{"label": ..., "onset_time": ...}` to `MAKEFUN_OUTPUT_DIR`, using only the Python standard library.
It estimates a robust local baseline, ignores low inactive readings and isolated glitches, then
classifies the series as `sustained_rise`, `step_stable`, `spike_recovery`, `no_change` or
`insufficient_data` (rules A/B/C) and reports the first departure time for any change.

Run it against a case directory:

```sh
MAKEFUN_INPUT_DIR=examples/input MAKEFUN_OUTPUT_DIR=/tmp/out python3 main.py
```

Licensed under the MIT license (see `LICENSE`).