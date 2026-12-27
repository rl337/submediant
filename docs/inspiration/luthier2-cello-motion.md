# Cello motion and contact

## Frozen questions

Batch 20, base 804211a. Tests use independent simulations, with no
claims about improving a preset. Apply every bound on both cases.
A missing or inaccurate numerical comparator blocks interpretation.
Reject a physical prediction if it misses even one valid case.

* **P33a**. A vibrato command must move the actual delay tap. At
  48 kHz feed a complex sinusoid at 150 or 200 Hz through a delay
  equal to one nominal period modulated by ±30 cents at 5 Hz over
  one second. Recover delay and instantaneous frequency from output
  phase against ideal continuous sampling. Require under 0.001 sample
  and 0.01 Hz peak errors. The fixed tap must miss by over three
  samples and 0.3 Hz. This observes a single pass through a delay.
* **P33b**. After lifting a bow, passive motion must continue without
  contact work. At 48 kHz start a 240 or 320 tick loop with a stored
  sine wave of 0.15 m/s peak. Return gain 0.98, impedance 1 N s/m
  per rail. Compare zero load with residual 0.1 N load at 0.2 m/s
  bow speed, friction coefficient 0.5, for ten returns. Require zero
  lifted force, velocity within 1e-10 m/s of the free geometric tail
  and last-period RMS over 0.05 m/s. With ongoing contact require
  positive driver work over 0.01 mJ and over 5% relative waveform change.
* **XS14**. In a reduced near-resonant model, a region of repeated
  bow-driven amplitude bursts should track a bridge mode when its
  center shifts from 175.1 to 195.1 Hz. Sweep pitches from 155.1 to
  215.1 Hz in 5 Hz steps with bridge Q 13.4. Use fixed saturated bow
  gain 70/s at zero amplitude, unity uncoupled equilibrium amplitude,
  reciprocal coupling 60/s and initial string and bridge envelopes
  1 and 0.0001. Compare with zero coupling. From 1 s to 2 s,
  sample at 1 kHz. Require at least two peaks of prominence 0.2,
  amplitude span over 0.3 at each center and no such bursts uncoupled.
  The strongest burst must lie within 5 Hz of the mode on both sweeps.
  Compare span and peak count against adaptive integration with
  tolerance 0.001 amplitude and exact count. This tests amplitude
  instability, not a full stick-slip solver.
* **XS15**. A spring-damper fingertip should leak energy to the
  afterlength and increase upper-mode loss at fixed vibrato. Send a
  unit travelling sinusoid in modes 5 and 8 around a 240-tick speaking
  loop, with 96 ticks behind the finger. Apply ±20 cents at 5 Hz
  over 200 ms at 48 kHz to the speaking delay and move the other
  delay oppositely. Return gain 0.999 per loop, rail impedance
  1 N s/m, spring 50 kN/m and damping 10 N s/m. Compare with a
  rigid partition. Measure incident speaking-wave RMS loss from the
  first to last 40 ms and cumulative energy sent behind the finger
  relative to incident speaking energy. Require over 1 dB extra
  loss and over 0.1% transmission on both modes, zero rigid leakage.
  Compare with full-history interpolation and an implicit spring
  balance to within 1e-6 dB and 1e-8 in energy ratio.

## Sources and controls

