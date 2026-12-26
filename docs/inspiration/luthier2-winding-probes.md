# IR78 and IR79 · Independent piano hosts

## Preregistration

These are direct instrument checks on new keyboard controls. The earlier
P78a and P79a material and support questions are outside this trial.
Retain the rights and physical calibration limits in [the inventory](luthier2-comparison-inventory.md).
Use fresh 48 kHz stereo 1 s events from zero, velocity 80, key held through
the end. Require nonzero finite samples and bit-identical pairs of fresh
processes. Archive hashes and numerical observations only. Render neither
a score nor third-party audio. No assertion of a calibrated physical piano.

**IR78.** [unsampled-piano](https://github.com/mgth/unsampled-piano/tree/e1d7886ec9e357394f0749daed931e8ee9bc6109)
(GPLv3). Use the Rust piano-core default full engine with only the
[Concert grand scale](https://github.com/mgth/unsampled-piano/blob/e1d7886ec9e357394f0749daed931e8ee9bc6109/presets/instruments/Concert%20grand/concert_grand.toml#L175-L185)
overrides. The model's scale law has a piecewise winding curve below
MIDI 41, and a power law from 41 up. Probe 38, 39, 42 and 43, withholding
the break pair 40 and 41. Require the jump between 40 and 41 to exceed
0.25 m, and a local scale implementation to recover all six lengths
within 1e−10 m, mass from tension and unstretched modal clock f0
within 1e−9 relative and the first 16 nominal stiff frequencies within
0.001 cent. Use original f0, tension and B as inputs. The host uses
f0 before the stiff shift. As a counterexample, smoothly interpolating
length across 39 and 42 must miss by at least 0.1 m on the reserved pair.

**IR79.** [Open Grand](https://github.com/o-zhu/open_grand/tree/f1e77c0a900c6841f443ee666dc9ec5cda4cb781)
(MIT, separate third-party notices). Use the shipping physical module
and default model, hall and mechanical noise off. Probe MIDI 29, 33
and 37 with the nominal 16 and 10 mm front and rear setbacks, then
hold out 24 and 14 mm. Use the host jacket mass and rigidity ratios,
string length, measured modeling anchor B and tuned fundamental as
inputs. Test an independent sine basis of 160 terms with distributed
mass and bending to recover its normalized partials. Match the 16th
to the declared B ratio using a scalar bending solve for each new
geometry as the host does. Check partials 2, 4, 8, 12, 20 and 24
independently to within 0.3 cents and require change above 0.001 cent
on at least one partial per key. A uniform wire must miss at least one
held partial by 0.01 cent. Preserve tension and geometry as simulation
controls only. A direct bass sample is not evidence for an actual setback.

**Common sounding check.** Using the left channel, apply a Hann window
to [0.05, 1) seconds with no onset alignment or gain fit. Record the
strongest bin in ±35 cents around each nominal mode, padding to 480000
points. Accept only interior peaks above −65 dB relative to the strongest
spectral line. On each event require at least four resolved modes of the
first eight and median error below 12 cents against the local model,
including all held cases. These limits allow coupled unison and
soundboard shifts. A miss refutes the affected instrument comparison.
Unusable captures leave the probe open.
