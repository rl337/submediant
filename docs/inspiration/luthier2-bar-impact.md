# Bar impact and material transfer

## Frozen on a4ece8c

At 24 kHz require every stated bound with no alignment, pitch or level fit
except the explicit force normalization and training below. These are
opt-in component tests. No listening, measured-instrument or preset claims.

* **XK13**. Compare the native exponential (0.1 ms), a 1 ms squared sine,
  and a moving 10 g mallet striking a 40 g, 300 Hz mode through 80 kN/m
  unilateral contact. Start at zero deflection with mallet velocity 1 m/s
  and bar velocities −0.3, 0, +0.3 m/s. Stop at first separation, with
  no hysteresis. Against independent adaptive integration require each
  force within 0.1% relative L2 and separation within one sample. Scale
  every pulse to 0.01 N s within 1e-10 N s, measure the first −3 dB
  amplitude crossing on a 1 Hz grid and require all three stationary
  widths to differ by over 50 Hz. Require over 10% raw impulse span
  relative to rest across restrikes, while prescribed force stays fixed.
* **P04c**. Require the XK13 restrike and isolate five further effects.
  Use velocity after unit modal impulse in bending, torsion and axial
  motion (300, 810, 1500 Hz), first 50 ms. Mirror a half-width offset
  to reverse torsion alone. The center pickup must hide it and opposite
  pickups recover it by differencing. Turn a quarter-strength axial drive
  on and off at fixed bending. A released pedal adds 20/s to 2/s loss,
  so its 50 ms amplitude ratio must match exp(−1). Couple a 300 Hz
  tube mode to bending at 0.04 times squared angular frequency, compare
  with the uncoupled trace. Require analytic trace, null, ratio and
  symmetry errors below 1e-8, and each active contribution above 0.1 peak.
* **IR49**. Host the original Balatube ModalVoice at 300 Hz and 0.3 s
  base T60. With matched unit impulse and equal-energy tapered noise
  (1, 15 and held 7 ms) on the external input, predict 3072 signed
  pre-effects samples for each material from modal metadata. Require
  relative L2 below 0.5% per render and over 20% error swapping endpoints.
* **P49a**. Given each endpoint's pole frequencies and decay, estimate
  six normalized gains jointly from the 1 and 15 ms responses to known
  excitation. Withhold the entire 7 ms noise burst and seed. Require
  absolute gain errors below 0.005 and relative held waveform error
  below 0.5%. Fitting as if the training drive were an impulse must miss
  the held waveform by over 10% for each endpoint. Reject rank deficiency.
