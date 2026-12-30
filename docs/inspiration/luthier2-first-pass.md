# RE60 · Separating a returning pulse from jet feedback

## Registration on 61827a2

A flute designer trying to predict the start of a note needs to know
when a wave actually returns toward the player. A peak in the response
to disturbing the jet may include the jet's own delay, reflected energy
and a new round of feedback. Use a known outgoing pressure pulse to time
the propagation alone before evaluating freely playing attacks.

* Reproduce [RE53](luthier2-jet-return.md) from the pinned development
  captures at both faces. Preserve the original unperturbed trace and
  both signs of the jet perturbation at frames 48 and 176. Require matching
  digests and original decisions. Keep 12 clear controls and 60 adverse
  controls with their specific warnings. No forecast attacks.
* Run Pajupilli's actual staggered bore step at 48 kHz on closed, uniform
  18 mm cylinders of 20 and 28 cells. Use unit Courant and disable only
  viscothermal loss in these cylinders. Apply a signed 1 Pa raised cosine
  over 12 frame intervals with peak at frame 6. Use a first-order absorbing
  source boundary with prescribed incident pressure. No jet. At faces
  +4 and +6 require outgoing and first positive-polarity reflection peaks
  within one sample and 5% of the analytically translated pulse for both
  signs. Require less than 5% leakage into the returning wave during launch
  and less than 5% after the first pulse has returned. A sign reversal or a
  delay error of four frames must fail.
* Repeat the pulse on copies of the actual loaded bore at frames 48
  and 176, including open holes, losses and each attack's coefficients.
  Clear only the copy's acoustic state and hold coefficients fixed, with
  no further jet input or feedback. Match outgoing time within one frame
  of propagation at .975 Courant and magnitude within 10%. Check both
  polarities. Require the strongest absolute return after launch to be a
  unique interior peak inside both 96 and 192 lag brackets from pulse
  center, stable within a frame at each face across signs, times and
  brackets. Require face +6 to precede +4 by one to three ticks.
* Restore live feedback on the original eight attacks. Require identical
  unperturbed taps. Count a reading only if frozen and active return
  times and measured lag at +6 agree within one frame and are strictly
  inside 0–32. Preserve every RE53 gate including the two directional
  tests, 288-frame support, .70 correlation, .05 lag margin and .20
  energy margin. Predict at least one usable reading per aim and ramp.
  Failure of a known lossless control makes the comparison inconclusive.
  Failure of timing or coverage after sound controls refutes usability.
