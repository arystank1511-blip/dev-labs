# Telemetry Lab

Offline engineering diagnostic for fictional greenhouse temperature sensors.
No real site, measurements or devices are connected. The contract uses
timezone-aware event and receipt timestamps, explicit Celsius units, and
fault records without values. Invalid inputs fail rather than being silently
repaired or imputed.

Run the test suite from the root:

    python -m unittest discover -s telemetry-lab -v

This lab is not a medical, safety-critical or operational alarm system.
