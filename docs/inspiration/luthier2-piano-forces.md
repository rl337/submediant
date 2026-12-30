# Batch 35 · Piano impact and board forces

## Registration on 61827a2

Keep the [batch 34 comparisons](luthier2-piano-boundaries.md), including
their negative results. These are two independent numerical questions.

### RE63 · Missing inputs to the soundboard

A piano builder needs to know whether adding an action model could explain
the weak transfer of a key-specific board response. Preserve the ten RE55
targets and dry, R01 and direct-only baselines. Reserve keys 52 and 69 at
strikes 44 and 101 before adding any path. Use the same one-second host
settings. Check the ten output hashes and compare tapped and untapped
renders of the four new combinations. Stop on disagreement.

At the pinned Resonant Grand board record the played bridge impulse,
its local velocity and the three front support impulses. Accumulate
bearing exchange separately from the rail reaction, friction and
smoothed keybed contribution. Check that their sum reconstructs the
three front inputs within 1e−5 relative L2. Measure each front transfer
independently with a .001 N s impulse. Require response to a separate
signed excitation to agree within .001 relative L2. Use both groups of
front impulses as a **host-conditioned diagnostic**. Keep the native
bridge force, gain, sympathetic path and delay. Neither host output nor
host bridge force may enter the candidate. Compare bearing alone, rail
alone and both. Predict both together beat direct on every event with
at least 15% shape improvement over dry and no regression against R01.
Report full magnitude as well. No fitting or licensing change.

### RE62 · Point limit

A modeler comparing hammer footprints needs a point comparator that
cannot change with an arbitrary number of retained modes. Reproduce the
192–512 mode controls at 82 and 131 Hz, then compare a lossless fixed-end
traveling wave at .13 of a one-metre string with .008 kg/m linear density.
Use the direct characteristic impedance and signed returns from both ends.
Keep the 40 mm patches at 512 modes with and without memory. Match 5 mJ
signed work within 1 µJ. Require release by 8 ms, mechanical work balance
within 1 µJ and agreement of the point upper fraction within .1% between
384 and 768 kHz and against an independent continuous delay solve.
Retain the 3 dB reduction in modes 17–32, .05 mJ loop increase and 1%
rebound change. Report finite-basis deviations separately. No retuning.

## RE62 · Refuted

The sign survived the change of solver. At 768 kHz the 512-mode point
overestimated the independent upper fraction by 2.82% and 3.92%.
Removing that bias makes the increase with width clearer.

| Hz | kHz | Point upper fraction | 40 mm change (dB) | Point error vs continuous (%) |
|---|---|---|---|---|
| 82 | 384 | 0.012256699 | +4.659 | 0.08197 |
| 82 | 768 | 0.012264074 | +4.656 | 0.02185 |
| 131 | 384 | 0.004898166 | +3.062 | 0.09533 |
| 131 | 768 | 0.004901616 | +3.058 | 0.02495 |

The independent method of steps integrated force to obtain displacement
and reused earlier dense solutions (DOP853 at tolerances 1e−8 and 1e−10).
Root finding on kinetic energy lost at first release set initial speeds
1.39960828 and 1.43245096 m/s. Fourier integration of contact force for
modes 17–32 with squared point participation gave .012266753 and
.004902840 of transferred energy.

With the same 8 g hammer, exponent 2.3 and stiffness 2e9, the injected
MovingPort adds direct mobility once. FixedStringPoint supplies negative
returns from each end and two positive returns per full round trip.
Linear interpolation of past force converged to identical histories in
four or five passes. Integrating force times total velocity gave at most
.174 µJ error against target and .330 µJ against hammer loss. Last
separation was 6.284 ms. Rate changes stayed below .071%.
All 48 earlier controls replayed exactly. Memory added .188 and .262 mJ
of loop work and changed rebound by 7.65% and 4.16%. Retire the 3 dB
prediction. Replay a common force across widths to separate spatial
averaging from the change in the collision itself.

## RE63 · Refuted

Both paths improved on direct in four events. Only two cleared all three
shape gates, neither on the reserved keys. Each entry after R01 gives
normalized shape / full magnitude error in percent. Lower is better.

| Key | Strike | Dry | R01 | Direct | Bearing | Rail | Both |
|---|---|---|---|---|---|---|---|
| 48 | 76 | 44.21 | 35.04 | 16.64 / 27.15 | 17.05 / 27.76 | 16.78 / 28.70 | 17.06 / 30.14 |
| 57 | 76 | 69.56 | 62.01 | 23.12 / 38.61 | 27.80 / 47.94 | 23.25 / 38.95 | 28.02 / 48.98 |
| 63 | 76 | 36.18 | 15.27 | 14.29 / 24.22 | 22.85 / 39.97 | 14.42 / 26.96 | 23.13 / 42.15 |
| 72 | 76 | 24.58 | 63.54 | 24.01 / 33.74 | 30.37 / 42.02 | 24.02 / 33.51 | 30.66 / 42.33 |
| 60 | 32 | 30.08 | 9.10 | 21.67 / 46.80 | 22.58 / 48.05 | 21.67 / 46.69 | 22.58 / 47.95 |
| 60 | 116 | 38.32 | 14.29 | 24.92 / 44.60 | 27.08 / 47.21 | 24.85 / 43.36 | 26.81 / 46.26 |
| 48 | 32 | 37.84 | 35.20 | 11.96 / 31.16 | 10.94 / 29.66 | 11.96 / 31.34 | 10.94 / 29.85 |
| 48 | 116 | 47.04 | 37.63 | 20.84 / 29.99 | 19.52 / 31.51 | 20.91 / 33.16 | 19.60 / 30.53 |
| 72 | 32 | 16.12 | 37.98 | 16.98 / 24.49 | 15.64 / 22.12 | 16.99 / 24.37 | 15.64 / 22.15 |
| 72 | 116 | 30.22 | 72.90 | 26.42 / 38.51 | 38.51 / 52.57 | 26.59 / 36.94 | 38.72 / 53.01 |
| 52 | 44 | 48.25 | 10.17 | 18.04 / 29.13 | 19.63 / 31.54 | 18.06 / 29.16 | 19.67 / 31.65 |
| 52 | 101 | 51.73 | 18.82 | 21.84 / 31.86 | 27.57 / 47.24 | 22.21 / 34.46 | 27.66 / 44.41 |
| 69 | 44 | 36.55 | 21.90 | 29.26 / 41.20 | 26.49 / 36.93 | 29.18 / 41.11 | 26.44 / 36.86 |
| 69 | 101 | 51.18 | 38.82 | 29.42 / 40.92 | 38.73 / 53.01 | 29.70 / 41.07 | 38.79 / 52.86 |

