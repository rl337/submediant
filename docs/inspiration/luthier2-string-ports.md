# Batch 31 · Distinguish release clocks and guitar observation points

## Registration at 441a7f0

Test isolated engine measurements. All conditions below must hold at
each setting. A failed tolerance refutes that measurement. A missing
observation leaves the physical comparison open. No onset spectra,
earlier transfer cases, retuning, stopped notes or centroid comparisons.

### XS22 · Separate clocks

On [PMS concert harp](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/plucked.rs#L2068-L2170)
(MIT or Apache 2.0) test whether body response and contact timing are
recoverable without fitting an onset. At 48 kHz use 2048 frames, seed
43, single MIDI 60 at velocity 72 and held MIDI 32 at 106. Mechanical
noise, sympathetic return and reverb off, otherwise defaults. Use fresh
voices. Record the two body inputs, left output of Body.process before
diffuse and room paths, wood knock trigger and first nail decay update
on their native sample clock. Record separate unit impulse responses
for the two inputs and count active modes. Keep the first input's
high-pass feedthrough. Predict at least two modes and relative L2
error below 1e−8 when convolving the two taps and summing. A one-frame
shift must have error above 1e−4. Recover both event frames exactly
from their dedicated taps against the engine's integer push duration,
including the held pull. Check actual offsets even if zero. A digital
wood knock can time a board event but does not measure static unloading
force or the displacement of a real nail.

### REF24 · Reject a mismatched transfer

At 48 kHz [Pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/guitar.cc#L1400-L1443)
(Apache 2.0), drive the default guitar body towards its top with a
one-frame impulse of ±0.0001 N s. Independently inject ±1 N in each
body axis with string feedback disconnected to measure the response
to force. Retain both measured force axes and the returned body signal
for 1024 frames, with no gain fitting. Predict linear polarity reversal
below 1e−4 relative L2, nonzero response from frame zero and two-input
reconstruction below 1e−4. Require positive and negative impulse
responses to cancel within 1e−5 relative L2. Inspect whether a pickup
exists on this route. A native normalized course starts with triangular
displacement. For MIDI 47 and held 58 require the first eight signed
velocity coefficients within 1e−10 of independent spatial quadrature,
and electrical response over exactly 128 causal coefficients with
positive first and last values. A course velocity and a radiated body
channel require distinct observation operators. No cross-engine transfer
is admissible without aligned physical excitation, scale and polarity.

## XS22 verified for the simulated board and event clocks

A fresh PMS concert harp has 16 configured body modes. For the left
channel, measure the impulse responses of the summed string drive and
its position-weighted counterpart separately, preserving the first
drive's direct filtered path. [BridgeTransfer](../../src/submediant/string_ports.py)
performs causal convolution for each input, sums and truncates to the
input support. There is no phase, onset or gain adjustment.

| Pull (MIDI, velocity) | Expected frame | Wood | Nail | Relative error ≤ | One frame late |
|---|---:|---:|---:|---:|---:|
| 60, 72 | 240 | 240 | 240 | 6e−14 | .04930 |
| 32, 106 held | 324 | 324 | 324 | 1.01e−13 | .09961 |

Frame zero is the note command. First assertion of the [wood strike](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/plucked.rs#L2081-L2106)
and the first nonzero nail [decay phase](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/plucked.rs#L986-L1005)
agree with the push counts at 5 and 6.75 ms. The two markers are
observable separately and share a scheduler. No audible delay can
be inferred from their coincidence. The measured board output is before
the separate wooden knock is added. Its units are internal to PMS.
Neither a calibrated unloading impulse nor an independently recorded
physical separation follows. Retain the original XS04 counterexamples
and require real contact and force evidence before generalizing.

## REF24 remains open despite verified local measurements

The external default is [acoustic](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/guitar.h#L186-L188).
Both unit kernels and both whole-instrument responses were nonzero at
frame zero. Reversing each input cancelled its output exactly. The top
impulse contributed 4.79999971 N in its first frame. Even with no
direct lateral excitation the strings returned lateral force. Relative
L2 error of the body reconstruction was at most 1.082e−6 on each
sign. Omitting the lateral channel gave .001691 as a diagnostic.

In the [native compiler](../../src/submediant/guitar_candidate.py)
integrate the initial triangle against each sine by 48-point
Gauss–Legendre quadrature on each side of the pluck. Integrate again
over the magnetic aperture for the pickup mean. Apply the negative
velocity sign and damping normalization. At both keys the first eight
signed gains agreed within 7.46e−16 absolute, including the near-zero
fifth partial at a fifth-length pluck. All 128 electrical coefficients
were positive from frame zero. Maximum change to frozen gains and
kernel was zero here.

One channel reports a radiating body's weighted acceleration, the
other a normalized course velocity. The native comparison lacks a
measured force in newtons and this external preset lacks a magnetic
channel. Independent force inputs, aligned observation points and
matched support on both instruments are still needed for RE36.

## Replay

Use `PYTHONPATH=src:tests python -m acceptance run taloneth_harp_markers`
and `PYTHONPATH=src:tests python -m acceptance run taloneth_guitar_axes`.
Run `PYTHONPATH=src:tests python -m unittest test_string_ports` for injected
delay, marker, domain and fresh-response checks.

To recreate the frozen [observations](../../tests/fixtures/stringports/taps.npz)
use the [capture revision](https://github.com/rl337/submediant/tree/89c1f17/scripts/stringports)
from a scratch checkout. Use Linux with Rust 1.85.1, GCC 14.2 and the
qualified Python environment. Set DIR to a disposable clean export of
the pinned PMS tree and PJ to the pinned Pajupilli root. The first
script instruments the exported PMS source in place. The second
instruments a copy of Pajupilli. Only numerical taps are retained.

```sh
bash scripts/stringports/harp.sh "$DIR"
bash scripts/stringports/guitar.sh "$PJ" "$DIR"
mkdir -p tests/fixtures/stringports
PYTHONPATH=src:tests python scripts/stringports/freeze.py "$DIR"
```

Independent runs reproduced each text stream byte for byte. SHA-256
of harp.txt is `5c9dfdc22ed7c1f42aa90be5e396747fd643264922f893880fcce04501ac5fee`
and guitar.txt is `9ae1cde4180925f7a26ac4fec691b6d04bc4a3fbcae2292fc848e437f4d7882f`.
Compare decoded arrays across compression implementations. The frozen
archive hashes to `f903909752ff774fd85ea6aaa40f5912e2312094a7c37c3b81abdbeea9522734`.
