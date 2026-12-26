# Circuit controls for simultaneous changes and repeated gestures

## Frozen comparison on f0ed8de

These are absolute agreement studies. There is no equivalent wave port,
capacitor state or scanner table in the existing model. Use external
numerical baselines in place of old samples. Pin inputs and outputs at
the same frame, without alignment or normalization. Require two identical
process captures, finite complete rows and the negative controls below.
Invalid evidence is inconclusive. Exceeding any error bound refutes
the corresponding agreement claim. No playback claim.

* **NF18 and P18a.** Recomputing a series impedance after a batch of
  edits should preserve the capacitor's incident wave and match immediate
  propagation independently of edit order. At 48 kHz start with 1 kΩ,
  2 kΩ and 10 nF. Change all three at frame 3, in all six orders, to
  2 kΩ, 500 Ω and 22 nF or the held 330 Ω, 820 Ω and 4.7 nF.
  Drive 1 V, 0.5 V, 0 V, −0.375 V, then four zeros. Use the source
  sign giving positive charge. Compare both nested parent impedances
  (1e−9 Ω), capacitor incident and reflected waves (1e−12 V) and
  instantaneous stored energy (1e−19 J). Require the external deferred
  and refreshed run to agree with immediate propagation. Leaving
  deferred leaves disconnected from parent refresh must cause over
  1 Ω and 1e−4 V peak error in each case. Check the initial charge
  from Kirchhoff's law. Parameter work is outside this test.
* **NF23.** A reversible linear sweep over nine taps, one slot after
  the phase origin, should reproduce both channel weights of BYOD
  at table nodes. Test all nine taps at indices 0, 16, 63, 64, 95,
  191, 255, 384, 512, 640, 767, 895, 959 and 1023 of 1024.
  Hold the odd indices out. Require unit sums and maximum absolute
  coefficient error within 3e−6. Using identical channel phases
  must miss by over 0.5 on both partitions. No rotor, audio filtering,
  modulation smoothing or interpolation between table nodes.
* **NF24 and P24a.** A linear capacitor state transition measured with
  one unit excitation per column should reproduce a circuit's second
  hit better than clearing all charge. Drive the hat resonator at 48 kHz,
  82 kΩ feedback, 680 Ω ground and 27 nF for both tuned capacitors.
  Apply one frame at 1 V then one at −0.375 V or held 0.625 V, separated
  by 3, 11 or held 23 frames. Measure all three capacitor incident
  waves and output for every frame through 15 frames after the second hit.
  Compare continued, first-only and fresh second-only runs. Require
  all voltages and the superposition residual within 5e−5 V (single
  precision accumulated through 39 frames). In each pair require
  over 1e−4 V second-window peak difference in capacitor state and
  in output versus a fresh circuit. No mechanical contact or hat sample.
