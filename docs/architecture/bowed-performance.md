# Cello and scoped passage interpretation

The first implementation is a sibling `BowedInstrumentDefinition` /
`CelloDefinition`, leaving the guitar-specific `StringedInstrumentDefinition`
unchanged. `BowedStringSetup` owns physical string identity/tuning. The profile
asset retains pooled+cello spectral correction and excitation correction from
fold 69 of the [bowed-family study branch](https://github.com/rl337/submediant/tree/research/bowed-string-family).
That fold withheld A4. Its four pizzicato envelope coefficients are cello-only.
Seven passive body modes and a 1 kHz feed cutoff reproduce the study's accepted
routing choice; these are authored listening settings, not fitted material laws.
No research module or recorded PCM is imported by production synthesis.

`BowedNote` extends the existing immutable Note with a typed `BowTechnique`.
Missing metadata on cello notes means default arco with an inferred playable
string; an explicit physical string or string-named voice takes precedence.
`PerformedBowedNote` records the chosen string, numeric contours and continuity
links. Logical voices still obey their existing note-occupancy rules. Physical
occupancy additionally rejects incompatible simultaneous notes on one string.
Double stops use two logical voices and an explicit common stroke; at most two
adjacent bowed strings are supported. A shared stroke cannot change direction or
bridge a written rest. Pizzicato does not use bow-style constraints.

The optional song `tempoBpm` and `phrases` fields are separate from frame-authored
notes. This version supports a constant beat clock; it does not introduce a tempo
map. Targets are part IDs. Profiles are `awkward-v1` and `goat-v1`; intensity is
an editorial amount, not recording gain. Same-part overlapping spans are rejected.
The injected `PerformanceInterpreter(BowedPerformer)` resolves a fresh plan at
compilation. Video compilation uses the same original score and interpreter;
resolved notes are never reinterpreted. Trace records expose resolved and
uninterpreted directions. Other families preserve annotation and audio until an
appropriate interpreter is supplied. Direct unresolved compilation fails clearly.

The current authored interpretations are typed `BowedDirectionVoicing` data owned
by constructor-injected `BowedInterpretationOptions`, producing pressure/color contours, a restrained
GOAT roughness component and optional late stopped-note vibrato. They are playing
choices, not laws learned from microphone recordings. Explicit bends suppress
derived vibrato; explicit vibrato remains independently authored. Contours only
modify active-note drive, never fill rests. Pizzicato's stored string vibration
and the passive body can naturally outlast a note gate.

Per-string source state preserves phase and RNG. Same-string connected notes use
a 9 ms paired-pitch handoff with accelerating incoming sin/cos gains. Strings keep
separate phases during crossings; outgoing/incoming energy overlaps for 9 ms only
where the plan explicitly identifies contiguous playing. Detached on-string joins
retain sound with a small pressure dip; bouncing strokes attenuate deliberately.
Outgoing authored endpoint controls are preserved through that handoff; editorial
controls are independently evaluated at current absolute frames so a completed
phrase cannot leak into the next note. The source observes pitched, bite and their sum. Only pitched output feeds the
persistent low-pass/modal body. The final sum includes pitched+bite+body once,
then the instrument level. All nodes use the shared block and spool contracts.
The finite allowance is .6 seconds string release plus two maximum body T60s;
this is a render tail, not an increase in the 90-second logical score limit.

The étude **Grain and Ember** is 60 seconds at 120 BPM. Its sections are 0–8 exposed
melody, 8–16 connected arpeggios/crossings, 16–24 GOAT running notes, 24–32 pizzicato,
32–40 double stops, 40–48 off-string strokes, 48–55 exposed high-register return and
55–60 a committed cascade and low-D release. Music and techniques are ordinary
checked-in song data, with no title/path checks in the renderer. Panels use the
existing injected wood skin and preserve separately declared signal displays.

```sh
python -m submediant audio examples/performance/grain-and-ember.song.json build/cello-study/study.wav --studio studios/cello-room.equipment.json --binding examples/performance/grain-and-ember.binding.json --video build/cello-study/study.mp4 --fps 12
```

The [requirements](../requirements/bowed-performance.md) define the acceptance
boundary. Seeking/checkpoint APIs are not added: stateful playback begins at the
start; excerpt evaluation requires preroll. Violin/viola profiles, coupled bow
feedback physics, general tempo maps and universal emotion axes are outside this
first implementation.

## Recording comparison and acceptance

The [CC0 Fopseh BWV1007 performance](https://commons.wikimedia.org/wiki/File:Bach_Cello_Suite_1_Prelude_(BWV_1007)_Played_by_Chris.ogg)
is a real solo-cello reference. It is not the source music for Grain and Ember.
Its original Ogg SHA-256 and selected stable windows are recorded in
[the numerical evidence](../inspiration/cello-reference-fit.json). No source
recording enters production synthesis.

`scripts/fit_cello_reference.py` selects 2048-frame stable-pitch windows using
fixed periodicity, loudness, cents and inter-half agreement thresholds. It compares
12 normalized harmonic energies (28 Hz half-width, 8192-point padded FFT, Hann
window, -55 dB floor). A 25-point color grid over [-12,12] uses only 0–32 seconds
and seed 337; color 7 is frozen before scoring 70–102 seconds with seeds 991–993.
The result is 6.583→6.150 dB training harmonic MAE and 7.007→6.754 dB on the
held-out passage. It is a modest spectral comparison on one performer/room,
not isolated-body calibration or a perceptual preference result. The studio
sets color 7; that control redistributes harmonics and is not a 7 dB master boost.

[Popper's recorded études](https://www.martinrummel.com/recordings/popper-high-school-violoncello-playing-op-73)
and [Joshua Roman's Popper No. 6](https://www.youtube.com/watch?v=nFvCkj9whh0)
are further listening references for advanced playing; they were not downloaded
or used as numeric fit data. The original study makes the required technique
coverage explicit instead of claiming an existing performance has editorial tags.

```sh
python scripts/fit_cello_reference.py
python scripts/check_cello_study.py
```

The recording-analysis command expects the openly licensed original decoded to
mono 24 kHz signed 16 under `build/cello-study/reference.wav`, with original
`reference.ogg` beside it. Normal rendering requires no downloaded media. Standard
macOS/Linux setup, SciPy and FFmpeg are covered by
[the production guide](../production/full-song-video.md).

Full acceptance is 61.969167 seconds including tails, 744 frames at 12 fps, 28
actual observations and exact decoded ALAC PCM. AAC playback has verified
finite/non-silent audio. The 290-test suite and original guitar/Pocket/imported
pins pass. See [review and validation](../inspiration/cello-implementation-review.md).
All media, proofs, verification reports and caches remain ignored build outputs.

For the subsequent amplitude-contour feature and original-study verification, see
[bow amplitude and sustained-note shaping](bowed-amplitude.md). It supersedes the
initial flat arco sustain while retaining an exact flat reproduction setting.

### Opt-in continuous carrier and portamento

`submediant.bowed_continuity.ContinuousBowedConfig` selects a constructor-injected
`ContinuousHarmonicSourceFactory`. Pass this Config type as the second argument
to `EquipmentStudio(definition, ContinuousBowedConfig)`. Subclass
`get_continuous_bowed_options()` to return immutable `ContinuousBowedOptions`.
Default studios retain the accepted source and waveform pins.

Each physical string keeps a single phase accumulator, last actual frequency and
65 effective harmonic coefficients. Linked arco handoffs smoothly morph drive
coefficients over 480 frames (20 ms), including across bow reversals. Linked
slurs additionally glide in log frequency for at most 1200 frames (50 ms), capped
at 45% of the incoming note. The glide is a decaying correction to the incoming
explicit bend/vibrato trajectory; it begins at the previous actual frequency,
even during an interrupted glide. Détaché keeps its pitch articulation. Real
rests and independent crossing strings retain their existing behavior.

This replaces interference between two overlapping fixed-pitch carriers on the
same string; it does not conserve measured physical energy. Authored dynamics
still develop, and contact/body/room sources retain their separate state. Raw
coefficients are retained before the instantaneous Nyquist mask, preventing
repeated attenuation at subsequent handoffs. Tests compare isolated fundamental
amplitude, exact partitions and a real Config-selected normal spooled export.
