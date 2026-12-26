# XA26 · Is the flute return identifiable?

## Frozen design

The [flute grid](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/bore.h#L1-L23)
staggers pressure in space and time relative to volume flow. Test a local
plane-wave approximation at the first interface towards the foot.
Average the four adjacent pressures over both cells and both times.
Split the result with the signed interface flow and air impedance.
Target forward and backward pressures at the half step, in Pa.
This represents a local projection, not isolation of the bell.

Before looking at any intact attacks, require peak error ≤0.005 Pa
in each direction and exact sample of each nonzero absolute peak.
Use independent analytic traveling Gaussian pulses at 48 kHz,
unit outgoing amplitude centered on tick 70 and reflected gain
0, +0.75 and −1 delayed by 40 ticks. Include incoming-only.
Use σ 5 and 20 samples to test bandwidth, Courant 0.975, 1.18 kg/m³,
349.5 m/s and 19 mm diameter. Require a reversed flow control to
miss by at least 0.5 Pa in every case. All 288 ticks must be causal,
with no shift, gain fit or omitted edges. Matched return leakage must
stay below the same 0.005 Pa floor. Fail any case and hold both
forecast retries until a separately qualified reconstruction passes.
A pass still requires validation on the intact simulator before fitting.
