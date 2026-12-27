# XA30 · Can a static supply select distinct sustained notes?

## Registration at 367c907

Test the existing [outward lip](luthier2-register-tracks.md) and
[inward reed](luthier2-reed-motion.md) without breath modulation or
any level-matched replay. Predict that each family has at least one
fixed fingering and tuning with two different sustained registers at
different supplies. A failure in either family refutes that prediction.
No acoustic observation is inferred beyond these numerical models.

* Use the same 2.8 m cylinder and bell constants as XA28. At 48 kHz
  vary lip tuning 50, 95 and 145 Hz, vent shut or half open and supply
  2400, 4600 and 7800 Pa. The vent is the fingering. Score 20 to 450 Hz.
* For the two-mode reed select nominal fundamental 125 or 187.5 Hz to
  represent two effective bore lengths. Use 12 kHz, absolute reed
  frequencies 600, 1000 and 1400 Hz and normalized steady supplies
  .38, .60 and .86. Use drive (22, .4, .01, 0), damping .2, zero
  displacement flow and upper loss .08. Release immediately from rest.
  Score .6 to 3.5 times the fundamental.
* Run one second per setting from independent rest. Freeze the current
  RegisterMeter labels and final peaks for all 36 cases. For sustained
  labels require both last quarters within 40 dB of initial RMS, late
  level change within 3 dB and peak drift within 100 cents. A louder
  third harmonic can mimic a higher note. Also require the shortest
  repeating period (first positive-lag local normalized correlation
  maximum ≥.95 in the frequency band) in **both** late quarters to
  agree within 100 cents of the measured final peak. Reject a branch
  if either window fails. Require ≥700 cents between retained notes in
  a pair. Check with a 120 Hz tone, a 360 Hz tone, a 120 Hz tone with
  twice as strong third harmonic and exponential decay at 10/s. Count
  only the first two controls. No switch counts or retry.
