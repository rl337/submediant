# Batch 34 · Piano bridge, receiver and hammer limits

## Registration at 391d71b

Keep the [batch 33 cases and gates](luthier2-piano-retries.md) and one
BLAS thread. Measure the unchanged comparators first. No tuning or promotion.

* RE59. Test whether the failed width prediction survives a better resolved
  contact. Reproduce 192 modes then use 256, 384 and 512 at 82 and 131 Hz
  with independent DOP853 launches and 128-node spatial integration.
  Require less than .1% relative change in the modes 17–32 energy fraction
  at both last steps, including point loading. Keep 384 and 768 kHz checks,
  work within 1 µJ of 5 mJ, separation by 8 ms, independent errors within
  .2 dB, .02 mJ and .01 m/s. Require a 3 dB drop at 40 mm, memory increase
  of .05 mJ and rebound change over 1%. Bound claims to the measured grids.
* RE57. Replace isolated residue ranking with greedy deletion minimizing
  complex response loss including modal cross terms. At each of three
  deletions compare all remaining choices on every fourth frequency of
  the original integer grid, always relative to the full system at that
  pin count. Keep ten modes and linear 64 and nine pins. Score the whole
  grid and report the interleaved unused bins separately. Reserve receiver
  positions .46 and .84 alongside .91, .58 and .79 in all three registers.
  Require improvement against both previous selectors at 64 pins and both
  original pruning-dominates-thinning inequalities on every full sweep.
* RE55. Replace the native direct board response with the corresponding
  Resonant Grand bridge-to-left transfer. Capture local velocity, impulse,
  pressure and microphone simultaneously on the five relevant keys. Verify
  reproducible captures and compare convolution to direct independent
  prescribed drive on each key within 0.1% relative L2. Keep native string
  forces, global gain and sympathetic path fixed. No fitting or alignment
  to attacks. Repeat six original events and the four disjoint combinations.
  Require at least 15% shape error reduction over dry and no regression
  against R01 per event. Report magnitude separately. No inference about
  a complete bidirectionally coupled piano.

## RE57 · Deleting modes by complex response

**Refuted.** A piano builder trying to shorten a preview needs to know
whether to spend the budget on bridge sampling or body modes. All 15
sweeps lost more accuracy by thinning pins than by removing modes. This
held again on the bins excluded during selection. Preserve the earlier
negative results for [P02b](luthier2-ports.md) and [RE34](luthier2-piano-retries.md).

For each assembly use the mass-normalized eigenvectors of the full
system. Project mass, stiffness, damping and applied forces together.
At each deletion solve the full complex reduced systems for every possible
one-mode removal, including off-diagonal damping. Combine the two driven
ports with their original quarter-cycle offset before evaluating the
receiver pair. Minimize the norm of the **sum** of their complex modal
contributions relative to the full response, measured as a vector error
over frequencies and both receiver axes. No fitting to the unused bins.

All entries are percentages of the dense response norm on the indicated
grid. Round and rank are the old 64-pin selectors. Trial uses greedy
deletion at 64 pins. Thin keeps all modes and nine pins. Both uses greedy
deletion and nine pins. Δ is the penalty of pruning at nine pins minus
the penalty of thinning after pruning, in percentage points. The last
column scores the 64-pin trial on excluded bins. Positions .46 and .84
were reserved before selection.

