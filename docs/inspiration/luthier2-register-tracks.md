# Register identity during sustained breath

## Frozen before capture on 3f4f4af

Use the [IR65 geometry and excitation](luthier2-vent-controls.md) and
[Trombolese f57b50f](https://github.com/KallumS/Trombolese/tree/f57b50fae1978e51c3e68b4cbf617171c89c1fdd/src/trombolese)
(GPLv3). This is a numerical model comparison. No measured player,
third-party audio or code imported into Submediant. Calibrate two
termination parameters only, the external pole and reflection magnitude
at DC for this cylinder. Use the declared atmosphere, waveguide section
rounding and vent coordinate, including the allocation of the vent to
the downstream edge of a cell. Freeze every host observation and the
unchanged RegisterResponse results before implementing the new bore.

### XA28

Can a complex frequency response for a vented cylinder reproduce
the discrete waveguide's dispersion, and can a duration check prevent
quiet spectral peaks being identified as sustained registers?

* Send a one Pa incident impulse into a resting, anechoically driven
  guide. Measure the reflected wave immediately before injecting each
  sample at 48 kHz, for 65536 samples. Use shut, 1/8, 1/2 and fully
  open vents, 150 and held 300 Hz dispersion references, 250 Hz loss
  reference. Repeat from rest. Compare the complex return at bins
  55, 124, 223, 410, 1024 and 4096. Require repeat equality, modulus
  error below 1e−5, wrapped phase error below 0.001 rad above 1e−4
  modulus, and a phase shift above 0.01 rad at one or more shared
  resolved bins on changing reference frequency. A zero excess
  propagation delay control must miss by over 0.01 in complex return.
* Reuse all fifteen IR65 breaths. Add 5250, 5750, 6250 and 6750 Pa
  at 40 Hz and 1/8 vent as an unseen sweep. Extend all rows to
  exactly 48000 samples. The first 16384 must preserve every prior
  host frequency. Keep the existing 8192-sample Hann readout for
  the early peak. Compare the last two disjoint quarter seconds,
  removing each mean. Require at least −40 dB in both windows
  relative to the first quarter RMS, change at most ±3 dB between
  them and peak drift within 100 cents for a sustained label. Use
  the same zero-padded FFT and band as IR65. A fall beyond 3 dB
  or either quiet window is decay. Otherwise report unsettled.
  Test labels independently with a 96 Hz tone, exponential decay
  at 4/s, exponential growth at 4/s and a quiet late tone. Require
  all four labels and at least one decay among the 40 Hz crossover
  probes. These are operational labels, not a stability proof.

### RE38 conditional on XA28

Can distributed delay and a calibrated end explain the crossover?
Use a causal time-domain equivalent built from aggregated propagation
kernels. No tuning against breath outcomes. Compare every early peak
with the host within 100 cents and require the exact low/high split
at 60 Hz including a first upper bin at 6500 Pa on the original
grid and the same bracket as the host on the new grid. Both sweeps
must exhibit a crossover. Require identical duration labels on all
19 breaths, with late frequency within 100 cents on every sustained
case. Record changes relative to the original implementation.
Even full agreement on a decaying crossover cannot qualify it as
a sustained register switch. Retain IR65 and any failed criteria.
