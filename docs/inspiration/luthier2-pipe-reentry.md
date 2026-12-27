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

## Results

**IR43 verified** · `taloneth_reed_reentry`. [ReedRail](../../src/submediant/pipe_reentry.py)
uses two traveling waves with fractional reads and a nonlinear reed.
The injected Rearticulation policy uses motion as well as breath before
restarting the output fade. Worst absolute control error was below
3.42e−7. Independent substitutions that always restart or ignore the
idle transition fail. The motion column is the upstream tracked level
immediately before the returning gate. The comparison is against the
direct engine, not measured pressure in pascals.

| Gap (frames) | Motion | First gain | Worst relative window error | Fresh voice error |
|---|---:|---:|---:|---:|
| 48 | .36959 | .98644 | .0000174 | .85082 |
| 379 | .31601 | .99640 | .0000751 | .59037 |
| 400 | 0 | .00400 | .0000288 | .51821 |
| 367 reserved | .31966 | .99622 | .0000193 | .56202 |

The 379-frame gap left just .11719 breath units, beneath the .5 threshold.
Motion protected startup gain. At 400 frames the kernel had returned early
during idle and reset its motion meter while leaving samples in the rails.
Restarting the fade still differed from deleting the pipe. This study
does not cover voice allocation, the plugin's outer sleep handling,
jet morph, register changes, input noise or new fingerings.

## Provenance and replay

The [pinned Duddex port](https://github.com/duddex/aulos/tree/2423fea3e269c4934ce27e0d11bfc48d16fb4638)
is AGPLv3. The [DSP notice](https://github.com/duddex/aulos/blob/2423fea3e269c4934ce27e0d11bfc48d16fb4638/licenses/Aulos-CVfunk-MIT.txt)
identifies the engine separately as MIT, copyright 2024 Cody Geary / CV funk.
Its notice is preserved in the native module. Only the three DSP files
enter the reference build. No JUCE or plugin files are needed.

| DSP file | SHA-256 |
|---|---|
| AulosEngine.cpp | `90f2e390175e76747a0ed55c854c21da7562107dcbc956fff18fc246a009a178` |
| AulosEngine.h | `10089c9207d25f0b83aa1689a54f779113fee03b90b47dcebc1517a7ad17716c` |
| AulosDSP.h | `59c31c1c4ad084530c94d3e9422d48ccced99c0aaf1cb1d23fa34e24be36c909` |

Use the [archived host and measurement](https://github.com/rl337/submediant/tree/2f81b71e61d3a1af846c1ab6cdb18d0ddefb6f7a/scripts/reentry)
in a private directory alongside the three unchanged files. GCC 14.2 on
Linux allows access to processVoice without modifying the source.
Both fresh processes were identical for each gap. Their hashes are in
the [fixture](../../tests/fixtures/reentry/reed_windows.json), SHA-256
`7f3e89a5420c35c9785ec70846eda908d465cee58f1a58e5cccec39038e62d8d`.

```sh
g++ -std=c++17 -O2 -ffp-contract=off -fno-access-control voice.cc AulosEngine.cpp -o voice
python observe.py > reed_windows.json
```

Replay the installed controls from the repository with
`PYTHONPATH=src:tests python -m unittest test_pipe_reentry`.