| First Hz | Position | Round | Rank | Trial | Thin | Both | Δ | Unused |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 82 | 0.91 | 0.6490 | 0.8275 | 0.6490 | 10.5603 | 10.4846 | -9.9166 | 0.6060 |
| 82 | 0.58 | 2.4795 | 1.2263 | 1.2263 | 13.0970 | 13.0803 | -11.8761 | 1.1724 |
| 82 | 0.79 | 0.9243 | 2.9324 | 0.9243 | 10.8615 | 10.7844 | -9.9370 | 0.8787 |
| 82 | 0.46 | 2.9638 | 3.0825 | 2.3307 | 14.4046 | 14.8550 | -12.2338 | 2.2961 |
| 82 | 0.84 | 0.7795 | 0.9337 | 0.7795 | 10.5980 | 10.5202 | -9.8192 | 0.7382 |
| 330 | 0.91 | 4.8371 | 0.9096 | 0.9096 | 8.9693 | 9.0572 | -8.1805 | 0.9432 |
| 330 | 0.58 | 1.7392 | 0.6204 | 0.5692 | 14.4034 | 14.4321 | -13.8835 | 0.6096 |
| 330 | 0.79 | 3.4471 | 0.5189 | 0.5189 | 17.2002 | 17.2395 | -16.7092 | 0.5423 |
| 330 | 0.46 | 1.7980 | 0.4223 | 0.4223 | 7.0651 | 7.0954 | -6.7653 | 0.4393 |
| 330 | 0.84 | 4.1976 | 0.6365 | 0.6365 | 13.4402 | 13.4814 | -12.8857 | 0.6616 |
| 1320 | 0.91 | 3.9745 | 0.3141 | 0.3141 | 15.5068 | 15.5073 | -15.1952 | 0.3680 |
| 1320 | 0.58 | 1.5513 | 0.2873 | 0.2816 | 21.0245 | 21.0282 | -20.8091 | 0.3241 |
| 1320 | 0.79 | 3.0040 | 0.3228 | 0.3228 | 32.6586 | 32.6603 | -32.3518 | 0.3709 |
| 1320 | 0.46 | 1.2430 | 0.1270 | 0.1270 | 6.6847 | 6.6868 | -6.6044 | 0.1469 |
| 1320 | 0.84 | 3.3592 | 0.3520 | 0.3520 | 24.3691 | 24.3691 | -24.0611 | 0.4054 |

Counting differences below 1e−12 relative as numerical ties, greedy
improved over round robin on 12 rows and over ranking on six. Only three
rows improved over both. Even without a tie tolerance the pin inequalities
failed on all rows. Retire this particular ordering prediction for this
board and budget. A different physical receiver would require its own
independent baseline.

## RE59 · Contact convergence

**Refuted on the finite bases.** A player can change both the area of
contact and the felt response. The matched-work control lets a builder
distinguish those effects from a louder strike. Each launch was determined
independently by solving for 5 mJ in the modes. The exact free rotations
and split force steps in [PatchImpact](../../src/submediant/felt_contact.py)
were compared with continuous DOP853, independently integrated spatial
weights and the first descending separation crossing.

The 192-mode rows reproduced the previous measurements byte for byte.
Across 48 releases the maximum work error was .794 µJ and the latest
separation was 6.915 ms. The largest errors against the reference were
.0171 dB in upper energy fraction, .000057 mJ in loop area and .000111 m/s
in velocity. Numerical agreement at fixed truncation does not establish
convergence with increasing mode count.

At 768 kHz each row below compares a point with a 40 mm uniform patch,
then adds memory at the same width. The change columns compare the upper
energy fraction to the preceding mode count, in absolute relative percent.

| Hz | Modes | Width dB | Added loop mJ | Rebound change % | Point change % | Broad change % | Memory change % |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 82 | 192 | +4.347 | .188 | 7.65 | — | — | — |
| 82 | 256 | +4.420 | .188 | 7.65 | 1.663 | .00693 | .00031 |
| 82 | 384 | +4.496 | .188 | 7.65 | 1.751 | .00516 | .00025 |
| 82 | 512 | +4.535 | .188 | 7.65 | .888 | .00098 | .00005 |
| 131 | 192 | +2.617 | .262 | 4.16 | — | — | — |
| 131 | 256 | +2.726 | .262 | 4.16 | 2.479 | .00657 | .00626 |
| 131 | 384 | +2.836 | .262 | 4.16 | 2.503 | .00488 | .00465 |
| 131 | 512 | +2.890 | .262 | 4.16 | 1.230 | .00092 | .00088 |

