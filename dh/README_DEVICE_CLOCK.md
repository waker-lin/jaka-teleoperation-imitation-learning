# XRobo device-clock interpolation

This overlay changes only the XRobo-to-original-arm compatibility path.

## Problem

The stock SDK reports poses at about 90 Hz, but the Windows/XRobo callback
delivers them in bursts: several samples can arrive within 1 ms, followed by a
10-20 ms pause.  The previous adapter used callback arrival time as both the
freshness and interpolation clock.  That turned a smooth device-space path into
short target bursts.

The transferred fault capture contained 821 tracking frames:

- host callback interval p95: 26.23 ms; max: 173.07 ms
- device timestamp interval p95: 12.12 ms; max: 13.06 ms
- host-time 125 Hz interpolation max angular rate: 4.77 rad/s
- device-time 125 Hz interpolation max angular rate: 2.27 rad/s

## Change

- Host receive time still controls freshness, stale detection, and safety.
- For XRobo compatibility input only, interpolation uses monotonic deltas from
  the device timestamp.
- A source-session change rebases the device timeline.
- The XRobo entry now imports `inspect`, fixing the observed runtime failure in
  `_XRoboReceiver.drain()`.

No tracking threshold, velocity limit, watchdog, collision guard, singularity
guard, or servo deadline was changed.

## Install

From the repository root:

```bash
tar -xzf /tmp/jaka-original-xrobo-device-clock-v1.tar.gz
```

## Validate

```bash
PYTHONPATH=src "$HOME/.venvs/embodied-hand-lab/bin/python" -m pytest -q \
  tests/test_xrobo_input_observer.py
```

Expected on Thor:

```text
13 passed
```

The test for the wrapper's adaptive `drain()` signature is skipped on Windows
where Python's Unix-only `resource` module is unavailable.