Instrumenting a scratch copy of [Resonant Grand](https://github.com/cyrcule/ResonantGand/blob/1f0ba8f7daed7e1bf708101642479e5c3047859d/src/piano.cpp#L1136-L1196)
preserved all fourteen output hashes. Bridge impulse, local velocity and
both front contributions were nonzero. Bearing exchange across sounding
wires plus action rail reconstructed the front inputs within 7.20e−8
relative L2. Signed calibration errors stayed below 3.63e−6 at the three
seats and 5.45e−6 across ten key ports.

At each seat PortTransfer.radiate received impulses times 48000 as held
forces. Sum paths at 48 kHz, resample by half and apply the original
.44999802748305723 × .36 × level once. Add to unchanged native direct
with sympathy. The host supplied front impulses only. They may be out
of phase with native motion. Test coupled bearing motion before claiming
any predictive benefit from an action model.

## Replay

Use full history at [9d466cd](https://github.com/rl337/submediant/tree/9d466cd/scripts)
with [registration](https://github.com/rl337/submediant/tree/d5004d8),
[point control](https://github.com/rl337/submediant/tree/7ea01c3) and
[direct baseline](https://github.com/rl337/submediant/tree/ead6013).
Restore the batch 33 and 34 files per [RE55 and RE59](luthier2-piano-boundaries.md),
including authorized R01 archive, RE21 captures, pinned REF15 source and
num2 table. Use Linux, GCC 14.2, Python 3.13.18, NumPy 2.5.5 and SciPy 1.18.1.

```sh
export PYTHONPATH=src:tests OPENBLAS_NUM_THREADS=1
d=build/luthier2/batch35
g=build/luthier2/REF15/ResonantGand
mkdir -p "$d/old"
git show 02012a3:scripts/b34_contact.py >"$d/old_contact.py"
python "$d/old_contact.py" build/luthier2/batch33/launch.jsonl build/luthier2/batch34/launch82.jsonl build/luthier2/batch34/launch131.jsonl > "$d/contact"
python scripts/b35_point.py > "$d/ref"
python scripts/b35_wave.py > "$d/wave"
git archive dec7828 src |tar -x -C "$d/old"
git show 02012a3:scripts/b34_ports.py | sed 's/for pitch,velocity in .*/for pitch,velocity in [(52,44),(52,101),(69,44),(69,101)]:/' > "$d/extra.py"
PYTHONPATH="$d/old/src" python "$d/extra.py" "$d" >"$d/new"
g++ -std=c++20 -O2 -pthread -I"$g/src" -Ibuild/luthier2/REF15/num2 scripts/b35_seats.cpp "$g/src/board.cpp" "$g/src/flight.cpp" -o "$d/seats"
"$d/seats" > "$d/seats.f32"
python scripts/b35_taps.py >"$d/raw.sha"
python scripts/b35_paths.py measure > "$d/verify"
PYTHONPATH="$d/old/src" python scripts/b35_paths.py score > "$d/before"
python scripts/b35_paths.py measure --trial > "$d/signals"
PYTHONPATH="$d/old/src" python scripts/b35_paths.py score --trial > "$d/after"
```

SHA-256 of records in capture order

```
9dbc33ccbf2eba5f18974b96c04d094ec513c6989dc98b8d58635e095f3d02f7 contact
ca084c7aae6567fbf435d748ecee2ca5c1555e3b1bb47c7f743d503074146834 ref
6b1fe66eef04c173367c7b6057a9692e8c5f41511615a7a76ceb605b2cbf7adf wave
306d36d8279c4ef86c7435aee10b9881b36e9ccdc160be67e3a262976d897c9c seats.f32
9579d329fa1f36ad07c21ad97f9ecc7f81deedf1d90e5011422efcd22194a1ba new
645e8c2f898afbde6945cd0e55984f765cf3c26625667c9a7a2254c7a29c5934 raw.sha
25e0c7ad708faa28646e836b08a70a47663cd06d4006d87e04b432e41fe62f30 before
6572dda98eca7974b63a6e0550473ba596cbd2696af9fcd67a722a50c3a2eeb0 signals
197c6d85bdb8d00b03dfbe8fb6e786d8047c83e98e9fc76ad87886627a10a30a after
```
