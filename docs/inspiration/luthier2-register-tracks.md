# Register identity during sustained breath

## Frozen before capture on 3f4f4af

Use the [IR65 geometry and excitation](luthier2-vent-controls.md) and
[Trombolese f57b50f](https://github.com/KallumS/Trombolese/tree/f57b50fae1978e51c3e68b4cbf617171c89c1fdd/src/trombolese)
(GPLv3). This is a numerical model comparison. No measured player,
third-party audio or code imported into Submediant. Calibrate two
termination parameters only, the external pole and reflection magnitude
at DC for this cylinder. Use the declared atmosphere, waveguide section
rounding and vent coordinate, including the allocation of the vent to
the downstream edge of a cell. Freeze every host observation and the
unchanged RegisterResponse results before implementing the new bore.

### XA28

Can a complex frequency response for a vented cylinder reproduce
the discrete waveguide's dispersion, and can a duration check prevent
quiet spectral peaks being identified as sustained registers?

* Send a one Pa incident impulse into a resting, anechoically driven
  guide. Measure the reflected wave immediately before injecting each
  sample at 48 kHz, for 65536 samples. Use shut, 1/8, 1/2 and fully
  open vents, 150 and held 300 Hz dispersion references, 250 Hz loss
  reference. Repeat from rest. Compare the complex return at bins
  55, 124, 223, 410, 1024 and 4096. Require repeat equality, modulus
  error below 1e−5, wrapped phase error below 0.001 rad above 1e−4
  modulus, and a phase shift above 0.01 rad at one or more shared
  resolved bins on changing reference frequency. A zero excess
  propagation delay control must miss by over 0.01 in complex return.
* Reuse all fifteen IR65 breaths. Add 5250, 5750, 6250 and 6750 Pa
  at 40 Hz and 1/8 vent as an unseen sweep. Extend all rows to
  exactly 48000 samples. The first 16384 must preserve every prior
  host frequency. Keep the existing 8192-sample Hann readout for
  the early peak. Compare the last two disjoint quarter seconds,
  removing each mean. Require at least −40 dB in both windows
  relative to the first quarter RMS, change at most ±3 dB between
  them and peak drift within 100 cents for a sustained label. Use
  the same zero-padded FFT and band as IR65. A fall beyond 3 dB
  or either quiet window is decay. Otherwise report unsettled.
  Test labels independently with a 96 Hz tone, exponential decay
  at 4/s, exponential growth at 4/s and a quiet late tone. Require
  all four labels and at least one decay among the 40 Hz crossover
  probes. These are operational labels, not a stability proof.

### RE38 conditional on XA28

Can distributed delay and a calibrated end explain the crossover?
Use a causal time-domain equivalent built from aggregated propagation
kernels. No tuning against breath outcomes. Compare every early peak
with the host within 100 cents and require the exact low/high split
at 60 Hz including a first upper bin at 6500 Pa on the original
grid and the same bracket as the host on the new grid. Both sweeps
must exhibit a crossover. Require identical duration labels on all
19 breaths, with late frequency within 100 cents on every sustained
case. Record changes relative to the original implementation.
Even full agreement on a decaying crossover cannot qualify it as
a sustained register switch. Retain IR65 and any failed criteria.

## XA28 verified on the sectioned cylinder

[The reference ladder](https://github.com/KallumS/Trombolese/blob/f57b50fae1978e51c3e68b4cbf617171c89c1fdd/src/trombolese/waveguide.py#L356-L414)
advances 391 sections with a local wall filter per cell. The model
approximates slowing with a single reference frequency. Matching it
does not establish correct thermoviscous dispersion in a physical tube.

[VentTransfer](../../src/submediant/register_tracks.py) solves the
corresponding frequency-domain network without a section loop. In
one-way sections use a delay of one tick, wall loss and a first-order
lag set by the boundary layer. Let B and D be powers of this response,
131 sections from the player to the vent and 260 from vent to bell.
With R the negative end reflection including fractional end correction,
V the vent transmission and L = D²R, solve the internal reflection
series as H = V/(1−(V−1)L). The return transfer is B²(V−1+VLH) and
the bell pressure transfer BD(1+R)H. Only the bell gain 0.9997247107409202
and pole 0.37 are external fit parameters. Air is at 20 °C. Compare
[all 48 bins](../../tests/fixtures/acceptance/tracks/vent_dispersion.json).

Maximum absolute modulus and phase discrepancies were 1.84e−13 and
7.06e−14 rad or less. Minimum reference amplitude was 0.201. Switching
dispersion frequency moved phase by up to 1.658 rad. Removing extra
propagation delay missed by 0.876 in complex return. The
[duration meter](../../tests/fixtures/acceptance/tracks/breath_persistence.json)
classified all four controls correctly. The quiet tone was 60 dB below
its initial level with zero late slope. The exponential fall was only
26.06 dB down but lost another 8.69 dB between windows.

## RE38 verified for the spectral crossover

GuideBreath computes causal responses by inverting the two transfer
functions and recursively partitioning convolution around the nonlinear
valve. Within each shortest-path interval the input depends only on
prior intervals. Retain the existing outward lip force parameters
and solve the pressure-flow quadratic with a rationalized root.
The [19 breaths](../../tests/fixtures/acceptance/tracks/vent_crossover.json)
all matched early bins and duration labels. All five sustained late
bins matched too. The unchanged model already classified the same
windows correctly but missed four splits and some late frequencies.

| Lip Hz | Vent | Pa | Early host and new Hz | Prior Hz | Late host and new Hz | State |
|---:|---:|---|---|---|---|---|
| 85 | 0, ½, 1 | 1800 | 91.55, 90.82, 92.29 | 90.82, 90.82, 92.29 | — | decay |
| 85 | 0, ½, 1 | 4800 | 93.02, 96.68, 98.14 | 93.02, 93.02, 93.75 | 93.02, 99.61, 100.34 | sustained |
| 85 | 0, ½, 1 | 3300 | 92.29, 93.02, 93.75 | same | —, 92.29, 96.68 | decay, sustained, sustained |
| 40 | ⅛ | 4800, 5000, 5500, 6000 | 40.28 | same | — | decay |
| 40 | ⅛ | 6500, 7000 | 163.33 | 40.28 | — | decay |
| 40 | ⅛ | 5250, 5750 | 40.28 | same | — | decay |
| 40 | ⅛ | 6250, 6750 | 163.33 | 40.28 | — | decay |

The early spectral break lies in (6000, 6500] Pa on the original grid
and (5750, 6250] Pa on the fresh grid. All ten loose-lip breaths fell
at least 159 dB below the first quarter by the final window. Do not
report these as sustained upper notes. The frequency grid spacing
is 0.7324 Hz. Zero padding leaves the observation duration unchanged.
Changing multiple mechanisms together cannot attribute the improvement
solely to dispersion. No production playback settings changed.

## Replay

[Preregistration](https://github.com/rl337/submediant/commit/4a5feb01fb49271ddc72a51ba7467cbaac65bde2)
precedes the [capture and baseline](https://github.com/rl337/submediant/tree/7160a9755911af7fd778563970a7144f1342e187/scripts/tracks).
At that revision run host.py with the pinned upstream src as PYTHONPATH
twice, writing a.npz and b.npz in a fresh directory. Then run control.py
on the directory with src:tests as PYTHONPATH from this repo root.
Use the [IR65 numerical environment](luthier2-vent-controls.md#replay-and-provenance)
and a single BLAS thread. External process arrays matched elementwise.
SHA-256 for each little-endian double array, row-major order:

| Input | SHA-256 |
|---|---|
| keys | `5372ab15fceff3c577f3208552b7da092a74334545894ce3c0bdfffe5d5e6eb4` |
| returns | `ca103d4646254ba708072ffb67a67cae6002ecaf2892cc578b35abee5cc160da` |
| breaths | `7a08d2dbe93734f19fa61ba1d83eb10ff551894a0c6704fd17c2e1ec064ff72c` |
