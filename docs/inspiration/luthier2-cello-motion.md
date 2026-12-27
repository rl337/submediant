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
  1 and 0.0001. Compare with zero coupling. Over the second second,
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
