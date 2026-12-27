# IR75 · A bassoon resonance downstream of the reed

## Protocol at c033115

[Breathz](luthier2-sources.md#breathz) by GreasyCratez, MIT,
[669972be48e3](https://github.com/GreasyCratez/Breathz/tree/669972be48e3e12126bcf7a1333180e7420f772e)
provides the target. P75a already demonstrated local separation. Here
the question is whether a native pressure loop and a separate output
path can reproduce direct upstream observations when only the first
body resonance changes. No optimization, level matching, alignment or
automatic playback changes.

Use the upstream [Voice::run](https://github.com/GreasyCratez/Breathz/blob/669972be48e3e12126bcf7a1333180e7420f772e/src/bz_engine.h#L536-L793)
with the [bassoon](https://github.com/GreasyCratez/Breathz/blob/669972be48e3e12126bcf7a1333180e7420f772e/src/bz_bank.h#L114)
double reed and taper body, normalized breath .78, embouchure .48 and
brightness .70. Isolate the tube at 48 kHz with 400 samples of delay,
.982 return, .6 one-pole update, unity trim, no noise, pitch drift,
scream or other effects. Use a step from rest, 4096 samples, 240 Hz
nominal body resonance, 420 Hz development and 315 Hz held out.
The second resonance stays at 1900 Hz. Probe the DC-blocked return at
the valve and the output of the tube, both dimensionless. Compare
the same sixteen attack and sustain observations per setting (eight
512-sample windows on each channel). Each observation holds RMS and the
real and imaginary parts of rectangular-window complex mean projections
onto 120, 240, 420 and 1490 Hz with phase reset per window.

Require repeatable C++ float32 captures in two fresh processes and
bit-identical pressure across all settings in each implementation.
Require native float64 relative vector error below .002 on every window
against its corresponding upstream observation. Keep floating-point
precision differences inside this tolerance. The spectral envelope
of each shifted output must move by over .02 in Euclidean distance
on globally unit-normalized projection magnitudes versus nominal in
both engines. This rejects a static filter. Require nonzero finite
windows. No inference about anatomical geometry or calibrated pressure.

## Body response · verified

The [native implementation](../../src/submediant/bassoon_bell.py)
updates a clipped valve and its traveling delay a round trip at a time.
TaperRadiation uses bilinear filter transfer functions with no signal
return to the valve. The double-reed formant stays at 1490 Hz and the
low-pass cutoff at 516 Hz. Only the lower body resonance changes.

| Body resonance | Maximum relative observation error | SHA-256 shared by both direct captures |
|---|---:|---|
| 240 Hz | 1.184e−6 or less | d7574fb522efb24d0391b485053f82fb1ec67f5abc40da1d9776b78c69c63b90 |
| 420 Hz | 1.370e−6 or less | ab0af0613b940886648cef88697a92eb00fe17d93fc302fa1a655b0937731919 |
| 315 Hz reserved | 1.405e−6 or less | 3e818d851b442085a1cb7f2a0c76726aa48be916b66871f5de6f84294fdd4b96 |

Both implementations retained identical return samples across settings.
Minimum output spectral distance was .0633904 upstream and .0633903
locally. A fixed resonance and a leak into the pressure loop both fail
`taloneth_bassoon_bell`. The engine's taper represents one digital bassoon
voicing. No claim about physical boot geometry, a recording, a complete
preset, filter saturation or equipment playback follows from this result.

## Reproduction

Run `PYTHONPATH=src:tests python -m unittest test_bassoon_bell` for the
native replay. For direct recapture, use a separate checkout of
[4779850](https://github.com/rl337/submediant/tree/47798509f0995eac3d65904d792601283d0c760c/scripts/bassoons).
Set ROOT to that checkout. Work in an empty private directory. Extract
the upstream `src/bz_engine.h` and `src/bz_cal.h` unchanged into that
directory. The host replaces the unused MPC parameter declarations
with their count only. Use GCC 14.2, Python 3.13 and Linux x86-64.

```sh
echo 'namespace bz { constexpr int Count = 68; }' >bz_params.h
g++ -std=c++17 -O2 -ffp-contract=off -I. "$ROOT/scripts/bassoons/bassoon_host.cpp" -o capture
PYTHONPATH="$ROOT/src:$ROOT/tests" OPENBLAS_NUM_THREADS=1 python "$ROOT/scripts/bassoons/measure.py"
```

Only window summaries are checked in. Raw captures are interleaved
little-endian float32 pressure and output. Upstream MIT notice and
license are available [here](https://github.com/GreasyCratez/Breathz/blob/669972be48e3e12126bcf7a1333180e7420f772e/LICENSE).

| Input or output | SHA-256 |
|---|---|
| Source archive | 8141e77c21a0370f0b76cc12695bc2ef5652d600e406e9f1fee5a3588f40f19c |
| bz_engine.h | e37eec899ddbe7e54dcced01988544eacb86030d982b87fa57f3622ccbedd534 |
| bz_cal.h | 9549d61559dbb642e7e647432fce1e73207bb86a4473df3c61295ceb160b0168 |
| windows.json | 4bbc85349ead75b1cc1ad5f6a628105eeadb50ec4a0eb59eb44da1e7349ea735 |
