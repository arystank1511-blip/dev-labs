# Telemetry Lab

Offline engineering diagnostic for fictional greenhouse temperature sensors.
No real site, measurements or devices are connected. The contract uses
timezone-aware event and receipt timestamps, explicit Celsius units, and
fault records without values. Invalid inputs fail rather than being silently
repaired or imputed.

Run the test suite from the root:

    python -m unittest discover -s telemetry-lab -v

This lab is not a medical, safety-critical or operational alarm system.

## Replay a known reporting gap

From the lab directory:

    python replay.py fixtures/events.jsonl fixtures/scenario.json > report.json
    python dashboard.py report.json report.html

Open the HTML offline. The early cutoff has 19/24 measured slots. At the
later cutoff one genuinely late event becomes visible (20/24); two slots on
glass B remain missing. Identical replay, conflicting duplicate, off-grid event,
sensor fault and two contiguous extreme values are kept separate. The causal
median/MAD baseline uses only previous healthy nonflagged slots and restarts
after a quality gap. The threshold is explicit, not learned or calibrated.
Episodes group adjacent flags; they do not diagnose a physical cause.