At 384 kHz the last point changes were .867% and 1.157%. Both rates miss
the .1% limit, while both finite patches pass. The width effect has the
opposite sign to the prediction at every truncation. Memory passes both
gates. A point excites arbitrarily high modes without the spatial averaging
of the finite contact. Check an independent traveling-wave solution for
the point limit before inferring the continuum sign.

## RE55 · Matching the driven port

The [previous microphone test](luthier2-piano-retries.md) showed that the
neutral microphone adds no coloration. A piano builder still needs to know
whether the different response of the board under each key explains the
remaining error. Apply a prescribed signed endpoint force to the matching
bridge position. Keep the native wire motion and sympathetic output. A
single force path cannot reproduce a separate front bearing, rail knock,
all other excited bridge pins or feedback from a different board.

Use the [MIT Resonant Grand board](https://github.com/cyrcule/ResonantGand/blob/1f0ba8f7daed7e1bf708101642479e5c3047859d/src/board.cpp#L150-L189)
at 48 kHz, full pins, near pair, .20 body microphone, neutral treble and
no room. Use the same flush-to-zero setting as the x86-64 piano renderer.
Discard the incomplete setup capture that preceded matching this setting.
From rest measure a .001 N s impulse at frame zero. In a fresh instance
apply +.0003, −.0007 and +.0002 N s at frames 31, 241 and 1200. Record
48,000 simultaneous samples of drive, local velocity, left pressure and
microphone output. The two complete captures matched byte for byte.
Raw and neutral microphone pressures agreed exactly. The worst relative
L2 errors over five keys were 5.45e−6 for pressure from impulse convolution
and 1.79e−6 for velocity from shifted copies.

A native 24 kHz frame spans two equal force samples at 48 kHz. The
[injected transfer](../../src/submediant/piano_ports.py) integrates each
held force over one frame and scales the calibrated pressure by the
signed impulse. The direct path carries the same authored gain throughout.
Use polyphase downsampling by two, then mix in the original sympathetic
path and level before the frozen one-second RE21 normalization. The
[unit control](../../tests/fixtures/acceptance/pianoports/bridge_pressure.json)
checks delay, negative polarity, sample duration and tail support
independently of the external host.

**Refuted on the ten frozen strikes.** Five passed both limits. MIDI 48
improved across all three velocities. MIDI 72 failed the required 15%
improvement at every velocity and worsened at 32. Both MIDI 60 events
improved against dry but lost to the existing R01 profile. This evidence
supports measuring the receiver by key. It cannot justify replacing the
current board for every key.

Errors are percentages. Δ is candidate minus dry shape error in percentage
points. The final four combinations were excluded from the earlier R01
fit. All ten targets and both comparator scores reproduced their pins.

| MIDI | Strike | Dry | R01 | Candidate | Δ | Full magnitude | Both limits |
|---:|---:|---:|---:|---:|---:|---:|---|
| 48 | 76 | 44.213 | 35.043 | 16.635 | -27.578 | 27.146 | Pass |
| 57 | 76 | 69.555 | 62.008 | 23.118 | -46.437 | 38.614 | Pass |
| 63 | 76 | 36.180 | 15.269 | 14.290 | -21.890 | 24.224 | Pass |
| 72 | 76 | 24.580 | 63.544 | 24.012 | -0.568 | 33.744 | Fail |
| 60 | 32 | 30.083 | 9.100 | 21.673 | -8.410 | 46.796 | Fail |
| 60 | 116 | 38.318 | 14.289 | 24.925 | -13.394 | 44.595 | Fail |
| 48 | 32 | 37.841 | 35.196 | 11.961 | -25.880 | 31.162 | Pass |
| 48 | 116 | 47.042 | 37.630 | 20.842 | -26.200 | 29.991 | Pass |
| 72 | 32 | 16.120 | 37.982 | 16.983 | 0.863 | 24.494 | Fail |
| 72 | 116 | 30.217 | 72.904 | 26.421 | -3.796 | 38.507 | Fail |

## Replay

Use the [registered design](https://github.com/rl337/submediant/tree/15e98cd),
[original selectors](https://github.com/rl337/submediant/tree/31b36e8/scripts)
and the [paired checkout](https://github.com/rl337/submediant/tree/02012a3/scripts).
All commands below run in the latter on Linux x86-64, Python 3.13.18,
NumPy 2.5.5, SciPy 1.18.1 and GCC 14.2. The historical RE21 meter runs
in its own process with its original source on the import path. RE55 needs
the authorized [R01 archive and RE21 host](luthier2-smooth-transfer.md#replay).
Set GRAND to the pinned Resonant Grand checkout and TABLE to the directory
containing its [qualified two-thread table](luthier2-archive.md#piano-build-control).
The other two comparisons use local numerical controls only.

```sh
export PYTHONPATH=src:tests OPENBLAS_NUM_THREADS=1
d=build/luthier2/batch34
mkdir -p "$d/old"
python scripts/b34_modes.py round rank > "$d/bases"
python scripts/b34_modes.py greedy > "$d/greedy"
git show 691681d:scripts/b33_felt.py > "$d/original.py"
python "$d/original.py" > "$d/original.jsonl"
for hz in 82 131
do
  python scripts/b34_launch.py "$hz" > "$d/launch$hz.jsonl"
done
python scripts/b34_contact.py "$d/original.jsonl" "$d/launch82.jsonl" "$d/launch131.jsonl" > "$d/contact"

git archive dec7828 src | tar -x -C "$d/old"
PYTHONPATH="$d/old/src" python scripts/b34_ports.py "$d" > "$d/ports"
test "$(git -C "$GRAND" rev-parse HEAD)" = 1f0ba8f7daed7e1bf708101642479e5c3047859d
echo "33ad70bf067d07240dc4f6c95b2ce9f4e33397b9d9668610b1151c35d99641cb  $TABLE/instrument.inc" | sha256sum -c -
g++ -std=c++20 -O2 -pthread -I"$GRAND/src" -I"$TABLE" scripts/b34_board.cpp "$GRAND/src/board.cpp" "$GRAND/src/flight.cpp" -o "$d/board"
"$d/board" > "$d/first.f32"
"$d/board" > "$d/second.f32"
python scripts/b34_response.py "$d" predict > "$d/calibration"
PYTHONPATH="$d/old/src" python scripts/b34_response.py "$d" score > "$d/scores"
```

Local SHA-256 values for the numerical controls and measured comparisons
follow. Compare values on other platforms. The old and new responses have
different scopes. No recording or host implementation is redistributed.

| Output | SHA-256 |
|---|---|
| bases | `9269817e839bbbc1ada26d1a243a733bc68ad44b63d6892fd8dde27d90d7ec45` |
| greedy | `0459d8add92dbc2155b064792d2353cd9af67faf8b36e1563be73ed56abd9e23` |
| launch82.jsonl | `aacfb64350003f136c8b0f2d5b7857128e686465c9518708a0577bd6697b33a5` |
| launch131.jsonl | `b1fc22d23d6d3b5a798097789b4a92e973778e3b48006990d806314689b2112e` |
| contact | `9dbc33ccbf2eba5f18974b96c04d094ec513c6989dc98b8d58635e095f3d02f7` |
| first.f32 | `5f37677362ce775a4472f2971c4911ad43794a49299f216510e8b58efdf55188` |
| ports | `7829348ae3b6bbdea05ea6de5e065ffe99c3bcba3588ff693d4fceebbe70aa4e` |
| calibration | `1d1d24389b8188523ca23291cb03fc96afe3e5fb90a7421f9f68c7003963f7e6` |
| scores | `0452f28ec7cf585ccf88e10b1d1ea94a8469163202c77f080cf8e1cc9aaed40d` |
