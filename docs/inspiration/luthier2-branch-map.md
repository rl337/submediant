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

## Result

**XA30 refuted across both families** · `taloneth_branch_map`.
[RegisterMeter](../../src/submediant/register_tracks.py) now checks
autocorrelation peaks with overlap-specific normalization in each
demeaned late window. The [36 frozen rows](https://github.com/rl337/submediant/blob/727bbf5/tests/fixtures/branches/baseline.txt)
list tuning, vent or first-mode frequency, supply, label and late peak
in Hz. All labels and bins remained unchanged. All four independent
controls classified as required, including rejection of the dominant
third harmonic. The duration method builds on
[Openhorn's period checks](luthier2-sources.md#openhorn) and the
[Trombolese comparison](luthier2-register-tracks.md).

| Family | Sustained and periodic | Decay | Fixed tuning and fingering groups with two notes |
|---|---:|---:|---:|
| Outward lip | 8/18 | 10 | 0/6 |
| Inward reed | 18/18 | 0 | 2/6 |

At 600 Hz reed tuning and 125 Hz first mode the three pressures
gave 366.94, 122.50 and 123.41 Hz. At 1000 Hz and 187.5 Hz they gave
552.98, 183.84 and 185.30 Hz. In both cases the upper note occurred
at the lowest tested supply. Tuning the lip moved the sustained
pitch, but no fixed lip and vent supported two qualifying registers.
FFT bin spacing was 0.7324 Hz on lips and 0.1832 Hz on reeds. Neither
the integer-lag check nor these short windows prove asymptotic stability.
Independent starts cannot demonstrate a switch within one breath.
The reed pairs are candidate controls for later study after ARCH01.
No modulation or level comparison ran.

Replay `PYTHONPATH=src:tests python -m acceptance run taloneth_branch_map`.
See the [provider checks](../../tests/test_branch_map.py).
