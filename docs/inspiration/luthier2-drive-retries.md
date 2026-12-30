# Batch 33 · What changes when a component is measured separately?

## Registration at `98f2b5b`

Compare paired rows with the same host and fresh state, starting with the
unchanged implementation. Reject each hypothesis on any missed threshold.
If a control or comparator fails, leave that question open. No fitting,
replacement of a counterexample, acoustic calibration or default adoption.

### RE51 · Sustained brass notes

Keep the [XA30 grid, clocks, four controls and all gates](luthier2-branch-map.md).
Predict at least one pair in each family, with the unchanged reed as a
positive control. Replace the lip's passive load only. Model the same 2.8 m
path and vent positions rounded to integer cells, a 1.5× radius expansion
immediately after the junction, .04 Np/m one-way attenuation and a −.98
distal pressure reflection. Retain the vent's discrete shunt and use
terminal pressure as the output. This stepped test tube is synthetic.

Before connecting the lip, require a passive return (modulus ≤1), agreement
of both complex transfers to 1e−9 absolute against an independent pressure
and volume-flow chain, and two or more normalized input impedance maxima
above twice the characteristic impedance and at least 700 cents apart per
vent. Use 20–450 Hz in .1 Hz steps. This test qualifies the numerical load
only. Require 700 cents between periodic notes at fixed lip tuning and
vent before any breath modulation.

### RE37 · A colored hybrid

Predict that the [XA27](luthier2-brass-color.md) bell shelf followed by the
isolated low-pass diode, replacing final saturation on the otherwise identical
hybrid return, passes every [IR59](luthier2-brass-starts.md) attack gate.
Keep the source fixed, flare .56, 3800 Hz and Q .65 + 11.5 × .26².
Add .35 and .65 to .2, .8 and reserved .5 on the original double-run host.
Also measure the shelf alone without the diode. Require onset error ≤10 ms,
absolute high fraction error ≤.05 and original register checks on every row.

### RE47 · Isolated release events

Keep [XS04](luthier2-string-release.md) at 96 and 144 ticks and add
120 and 168 ticks at 1.15 and 1.45 N following the same linear schedule.
Include both [XS22](luthier2-string-ports.md) measured release times
at their recorded wood and nail offsets with prescribed 1 and 1.3 N pulls.
Predict every individual board and nail change exceeds .1 Hz at all six
settings using the first measured PMS receiver kernel, which accepts the
summed drive. Hold position-weighted input at zero. Feed the same prescribed
force numbers into the digital channel without physical gain claims.
Compare all four combinations over 960 frames including DC with independent
direct convolution within .01 Hz. Require signed input impulse within 1e−10
N s. The original single-mode control measures velocity. The measured digital
output is in internal units. Compare discrimination within each receiver.

## RE51 refuted for the stepped load

The candidate uses pressure scattering at the step and an injected
[VentTransfer](../../src/submediant/register_tracks.py) substitute.
An independent chain propagated terminal pressure and volume flow backward
across two uniform sections with the same discrete shunt. At 48 kHz the
step follows cell 131, counting from one. The impedance scan found the
following maxima in Hz.

| Vent | Peaks above 2× entrance impedance | Maximum return magnitude | Largest complex error ≤ |
|---|---|---:|---:|
| Closed | 36.8, 91.9, 147.5, 221.1, 275.8, 331.8, 405.3 | .861 | 1.06e−13 |
| Half | 79.3, 92.2, 245.8, 275.9, 348.1, 421.1 | .928 | 1.58e−13 |

Thirteen of 18 lip rows changed final bin or label. Both loads retained
the same eight periodic lip starts. These are the final peaks at 2400,
4600 and 7800 Pa respectively, in Hz at .7324 Hz bin spacing. D means
decay and U means unsettled.

| Lip Hz | Vent | Cylinder | Stepped |
|---:|---|---|---|
| 50 | Closed | D D D | D D D |
| 50 | Half | D D D | D D D |
| 95 | Closed | 98.14 101.07 103.27 | 103.27 105.47 107.67 |
| 95 | Half | 103.27 106.93 109.13 | 104.74 108.40 109.86 |
| 145 | Closed | D 158.94 161.13 | U 156.74 158.20 |
| 145 | Half | D D D | D D D |

The largest qualifying spread on the stepped load was 82.74 cents.
Neither load passed in any of six lip groups. The four tone controls
passed and all 18 reed rows stayed periodic with the same two qualifying
pairs in six groups. Multiple impedance peaks alone did not establish
distinct driven notes. This leaves RE40 without a qualified brass pair.
A separate study could test continuation from two different initial
states, still requiring periodic steady notes before modulation.

## RE37 refuted for fixed diode settings

Use the unchanged [hybrid](../../src/submediant/brass_attack.py) with
zero drive and invert its final tanh. Reapplying the original drive
reconstructed every reference hybrid output within 1e−12 absolute.
This holds excitation fixed when changing the final filter. The table
gives signed local minus external high power fraction and onset errors.
The shelf column is the drive-independent intermediate measurement.

