# XA33 · Travel and pitch during a flute attack

## Frozen protocol at df806c6

Test whether a short integer delay search and two local sine fits recover
known travel and carrier change better than a simultaneous 1310 Hz clock.
Use 288 samples at 48 kHz. For each slope −2 and +2 Hz per frame, initial
phase .4 and 1.2 radians, and delay 3, 9 and 15 frames, prescribe a cosine
sweep centered at 1310 Hz at frame 127.5. The receiver sees a .3 multiple
with known delay, including the corresponding prehistory. Require exact
delays, both recovered midpoint frequencies within 20 Hz, signed drift
error within 30 Hz versus 256 Hz for a fixed carrier, and aligned phase
within 1e−8 rad of zero. Compare against the existing 1310 Hz lead.
Require the fixed lead to miss by over .1 rad in every synthetic case.

Freeze an operating rule before analysis. Maximize normalized signed
cross correlation between the first 256 jet samples and a 256-frame
pressure segment at offsets 0–32 inclusive. Compare the lead before and
after alignment at 1310 Hz on that common duration. Select the frequency
explaining most pressure energy in each aligned 128-frame half on the
910–1710 Hz grid every 10 Hz. Recompute lead at that frequency relative
to the same half of the jet. Report change from the 1310 Hz half-window
lead independently of alignment. Use earliest maxima.

Use [Pajupilli](luthier2-sources.md#pajupilli) development attacks only,
[XA20 training](luthier2-hiss.md), seeds 17 and 29, ramps 8 and 32 ms,
aims 0 and 100 µm. Require all eight delay and frequency choices exact
against independent per-offset sums and full least squares, all angular
errors below 1e−8 rad including agreement with the historical fixed full
288-frame clock. Report search bounds and correlation. Development lag
and carrier are descriptive only. No independent propagation truth is
available for these broadband attacks. No forecasts or holdout attacks.

## Results

**Verified for the timing measurement only** · `taloneth_jet_clock`.
On 12 prescribed sweeps the old simultaneous six-window lead missed by
at least .48350 rad. The [new observer](../../src/submediant/jet_timing.py)
found all delays exactly. Local carriers at 1180 and 1440 Hz missed
the analytic midpoints by 2 Hz each. Signed change missed by 4 Hz
instead of 256 Hz. Worst aligned phase error was under 1.88e−16 rad.
An injected fixed carrier and a one-frame clock error both fail.

The table reports the maximizing offset in frames, signed correlation,
original 288-frame lead, change after shifting on the common 256-frame
span, local frequencies and wrapped local lead changes due only to
frequency selection. All angles are radians. No level or clock fitting
used any onset targets.

| Aim µm | Seed | Ramp ms | Lag | Correlation | Original | Shift Δ | Local Hz | Local Δ |
|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | 17 | 8 | 3 | .07915 | .06218 | .36035 | 910, 930 | 2.26765, 1.45822 |
| 0 | 17 | 32 | 5 | −.06008 | −.90250 | .62169 | 910, 910 | 1.18231, 1.40635 |
| 0 | 29 | 8 | 3 | .34646 | −1.32080 | .22520 | 1710, 1150 | −.38460, .10470 |
| 0 | 29 | 32 | 3 | .35222 | −1.93578 | .14845 | 910, 1120 | .77396, .33276 |
| 100 | 17 | 8 | 3 | .07914 | .06158 | .36041 | 910, 930 | 2.26769, 1.45863 |
| 100 | 17 | 32 | 5 | −.06016 | −.90268 | .62184 | 910, 910 | 1.18231, 1.40633 |
| 100 | 29 | 8 | 3 | .34641 | −1.32061 | .22560 | 1710, 1150 | −.38481, .10382 |
| 100 | 29 | 32 | 3 | .35220 | −1.93546 | .14845 | 910, 1120 | .77396, .33277 |

Direct least squares confirmed all frequency choices. Summing individual
offsets confirmed all delays. Maximum phase discrepancy was 6.44e−15
rad and correlation discrepancy 1.12e−16 or less. Two maxima were
negative, none exceeded .353 and ten of sixteen fits hit a search limit.
The observed changes therefore cannot certify physical propagation time
or a stable carrier. Qualify ambiguous observations in XA36 before using
them. The historical clock stays intact. No retry or holdout scoring.

## Replay

Run `PYTHONPATH=src:tests python -m unittest test_jet_timing test_wind_feedback`.
The [archived controller](https://github.com/rl337/submediant/blob/39969ba2304efa8504246ad79a2066e070781976/scripts/jettiming/control.sh)
uses only the eight development keys. With PJ pointing to
[Pajupilli 066976b](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/flute.cc#L788-L813)
(Apache-2.0), run that shell file from the repository root with a fresh
build directory as its sole argument. Use the Linux compiler setup in
[the incoming probe](luthier2-incoming-forecast.md#replay). At 500 Pa
target pressure with 6 mm edge and all holes open, retain only the
first 288 turbulence (m/s) and causal incoming pressure (Pa) observations.
Pressure is positive toward the player. Both direct runs produced SHA-256
`ea70c6ec7e74e27ab78eb1cb2a5ca659e147a3bc2098d93d485274bd29079415`.
The development prefixes have SHA-256
`99461320026561b50b0764686ab84f225733ece0fc2744fd33ad89488aa5b04b`.
