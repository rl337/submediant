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
