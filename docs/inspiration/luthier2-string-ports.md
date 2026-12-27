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
