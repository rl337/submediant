# Coordinated scratch and extended instrument trials

Use `python3 scripts/instrument_study.py physics-batch register OUTPUT`, followed
by `physics-batch run OUTPUT`. Register all code and input metadata before fitting;
source changes require a new run. A failed target retains its directory and cannot
be overwritten. `target OUTPUT --target NAME` executes one registered target.

The batch contains Cedar bass, solid-wood bass, cello, kick, snare, high/low/floor
toms, crash, ride, and closed/open hi-hat. The completed solid-body study is pinned
as existing evidence; its reserved groups remain unopened. Mandolin is deferred.
Each new target retains scratch prior/fit and extended prior/fit, with both fits
frozen before evaluation access. No model is installed or promoted automatically.

Bass scratch uses shared magnetic-string modal equations, explicit four-string
EADG assignment and 64 bounded modes. These cut off at lower absolute frequencies
on bass notes; high-frequency winding/contact behavior is not covered. The extended
paths preserve their authored native voicing and pickup graphs. Growlybass and
Fashionbass provide real DI reference specimens, not verified Cedar/solid-wood
measurements. Source tuning/pickup histories and unknown dimensions remain separate.

Cello scratch is prescribed harmonic Helmholtz-motion-inspired excitation plus a
passive resonator, not a solved bow/string friction model. Extended cello preserves
its fitted profile and native string/body execution. Both compare fixed previously
examined 85 ms sustained windows from the Fopseh recording. This does not evaluate
attack/release, bow-pressure response, transitions or pizzicato. Full native
performance capabilities are outside this isolated-event calibration adapter.

Percussion scratch uses ideal membrane modal ratios or a statistical inharmonic
plate cloud plus finite noise excitation. Extended paths retain full native
algorithm/profile pairs and their explicit controls. References use registered
Virtuosity mid/close views and a separate Big Rusty 18-inch floor-tom specimen.
Microphone views are not treated as independent instruments. Velocity-layer groups
stay together; normalized velocity is a declared rank proxy, not measured force.
Existing profile exposure makes these comparisons development evidence, not a
new untouched test. Bell/edge changes, hi-hat pedal/choke histories, ghost notes,
rolls and live mixing remain unvalidated in this batch.

Each path uses one fixed start and at most 36 coordinate proposals; this is a
bounded pilot, not convergence or equal model capacity. Loss averages within pitch
or velocity layer before averaging groups. Eleven absolute spectral bands and
energy trajectories are used throughout; eleven note-relative bands apply only
to pitched references. Unpitched cymbals receive no invented fundamental. Detailed
brightness, decay, level and unavailable diagnostics remain outside the fit loss.
Cymbals use four-second observations, drums two seconds, bass one second; zero
padding only follows the real source end. Cello uses its qualified short window.

Report source licensing, failed slots, bounds, costs, prior/fitted losses and every
piece separately. No batch average can substitute for a missing target. Successful
completion means two frozen isolated-event paths and reports for every target,
not native musical readiness or proof that the scratch method is superior.

## Completed first comparison

`build/physics-batch-v2` contains all twelve new target reports and references the
previously completed solid-body study. `build/physics-batch-v2-listening` contains
one cue-labeled listening strip per target, ordered reference, scratch prior,
scratch fit, extended prior, extended fit. Model gains use training-group RMS
errors; one common final attenuation prevents clipping. These are observation
excerpts, not full-tail musical performances. Recreate the sidecar with
`python3 scripts/instrument_study.py physics-batch-report BATCH OUTPUT`.

Scratch-fit evaluation error relative to extended-fit error was lower by 72.3%
for Cedar bass and 84.0% for solid-wood bass; 58.5% kick, 54.5% snare, 58.0% high
tom, 89.8% low tom, 70.1% floor tom; and 5.8% closed hat / 5.6% open hat.
These are within-target objective comparisons, not percentages of perceived
sound quality or a combined cross-family score.

Extended fits retained the advantage for crash and ride (scratch errors were
6.68 times and 1.17 times their errors respectively). Both extended cymbal fits
also regressed against their own priors on scoring data: crash about 1%, ride
16.5%. Cello fits were within 0.5% of one another, but the scratch fit regressed
24.9% against its prior. That is evidence to retain priors and investigate model
capacity/regularization, not to select a new winner from scoring data. The older
solid-body study likewise favors its inherited physical seed over its scratch
fit on average. No native defaults are replaced by this batch.

