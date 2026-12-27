# IR43 · Re-entry into a ringing pipe

## Frozen protocol

Start at `c033115`. [Aulos](luthier2-sources.md#aulos) provides the direct
control. The earlier [P43a and P43b envelopes](luthier2-wind-gesture.md)
cannot recover oscillating pressure. Hypothesis: carrying both acoustic
rails across a breath interruption while deciding the attack fade from
breath and residual motion reproduces the upstream response more closely
than replacing the voice at the new gate.

Use the isolated reed voice at 48 kHz and 250 Hz. Hold breath control .75,
linear attack 32 and release 512 frames before level scaling. Set bore
control zero, tone .5, reed weight one, noise and chiff zero, input gain .8,
decay feedback .95, sustained feedback .93, no legato or external excitation.
Hold the first gate 1024 frames. Use 48, 379 and 400 low frames from
qualification. Reserve **367** frames until the comparison is registered.
Start with empty rails and compare the 512 frames after reopening. No
fitting, alignment or gain correction.

* For four consecutive 128-frame rectangular windows compare RMS and real
  and imaginary means against a unit complex exponential at 250 Hz, with
  negative phase and time reset at the window start. Use the voice output
  and low-pass bell state. Require relative Euclidean error below .03 per
  window across these six values. Require the fresh voice to miss at least
  one window by over .10 for every gap.
* Compare pre-gate breath, tracked motion and first startup gain after
  reopening within .01 in native control units. Require retained gain above
  .95 on the short and intermediate gaps, but below .01 for 400. The long
  gap exercises the voice's idle early return. A fresh attack fade here
  does not establish that stored acoustic samples have dissipated.
* Require identical host bytes across two processes per gap. Keep the
  original float32 reference and independently compute the native wave
  evolution in double precision. The windows allow for drift and division
  of nearly equal saturation primitives. Report all misses.
