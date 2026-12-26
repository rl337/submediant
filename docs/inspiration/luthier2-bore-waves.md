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

## Results · Refuted

All peak times agreed. The narrow pulse leaked just over the allowed
0.005 Pa into the return even on the matched line. This is spatial
and temporal averaging error on a known signal. It prevents confident
attribution of weak early returns. Neither an intact measurement nor
a new forecast was attempted. RE29 and RE30 require a better separator.

| Outgoing | Return gain | σ 5 maximum error in Pa | σ 20 maximum error in Pa |
|---:|---:|---:|---:|
| 1 | 0 | 0.00507759 | 0.00032041 |
| 1 | 0.75 | 0.00507759 | 0.00022525 |
| 1 | −1 | 0.00507759 | 0.00045338 |
| 0 | 1 | 0.00507759 | 0.00032041 |

Reversing flow missed by at least 0.914 Pa. At the center of a unit
outgoing pulse with no return, the midpoint average attenuates the
pressure peak while the flow sample already sits at the true peak.
The split assigns half that pressure deficit to each component.
A future reconstruction should account for this stagger before
testing unseen bandwidths. Retain the original amplitude tolerance.

The [reference revision](https://github.com/rl337/submediant/tree/e9bd966fb2ceeac7dbd3810fe146364394befba1/scripts/history)
preserves analytic pulses and sampling coordinates. Replay with
`PYTHONPATH=src:tests python -m acceptance run taloneth_bore_direction`.
The study uses the grid convention of Pajupilli 066976b, Apache-2.0,
without treating synthetic incident waves as an external recording.