The first batch is preserved as `build/physics-batch-v1`: ten targets completed,
Growlybass stopped on source-pitch qualification, and Fashionbass stopped after
fitting on an analysis scalar-type mismatch. The already-opened first Growlybass
training sample measured MIDI 25.22 against SFZ key 37, establishing its octave-up
keyboard mapping. The successor registers -12 before decoding, excludes pitches
below E1, and validates every selected note against the unchanged pitch gate.
It fixes the diagnostic scalar type and requires exact equality of all models
already frozen in the predecessor. No scoring-driven refitting is permitted.
The octave qualification record is `build/bass-source-qualification-v1.json`.

Bass mode-count qualification is recorded before and after fitting. For the
independent authored prior at E1, omitted diagonal modal energy above mode64 over
one second is approximately1.43e-6. This estimate excludes coherent cross terms,
contact noise and unknown source bandwidth; it does not prove bass timbre fidelity.
Cello diagnostics use the separate steady-window report with unavailable attack
and decay fields; its sustained spectral comparison cannot assess bow transitions.

Validation: complete regression suite 637 tests / 4 skips, followed by eleven
focused adapter, lifecycle, low-bass pitch, source-mapping and steady-window tests.
Next evidence needed is musical/stateful audition and additional independent
recordings, especially for cello and complex cymbal behavior. Mandolin remains
outside this batch.

A fresh-process replay also rendered all 48 exported prior/fit trial models with
CorpusReader and external Path reads forbidden after deserialization. Evidence:
`build/physics-batch-corpus-free-probe.json`; reusable probe:
`tests/runtime_batch_trial_probe.py BATCH`. This establishes corpus-free isolated
rendering, not general musical scheduling or native equipment integration.

## Rock ensemble listening comparison

Run `python3 scripts/instrument_study.py rock-physics render build/rock-physics-comparison`
with a new output directory. This renders the existing 80-second session ensemble
with the frozen solid-body scratch guitar, solid-wood scratch bass, and scratch
kick/snare/tom fits. The rhythm source changes from the authored simple electric
guitar to the solid-body candidate. The accepted physical Cedar lead stays in place.

This is an audio-only hybrid audition, not a native model promotion. Native
cymbals and hi-hats retain their zones and open/close behavior; the eleven native
snare ghost hits retain their distinct excitation. Normal shell strikes use the
new models. No recording corpus is read and no fitting is performed.

The script first reconstructs the original master from the actual native source
stems through the existing amps, mixer and room, requiring exact 16-bit PCM parity.
It preserves resolved strum timing, string assignment, note gates and velocities.
String tails include electrical support; shell kernels extend to twice T60
(-120 dB amplitude for the slowest exponential), with a final 5 ms fade.
Longer source support propagates through downstream effects. Its explicit offline
string work budget is one billion mode-frames per instrument; installed rendering
budgets are unchanged. Different string block sizes and repeated per-event kernel
renders must agree exactly.

`before.wav` and `physical-fixed-gains.wav` use the same source/mix settings.
`physical-balanced.wav` adds one fixed gain per replaced source, computed from
whole authored-score RMS before the amps. This listening adjustment is not a
corpus fit or proof of equal perceived loudness. The snare gain also scales its
retained ghost hits. All three masters share one final clipping-prevention gain.
The report records source gains, retained/replaced instruments, input hashes,
frame counts and checks. Raw replacement stems are also saved; `native-exact.wav`
is the original unattenuated export.

Focused validation: `tests/test_rock_physics_comparison.py` checks shared string
arithmetic, block equality, bass gate duration, physical voice rejection and tail
bounds. The full audition additionally verifies unchanged frozen inputs and seals
its outputs. Failed preflights remain in their original output directories.

To remove the bass boost from the balanced audition while retaining all other
source gains, pass `--bass-gain 1` to `rock-physics render`. This overrides only
the bass source gain before its amp; it does not change the mixer or physical
model. The report records the override. The first balanced comparison used a
bass multiplier of approximately 11.43, which sounded too prominent in context.