| Drive | Brazz high | Original error | Shelf error | Shelf + diode error | Onset Δ ms original / shelf / both |
|---:|---:|---:|---:|---:|---|
| .2 | .082892 | −.053354 | −.014111 | −.054672 | −1 / −1 / −1 |
| .8 | .082730 | −.054762 | −.013949 | −.061085 | +1 / +1 / 0 |
| .5 held | .079905 | −.051281 | −.011124 | −.056438 | −1 / −1 / −1 |
| .35 new | .080155 | −.051112 | −.011374 | −.055034 | −1 / −1 / −1 |
| .65 new | .081051 | −.052781 | −.012270 | −.058653 | +1 / +1 / 0 |

All five early labels agreed and both register checks passed in each
comparison. The shelf improved brightness in isolation but cannot respond
to drive. Adding the fixed low-pass diode missed all five brightness
limits and increased every error magnitude. A further test needs the
[blockwise cutoff](https://github.com/GreasyCratez/Brazz/blob/5c122f1f166f64498f68c04e12d691ee62b506aa/src/br_engine.h#L559-L564)
and synchronized pre-diode taps to distinguish source and control errors.

## RE47 verified for discrimination in the simulated receiver

Use the [XS22](luthier2-string-ports.md) 16-mode left output including
direct high-pass feedthrough. Both measured event pairs coincided at
their scheduled separations, 240 and 324 frames from note start.
The first four pulls use synthetic coincident release. Each row shows
centroid shifts from that receiver's own unmodified pull, in Hz.

| Ticks | Original board / nail | PMS initial | PMS board | PMS nail | PMS both |
|---:|---|---:|---:|---:|---:|
| 96 | −.0169 / +.1592 | 276.894 | +19.074 | +46.522 | +48.442 |
| 144 held | +.1197 / +.0409 | 206.688 | +19.706 | +25.652 | +35.543 |
| 120 | −.3379 / +.2499 | 240.426 | +21.094 | +32.004 | +40.698 |
| 168 | +.6809 / −.2630 | 167.117 | +13.205 | +21.494 | +26.411 |
| 240 | +.4514 / −.6056 | 113.637 | +20.241 | +52.382 | +55.122 |
| 324 | +6.9821 / −.7023 | 97.818 | +10.057 | +28.004 | +28.906 |

Signed changes remained −.10, +.04 and −.06 mN s within 1e−16 N s.
The 24 original rows agreed with analytic convolution within 1.48e−12 Hz.
All 24 new rows agreed with direct kernel convolution within 1.14e−13 Hz.
Both original misses cleared .1 Hz on the digital receiver. The result
is sensitive to observation point. A separate exploratory check using
only the position-weighted input, which lacks direct feedthrough,
gave minimum absolute board and nail shifts of 2.792 and 4.225 Hz.
This changes the modal mixture too. No real force, nail separation,
direction of an acoustic shift or attribution to mode count follows.

## Replay

Registration and unchanged measurement were frozen at `6576e11`.
Use the replay revision linked from the batch 33 schedule, Linux x86-64,
GCC 14.2 and the project Python 3.13.18 environment. Follow the original
[Brazz host instructions](luthier2-brass-starts.md#replay) for the
[MIT source](brazz-license.txt), including the minimal parameter header.
Verify `br_engine.h` SHA-256
`dbb51dfe1b329230ede3dbba39dfe8d01c8115669ec5fdf7977058509307b316`.
The first three rows of the new capture matched the previous raw file
byte for byte. All five rows together hash to
`1977b97e309569b35b74754acb1ba83c9f05a4b9b3b17a5cea5c9b40e70e2270`.
The pinned [PMS taps](luthier2-string-ports.md#replay) retain their original
hash check, MIT or Apache 2.0 provenance and internal units.

```sh
d=build/luthier2/drive33
mkdir -p "$d"
git show 5a44237:scripts/starts/brazz.cpp | sed 's/0.5f}/0.5f, 0.35f, 0.65f}/' > "$d/host.cpp"
g++ -std=c++17 -O2 -ffp-contract=off -Ibuild/luthier2/starts/brazz "$d/host.cpp" -o "$d/host"
"$d/host" > "$d/a"
"$d/host" > "$d/b"
cmp "$d/a" "$d/b"
export OPENBLAS_NUM_THREADS=1 PYTHONPATH=src:tests
python scripts/b33_drive.py baseline > "$d/base"
python scripts/b33_drive.py candidate > "$d/out"
python scripts/b33_drive.py explore > "$d/explore"
python -m unittest test_branch_map test_register_tracks test_brass_color test_brass_attack test_string_release test_string_ports
```

On this machine the baseline stream had SHA-256
`37d7b7d837946765149e987ef48817a220c284db21bbd98273cb70ed9abdeacd`
and the paired candidate stream
`1e5d7bc93fcee935c01c65cb0d8201966f824909e57641a513cb5ea3b0aeabf0`.
The driver records individual measurements and preserves the previous
verdicts. All interventions use isolated providers. Playback stays unchanged.