The [frozen protocol](https://github.com/rl337/submediant/commit/14943c2ce456065a444cbe4541ffa3fbf81bf390)
precedes the [reference program](https://github.com/rl337/submediant/tree/fd3ec75ea9b49d46676d7683364ac1eeb90b8562/scripts/cellos).
Run `PYTHONPATH=src:tests python scripts/cellos/reference.py` at that
revision. The scalar analytic bounds and independent simulations use
float64. The adaptive solver uses relative tolerance 1e-11 and absolute
tolerance 1e-13. A fresh run reproduced the [frozen measurements](../../tests/fixtures/cellos/reference.json)
byte for byte. The [stories](../../tests/fixtures/acceptance/cellos)
compare at the same sample offsets without alignment or gain fitting.
The [native services](../../src/submediant/cello_motion.py) are injected
by CelloMotionConfig. The [substitution tests](../../tests/test_cello_motion.py)
reject fixed taps, continued contact, zero coupling and rigid-only stops.

* 3mr3kurt's [cellomodel.h](https://github.com/3mr3kurt/cellophysicalmodelling/blob/8eabb464c69e0fbc5018445d0f0023e4759c8a5c/cellomodel.h#L54-L93)
  computes a delay without using it in the read address. The release
  flag changes feedback gain but leaves the force-driven noise term
  active. Source inspection only. Reuse rights are unknown. No C code
  was imported or executed. SHA-256
  `4389605c29d3fbab05ef00763e3a9c3aaa46eb331d7838bda987c381560cdb48`.
  We test the routing risks independently.
* xirtus's PMS (MIT or Apache 2.0) suggests
  [bridge settings](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/bowed_string.rs#L114-L128)
  and [finger impedance](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/docs/CHIMERAX_DEEP_LEADS_STRINGS_BODY_SPACE.md#L42-L55).
  SHA-256 `de09fdb3b9c01a612e8fcc260b87ca06e26f7018564ef3f900fc0c0331408551`
  and `1d77278e5d6c6a09cbad36c88eda07e9dadf949a1a1d48c97c11edda0b72575f`,
  respectively. We used these leads for independent reduced models.
  Neither case verifies an upstream paper or a particular real cello.

## Findings

**P33a verified**. MovingTap interpolates adjacent history samples.
Continuous phase inversion on the ideal signal recovered the requested
delay within 1.4e-10 sample and frequency within 5.1e-9 Hz. The fixed
read missed by 5.594 and 4.195 samples at 150 and 200 Hz respectively,
and by 0.544 Hz at both frequencies. Native maxima were 1.10e-5 sample
and 6.17e-5 Hz. The test observes one tap, not the pitch of the C model.

**P33b verified**. BowedLoop limits the force needed to match the
bow speed by the normal load times the friction coefficient. The lifted
force was zero on both loops. Free velocity agreed within 5.56e-17 m/s
and retained 0.08666 m/s RMS on the last pass. Bow work with residual
load was 0.38563 and 0.51417 mJ for 240 and 320 ticks respectively.
The relative waveform difference exceeded 1.305 on each loop.
Driver work includes contact dissipation and does not measure radiation.

**XS14 refuted**. BridgeEnvelope integrates complex string and bridge
amplitudes u and v in the frame rotating at each nominal pitch.
The string drive is `70 (1 − |u|²) u` per second and the bridge pole is
`−π f_bridge / Q + 2π i (f_bridge − f_string)`. Each mode adds i times
the coupling rate times the other amplitude. The fixed-step complex
Runge-Kutta solve agreed with the adaptive four-real-state solve to
3.54e-9 span and exact peak count over 52 trajectories.

| Center (Hz) | Pitch of largest span (Hz) | Adaptive span | Native span | Bursts |
|---|---|---|---|---|
| 175.1 | 175.1 | 0.006516812 | 0.006516813 | 0 |
| 195.1 | 195.1 | 0.034850902 | 0.034850906 | 0 |

Removing coupling gave constant amplitude. The small residual modulation
tracked resonance but neither case produced qualifying bursts. The
saturating drive represents average gain only. Before any future
generalization qualify a stick-slip source and measured bridge response
against an independently observed wolf.

**XS15 verified**. SplitCourse solves velocity continuity and force
balance at a Kelvin-Voigt stop by implicit spring extension. Both
fixed-end returns reverse sign. The reference solved displacement
using all prior samples while the native solver recycled circular
histories. Worst differences were 2.17e-13 dB and 6.39e-16 energy ratio.

| Initial mode | Rigid loss (dB) | Compliant loss (dB) | Outgoing / incident energy |
|---|---|---|---|
| 5 | 0.714 | 30.547 | 23.57% |
| 8 | 1.408 | 38.366 | 1.83% |

Rigid transmission was zero. The table counts outgoing returns,
not net stored energy. Loss measures total motion after initializing
one mode. Both trajectories include the same fractional interpolation.
No finger mass, relaxation branch or live playing controls are implied.
