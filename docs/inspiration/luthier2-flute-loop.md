# Flute loop clocks and attack observations

## Registration

Start from d70351d. Keep pitch attribution separate from agreement with
an engine. Use double precision and no resampling, alignment, fitting or
gain normalization. Require each bound for its own verdict.

* P85a. [flute-lv2](luthier2-sources.md#flute-lv2) suggests subtracting
  one sample from the lower path. Test a reduced loop with two linear
  half delays and a one-frame feedback tap. For periods 80, 101 and 116
  frames at 44100 Hz require the compensated period within 1e-7 frame of
  nominal and the raw period within 1e-7 frame of nominal plus one.
  Add the blocker (zero at unity and pole .995) and a 12-frame jet leg
  separately and together on a serial test route. Require the blocker
  to shorten phase period by over .1 frame and the jet alone to lengthen
  it by 12 within 1e-7. Require all periods within 1e-6 of an independent
  impulse-response phase crossing. No Faust execution or claim of complete
  parallel-loop tuning.
* IR66. [Brochec](luthier2-sources.md#flute-physical-modelling) Python
  notebook at d0fbe3c1f943. Compare raw output for an 80-frame tube and
  jet delays 20 and reserved 31 at 44100 Hz. Use RandomState seed 13 and
  voiced gain .5. In preliminary host qualification the published unity
  gain overflowed for seed 26 at 20 and 27. Both were finite at .5 and
  27 is excluded from validation. Keep any nonfinite outcome on the new
  cases as a failure. No claim of unity gain stability.
* IR67. [Digital Waveguide](luthier2-sources.md#flute_digitalwaveguide)
  at 5818e83915a2. Use its process and state update with fresh 440 Hz
  instances at 44100 Hz. Hold pre-jet return at .4. Vary bypass from
  .4 to .23. These are development observations from host qualification.
  Add an unseen .31 bypass for validation.

For both direct studies freeze two matching host runs per setting.
Measure 4096 frames in sixteen contiguous 256-frame rectangular windows.
Each row contains RMS plus real and imaginary components at DFT bins
1, 3 and 7 divided by 256. Require maximum relative row error under
1e-5 per run and reuse of baseline on the reserve to miss the whole
table by over 1% in relative Frobenius norm. Keep the same measurement
for the .23 development variation. Only upstream summaries are tracked.
