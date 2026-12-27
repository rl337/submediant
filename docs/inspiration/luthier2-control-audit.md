# Batch 31 · Playback, listening and mechanical work

## Registration at 441a7f0

No earlier failures, physical calibration or performer claims are under
test. Preserve the distinction between numerical checks and observation.

### CORE12 · Session isolation

Exercise the eight paths from the [studio study](luthier2-playback-fidelity.md)
with the first control setting of each, including the budget guitar and
cello body. Freeze unmodified 4800-frame session WAV hashes, including
complete tails, before varying execution. Require identical nonzero PCM16
in a fresh default session, disk-backed sessions with injected blocks of
509 and 1021 frames and another fresh default session. Observe actual
executor selection and block capacity. Test a deliberately ignored block
substitution. Keep a new adoption open until its own control is exercised.

### CORE14 · Hammer discrimination

Use both CORE03 filters on the same 55 Hz contact at factors 2, 4, 8
and 16. Keep all 359 force bins in each 440 Hz modal simulation. The two
delays are equal at eight output frames, so relative compensation is zero.
Compare the same 2400 frames at 24 kHz. Freeze unadjusted differences.
Match RMS within 0.001 dB after float32 conversion using common headroom
at .5 peak. Reject identical, clipped or truncated pairs.

One listener, one uninterrupted run, 16 independently randomized ABX
trials per factor interleaved in random order. Randomize which filter is
A independently of whether X repeats A or B. No feedback before completion.
Require 13 or more correct in a condition for detection. Under independent
chance guessing the one-sided probability is 697/65536 per condition,
so the family error across four conditions is at most .04255. No result
from a partial session or automated test. A miss does not prove inaudibility.
No listener data leave the device automatically.

### XK33 · Direction of mechanical work

Before admitting measured forces, test whether an observer can distinguish
delivered and returned work even when net transfer cancels. Use positive
power into the object, SI units and synchronous, equally spaced instantaneous
samples on two independent ports. Integrate piecewise linear power between
timestamps. At 1 kHz take a 2 N force over velocities [1, −1, 0] m/s and
a 3 N force over [0, 1, −2] m/s. Splitting the triangles at zero gives
(delivered, returned, net) in mJ of (.5, 1.5, −1) and (2, 2, 0).
Repeat at half the sample interval with velocities scaled by two.
Require all three components within 1e−12 J at each port. A net-only
observer loses at least .5 mJ of positive work on both ports. This does
not qualify a cross-stick or brush recording. Leave RE49 untouched.

## Frozen comparison

Linux, Python 3.13.18, one BLAS thread. First four lines give factor,
relative motion difference in dB and relative level in dB before matching.
The remaining lines identify the [studio inputs](../../tests/fixtures/acceptance/fidelity),
tail-inclusive frame count and SHA-256 of the original WAV. For cross-host
checks compare each render with a local unmodified baseline.

```text
2 -76.46343375810194 -0.0006341072393703544
4 -89.82908544098825 0.0001339709356173058
8 -73.45953740184814 0.0008875657505042736
16 -71.8890665114259 0.0010620077666368508
cedar_latency 64927 910b5d765449830ec8c1153d599d72d13b1a0cf15583d7bbe4098b6edc666928
cello_latency 48960 7865bf1f1cdf66d37198bc017a13a31d858bce71d416e225607923352d4f88f2
piano_latency 67199 4dff57ed7266cdf30ccc909382fa3603cf0e43d46df6edf10fca183331f81639
kernel_precision 33672 275efc3c2f179cf216a4b0ff6b787b37c2569e9ee74f59b878c48d53405c1355
plate_latency 96000 7a743be438c73f0729db099415cfefff2a7a489322f20554fe98849b5c1ef20e
bass_definition 13263 fa9097ed358e1441e7fdb8ae83a511ceecd9c934e0d217a82dc283ede69e42db
cello_definition 48960 7d301ebfb3a0aeff13c6c5192bb2a83b3c908ab2b28df2059ac0ace2d5d2d2ce
kick_definition 11760 157bee4adb443b2dac7e98ebab5ccf6bbbfdfff4221e6e3e6da5f23481ec9621
```

## Results

**CORE12 · Eight paths verified.** All eight original WAVs reproduced
their frozen hashes. Across 16 exports and eight fresh replays there
were zero differing PCM bytes, including tails. Injected observers
recorded both actual block capacities. With an override that ignores
the requested capacity, the kick still matches at the sample
level but fails the execution check. Continue this gate for each
adoption. This sample does not establish coverage of every mechanism.

**CORE14 · Prepared, awaiting a listener.** All four pairs retained
distinct float32 samples. Peak .5, maximum level mismatch 2.89e−8 dB,
maximum delay error 2.31e−14 frame. The two full responses in each pair
share the same group delay. No tail was cropped or shifted to improve
similarity. The page requests headphone playback at a fixed comfortable
volume. Device resampling may affect detection. Report the listening
chain and one complete JSON result. Do not pool repeated runs.

From the [frozen kit](https://github.com/rl337/submediant/tree/1f03f40bdbcede9cab9f63ec5f005f3abeef34b1/scripts/listening)
run `PYTHONPATH=src:tests python scripts/listening/prepare.py > build/hammer-listening.html`
in that checkout. Open the file locally, listen to A, B and X in every
trial, choose the match and save results at the end. No data are uploaded.
A simulated Chromium run checked 64 responses, scoring and JSON export.
It provides no listener evidence. Linux artifact SHA-256
`02eab049d8a18286ed7fdd00f90ceba63b2c20afb37b89e7ebe127598224bc94`.

**XK33 · Numerical control verified, empirical task open.**
[PortWork](../../src/submediant/drum_drive.py) recovered both triples
exactly on both clocks. A net-only substitution failed. This relies on
synchronized power samples, with unknown motion between them.
[The onset dataset draft](https://github.com/timlod/onset-fingerprinting/blob/9aa385972da173c14f14e43e2ec522ab58ae5b19/notebooks/dataset_draft.org#L124-L139)
distinguishes cross-stick, rim and shell strikes and suggests varying
force. It supplies no calibrated force plus contact-speed traces.
[Pajupilli's later stick notes](https://github.com/jyrkialakuijala/pajupilli/blob/ccbcf981fdf6dc87b0874f8e8eb8e5e2be35d8c1/research/stick_snare.md#L59-L98)
describe a butt on the hoop and tip resting on the head. A microphone
or synthesized click cannot distinguish simultaneous contact work at
these two points. Obtain colocated force and velocity on a common clock,
separate support from strike, bound sensor skew and include brush contact
before applying these measurements. No previous rim test was rerun.

Replay `PYTHONPATH=src:tests python -m unittest test_port_energy` and the
[three stages](../../tests/fixtures/acceptance/portenergy). In this batch
the [session inputs](../../tests/acceptance/portenergy.py) reuse the
existing studio definitions. Playback defaults are unchanged.
