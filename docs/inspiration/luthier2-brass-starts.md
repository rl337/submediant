# Brass starts and travelling crests

Absolute agreement protocol frozen on the 88c1144 branch before rendering.
These are independent simulation targets. No historical improvement, acoustic
instrument accuracy or default equipment changes are being tested.

## Attacks

* IR41. Can a reduced resonant lip oscillator driven by settled mouth pressure
  reproduce the start of gazillion101's [Openhorn trumpet](https://github.com/gazillion101/openhorn/tree/7dbf224c3fbf1a5814f445b56cbefd9ba9028d65/rt)
  (Apache 2.0)? Call Voice.sample with trumpet_v3, chain off, zero bend and
  breath 64 and 96 over 127. Reserve 80. Take mean lip_probe[0] over the last
  125 ms in Pa as the native operating condition. Keep the attack itself hidden.
* IR59. Can a hybrid buzz with a resonant return and variable saturation
  reproduce the attack of GreasyCratez's [Brazz voice](https://github.com/GreasyCratez/Brazz/blob/5c122f1f166f64498f68c04e12d691ee62b506aa/src/br_engine.h)
  (MIT)? Trigger Hybrid at velocity 0.8, trumpet, default fixed shock,
  suppress detune, air noise, vibrato, scoop, fold and formant mix.
  Take left before master, blocks of 48. Vary diode drive 0.2, 0.8.
  Reserve 0.5. This is a normalized knob, with no calibrated pressure.

Each voice starts fresh on MIDI 60 at sample zero, mono 48 kHz for 500 ms,
without trimming, fitting, splicing or level matching. Repeat each host
process twice. Require identical bytes locally, finite nonzero settled RMS,
increasing positive pressure and valid synthetic register controls. Keep
every case even when wrong. No parameter fitting on any row.

For each hypothesis all three pairs must pass. Compare first 1 ms RMS bin
above 10% of final 125 ms RMS within 10 ms (1 ms quantization). Compare
Hann power fraction above 2 kHz over last 125 ms within 0.05 absolute
(8 Hz bins, digital output only). Classify twenty centered-for-DC 25 ms
windows at nearest intended period, RMS floor 1% of settled and correlation
0.8. Require at least four of first five labels equal, no two consecutive
octave or twelfth errors in first five on either side and all last five
intended on both. Synthetic silence, fundamental, octave and twelfth plus
a timed step guard classification and onset. No microphone uncertainty.
The gates allow early window ambiguity and modest timbral disagreement.

## P59a

Brazz [shape-dependent delay](https://github.com/GreasyCratez/Brazz/blob/5c122f1f166f64498f68c04e12d691ee62b506aa/src/br_engine.h#L754-L774)
suggests testing where brightness forms. In a lossless uniform tube, can
transport of a pure tone recover both the advancing positive peak and rising
second harmonic at intermediate stations? Compare one 500 Hz period at
1024 samples per cycle, 100, 2000 and 4000 Pa, distances 0, 0.5, 1 and
2 m in retarded time (subtract x/c). Air density 1.2 kg/m³, sound speed
343 m/s and nonlinearity 1.2. Freeze independent Bessel–Fubini values.
For sigma = 2πf β A x / (ρ c³) below one, the nth harmonic amplitude
relative to A is 2 Jn(n sigma)/(n sigma), with the linear limit at zero.
The crest advances sigma/(2π) cycles. Require every absolute H2/H1 error
≤ 0.0001 and peak time error ≤ 2 samples (discrete maximum within half
a sample before interpolation). At each amplitude the measured ratio must
increase with distance. A brighter input carrying the endpoint H2 throughout
and an output-only H2 insertion matching it at exit must each miss both
intermediate ratios at every amplitude. No loss, reflection, shock formation
or identification of the internal Brazz wave is inferred.
