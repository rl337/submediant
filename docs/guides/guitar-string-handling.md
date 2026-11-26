# Optional guitar contact and movement sounds

The fitted independent guitar can now carry a `handling` profile. It is an authored
pickup-domain observation layer added before the existing finite electrical
response. The fitted string/pickup coefficients and output scale are unchanged.
It does not claim to solve finger friction or identify noise in the reference corpus.

## String construction

Each physical string has an explicit outer-surface label, diameter in millimetres
and effective roughness. The initial 10–46-style prior assigns roundwound surfaces
to low E, A and D, and plain metal to G, B and high E. Roughness, rather than a low
pitch or material label alone, drives movement amplitude. The weak gauge factor
is an authored hypothesis, not a measured law. Changing a surface requires choosing
its roughness explicitly; a label does not silently set acoustic coefficients.

Core material is not the contact surface: classical nylon basses are often
metal-wound. D'Addario documents both its
[nylon-core wound bass construction](https://www.daddario.com/products/ej50-pro-arte-nylon-classical-guitar-strings-black-hard-tension)
and [polished basses intended to reduce finger noise](https://www.daddario.com/en-eu/products/ej51-pro-arte-nylon-classical-guitar-strings-with-polished-basses-hard-tension).
Those sources support the qualitative distinction, not this model's numeric levels.
The same surface vocabulary can support future bass/nylon adapters; those instrument
models and their appropriate observation paths are not implemented by this change.

## Events and controls

- `contact_level`: a 12 ms colored transient on each nonzero-velocity pluck.
- `open_rattle_level`: a 70 ms modulated contact burst only on an actually plucked
  open string. This is not sympathetic ringing of otherwise unplayed strings.
- `movement_level`: a 60 ms narrow chirp/noise observation for a changed fret on the
  same string, provided both notes are fretted and the previous note ended within
  `recent_gap_frames` (initially 750 ms). It begins at the incoming onset; it does
  not invent a retrospective slide or modify preceding audio.

The initial levels are 0.05, 0.12 and 0.32 respectively, multiplied by the fixed
source output scale and gesture strength. Surface roughness and the small gauge
factor further scale movement. Upper strings can still produce quiet handling
sounds. All coefficients are explicit editable JSON priors. The isolated-note
corpus does not validate inferred movement or these sound-design choices.

The stable seed depends on algorithm version, explicit seed, physical voice,
event position/type and pitches. Renaming notes or inserting an unrelated event
cannot rerandomize existing sounds. Fixed SplitMix64 counter samples, bounded
coloring and finite envelopes permit identical full and block renders. Combined
source/noise work, headroom and complete electrical tails are checked before DSP.
A disabled or absent layer adds no background hiss; all-zero levels reproduce dry
samples. Old candidate payloads omit the optional field and retain their identities.

## Reproduce and listen

Run `python3 scripts/instrument_study.py cedar-study handling OUTPUT` after the
frozen two-path study and `phrase` audition. The command writes a base snapshot,
explicit modeler overrides, source-archived standalone candidate, detailed event
manifest, shared timbre diagnostics, and three WAVs: `dry.wav`, `handling.wav` and
`isolated-handling.wav`. Existing output directories are preserved.

The first audition is `build/cedar-two-path-v1/handling`, using the same 30.5-second
phrase and frozen training-derived gain as the dry guitar. The isolated layer is
not boosted. It contains 190 contact events, 71 open-rattle events and 27 inferred
movements; consult its manifest for exact counts and per-string distribution.
The first movement's 900 ms polyphonic window is also passed to the existing timbre
analyzer. This is a descriptive dry-versus-handling comparison, not a new corpus
fit or a measure of perceived realism. No default equipment is replaced.

Review added independent handling-density limits (24 active events per physical
string at the default options), counting their actual support plus the electrical
tail even after the pitched note has ended. Carrier frequencies are preflighted.
One-frame, small and odd block sizes produce exactly the whole-render samples.
Zero levels reproduce the dry signal, and frozen Cedar and scratch phrase WAVs
still reproduce byte-for-byte without corpus reads.
