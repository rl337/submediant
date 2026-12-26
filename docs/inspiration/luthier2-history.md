# Batch 15 · What survives an edit?

## Protocol at f0ed8de

Use the [project credits and pins](luthier2-sources.md) for PMS,
FrankenSim, Resonarium and Pajupilli. These are independent local
hypotheses. No performance or listening claim follows from a numerical check.

* CORE13. On both original [piano gestures](luthier2-playback-fidelity.md)
  with 18 slots and 0.009 damping, predict that wire work excluding hammer
  contact is the largest measured stage. Time nested contact separately,
  count receiver and route work as sympathy and kernel and convolution as
  radiation. Capture full release. Use fresh sessions, plain then observed
  then observed then plain. Require all four stages positive, identical WAVs,
  and wire dominance in every observed take. Report paired overhead without
  correcting the clocks. The unobserved run is the baseline.
* RE24 after profiling. Retain both original piano keys and both kit
  velocities, both edits and the CORE10 limits. Freeze full settings first.
  Repeat full, reduced, reduced, full on each setting. Require observed
  18 versus 16 and 2048 versus 1024, changed IDs, repeatable nonzero PCM
  edits, whole and edit errors under 5% and 25% respectively, exact kit
  PCM parity and every reduced build plus render within two seconds.
  Score each family independently. No general speed claim.
* CORE06. On open guitar courses 1 and 2 and bars 69 and 72, use seed 17,
  tuning, loss, exciter, structure and guitar noise separately at 0, 0.5
  and 1. Predict stable per-part responses under reversed event requests,
  distinct nonzero levels and exact mint parity against seed 19 at zero.
  Keep unsupported bar noise explicitly excluded. Compare guitar playback
  and resolved bar responses. Fail on any mismatch.
* P03b. At full severity on guitar course 1, velocity 0.45, 4800 held
  frames at 24 kHz, compare an abrupt splice at frame 720 with a 480-frame
  cosine transition. Predict lower peak switch contribution in all five
  domains. Require active signal, endpoint and partition agreement within
  1e−12. Measure changes during ringing, without claiming a sustained pick.
* P01b. A directed attachment with material and signed force history must
  round-trip and reproduce both nodal loads exactly after JSON replay.
  Use 0, 2, −1 N. Swapping endpoints must reverse loads and each change
  of direction, material or history must change the record identity.
* P51a. A muted but running delay loop must match an audible reference
  after reopening. Use a unit impulse, three-frame delay, 0.8 return,
  mute frames 2–5 and compare against freezing the loop. Reassign at
  unchanged pitch, clear stale sound, then bend to five frames over four
  ticks. Require 3.5, 4, 4.5, 5 frames with no residual on silence and
  delay and waveform error below 1e−12. A skipped reset must be detectable.

### Contact and replay controls

For P03b add a prescribed ongoing drive through both endpoints,
a constant load of 1/48 per tick applied from frame zero through
1199. Convolve each complete endpoint response before mixing. This
tests linear superposition under a maintained load. Apply the same
step gate separately and check the mix against a direct running sum.
No nonlinear feedback or instantaneous change to stored energy is implied.

Independent references for P01b assign negative force to the donor
and positive to the receiver. For P51a a linear three-tick recurrence
puts 1, 0.8 and 0.64 at ticks 3, 6 and 9 before applying the mute.
Verify that an unconsumed reset would jump to five on the first bend.

### RE31 protocol after P03b

[RE06](luthier2-minimax.md) already provides the missing offline
bounded switch. Retest P03b once on both excitations in every domain
at 720, with 721 and 911 as additional switch positions. Keep span
480, first sample unchanged, last weight one, monotone increments
bounded by 1/120 within 1e−14. Predict strictly smaller switch
contribution than the abrupt splice for every comparison and no
increase over the cosine peak above 1e−14. Require the independent
capacity bound at the measured optimum to reach one within 1e−9
and to miss at 99% of that peak. Save abrupt and cosine observations
before applying the bounded law. No claim about real-time operation.
