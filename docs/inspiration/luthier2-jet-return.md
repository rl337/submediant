# RE53 · Does a longer calibration isolate a flute return?

## Registration at 391d71b

A flute designer wants to time the first sound returning toward the
player as breath starts. If a search ends at its strongest sample, that
sample could still be on the rising edge of a later wave. The timing
would then be misleading as a predictor of the note's onset.

Repeat [RE52](luthier2-air-retries.md) on the eight development attacks
only. Predict that a separately measured differential return will have
the same timing at early and late excitation, travel toward the player
across two observed faces and leave at least one usable reading in every
aim × ramp group within the original 288 samples. No forecasts or held
attacks. A missing or mismatched capture stops scoring.

* Freeze RE52 at the original face four cells toward the foot. Keep aims
  0 and 100 µm, seeds 17 and 29, ramps 8 and 32 ms, one 6 mm edge at 500 Pa
  target and all holes open. Preserve the [XA37](luthier2-jet-search.md)
  grid, 48 kHz clock, first 256 jet samples and delays 0–32. Require
  .70 correlation, .05 separation at four samples, .20 energy separation
  at 200 Hz, all edge exclusions and the named warnings. Require 12/12
  clear controls with exact delays and under 20 Hz pitch error and 0/60
  adverse accepted with seeds 41 and 53. Verify both baseline and trial.
* On fresh copies of each development attack, calibrate for 384 samples.
  Keep the unperturbed copy and add either +.1 or −.1 m/s at sample 48
  or 176 of a separate copy. At faces +4 and +6 isolate the incoming
  pressure in Pa with [the curvature separator](../../src/submediant/pressure_analysis.py).
  Check against the independent host calculation within 1e−10 Pa.
  Require identical pre-pulse histories, repeatable captures and exact
  recovery of the +4 original 288-frame positive-pulse records.
* Difference each pulse with its unperturbed copy. For each polarity
  and their central difference require a nonzero, unique interior peak of
  absolute response over 0–96 and 0–192 frames after injection. Require
  those six peak times to agree within one frame at each face and start
  time. With .975 Courant, a returning wave should cross face +6 before
  +4 by roughly two samples. Require one through three samples for each
  central difference in both brackets. The peak of a driven simulation
  includes the exciter and bore. It does not measure jet speed directly.
* Use only the first 288 unperturbed frames at the new face +6 for the
  candidate. Require the two long-bracket central peaks there and the
  selected lag all strictly inside 0–32 and within one sample, plus all
  quality and directional checks. Keep the early and late clocks, two
  independent seeds per cell and all four coverage gates. No delay fitting
  or picking the better face after observing the calibration.
