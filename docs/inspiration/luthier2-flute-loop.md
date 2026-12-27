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

## Evidence and limits

* **P85a verified** · `taloneth_flute_period`. Impulse and phase periods
  agreed to within 1.82e-12 frame. Removing a sample corrected the extra
  tap to within 2.85e-14 frame. The blocker shortened corrected periods
  to 79.204944, 99.739976 and 114.344908 frames. With only the jet leg
  they became 92, 113 and 128 frames. With both elements the periods were
  90.951934, 111.428074 and 125.991668. These controls isolate mechanisms
  from the [Faust paths](https://github.com/timowest/flute-lv2/blob/f9c46c8a4a3836cf8377fa95c5ba6ce33e26d7d9/faust/flutelib.dsp#L59-L97)
  under unqualified reuse terms. Brochec shares a literature trail.
* **IR66 verified** · `taloneth_flute_distance`. Largest relative row
  error below 2.1e-16. Reusing 20 on 31 missed by 9.279%. The direct taps
  in the [notebook](https://github.com/nbrochec/flute-physical-modelling/blob/d0fbe3c1f94357483367db5eca5dc0fa8d461049/python/main_valimaki93.ipynb)
  coincide. Outgoing lines pass through until the frame index strictly
  exceeds their lengths. Retain that startup convention. MIT subset only,
  excluding third-party files. No positional tone-hole claim.
* **IR67 verified** · `taloneth_flute_bypass`. Largest relative row error
  below 5.1e-14. Reusing .4 on .31 missed by 19.891%. The random sign
  in the [processor](https://github.com/mariusono/Flute_DigitalWaveguide/blob/5818e83915a22215bbff7f0884866c8efc2317a9/Source/flute.cpp#L204-L266)
  shadows the outer variable, leaving positive breath. The native model
  uses a transposed biquad with time-varying reads and external controls.
  No GUI, framework or full application parity. GPLv3 project.

## Replay

Run `PYTHONPATH=src:tests python -m unittest test_flute_loop` to verify
the injected providers, frozen controls and substitutions. For independent
capture, place the [archived hosts](https://github.com/rl337/submediant/tree/1f349b1e7d2b26de967585d672f7aa3052a3e67b/scripts/fluteloops)
in a private scratch directory with the pinned notebook and both
DigitalWaveguide files from Source. Review the notebook before execution.
Run `python capture.py` on Linux with NumPy, Python 3.13 and GCC 14.2.
The host executes the notebook cells for parameters, noise, holes and
synthesis only. It sets the jet delay and voice gain before synthesis.
The C++ host substitutes one constructor gain literal in a local copy
and supplies minimal empty graphical types without JUCE. Each fresh
pair matched exactly. No host audio, third-party implementation or preset
is shipped. Clocks and drive are synthetic. Hashes below are SHA-256.

| File | Digest |
|---|---|
| main_valimaki93.ipynb | `d9ff0b6fae9ef05a3921c7e87e7b4aedc7f288656905f081da5aa3a7b5d718e4` |
| flute.cpp | `27efe1862a8b91832eebcfc11b507a2b644b80bfff0d4a23aa6a332bc1fc0b4d` |
| flute.h | `9ab24017894270f1e276f77d36f9c0f09d2647509e456af8ed8953e720a4fbf3` |
| flutelib.dsp reviewed only | `27612259c2f22db29450c5d75123fe9d0c812d5a62e8af3b9faa1d3bb56d9ffe` |
| windows.json | `dd5c657c9ef9c0a706f6ea9699e3c194695f336fcbcd67b4043cb4aa702de143` |
