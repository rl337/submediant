# Continuous bow texture and bite analysis

Measure a continuum of spectral texture, locate rises in that texture, and compare
which existing controls can produce similar changes. This is report-only tooling:
it does not train or promote models, edit performances, or change native synthesis.
The measurements describe candidate audible features, not recovered bow force.

## Run the study

From the repository root:

```sh
python3 scripts/instrument_study.py bow-bite run build/urmp-expression-v2 build/bow-bite-v2
python3 scripts/instrument_study.py bow-bite audit build/bow-bite-v2
python3 scripts/instrument_study.py bow-bite summary build/bow-bite-v2
python3 scripts/instrument_study.py check --pattern test_bow_bite.py
```

Use a new output directory for another run. Registration binds source code, input
WAVs, annotation and expression controls, environment and settings before analysis.
Completion binds reports, probe WAVs, plots and listening selections. Historical
expression audio and models remain unchanged. The URMP CC0 provenance and local
archive verification limits are inherited from the preceding study; these already
examined phrases are development observations, not untouched validation data.

`BowBiteAnalyzer` is reusable independently of URMP. Construct it through
`BowBiteConfig`, provide bounded mono 24 kHz floating audio and typed `BiteNote`
spans with optional nominal frequency anchors. Optional `pitch_track` rows contain
clip-relative sample-frame positions and Hz. Missing/invalid pitch support leaves
pitch-dependent measurements unavailable. Compact reports are default; request
`include_series=True` for dense trajectories. `get_bite_options()` and
`get_bite_analyzer_class()` are the owning extension hooks. See SPC-07.

## Measurements and tags

The default spectral observation is an 80 ms Hann window at 10 ms hops, with
12.5 Hz bin spacing and 80–8000 Hz analyzed bandwidth. Energy context delegates
to the shared 40 ms energy/2-second baseline service.

The primary continuous dimensions are:

- Absolute brightness: fraction of analyzed power above 3 kHz.
- Relative brightness: fraction above six times the current fundamental. This
  retains sensitivity to lower strings whose relevant harmonics lie below 3 kHz.
- Off-harmonic share: fraction outside pitch-tracked harmonic neighborhoods.
- Positive normalized spectral flux: change between unit-power spectra within
  the same annotated note, independent of a constant gain multiplier.

Centroid, flatness, energy residual, local energy slope, note age and phase provide
supporting context. Off-harmonic power can include modulation, noise, unresolved
partials, other notes and recording artifacts; it is not isolated friction noise.
Flatness and flux are not independently calibrated roughness scales.

Harmonic masks cover the observed F0 range across the window plus two bins on
each side for Hann main-lobe support. At least four pitch cycles, three accepted
F0 observations and 12% remaining off-mask bins are required. F0 samples more
than 100 cents from the declared note anchor are rejected, and support gaps over
40 ms are not bridged. This does not resolve octave errors in the source metadata.
Full windows crossing note boundaries or overlapping another annotated note do
not yield a single-note off-harmonic attribution. Unannotated release tails can
still contaminate observations. Relative bands with fewer than three bins remain
unavailable, with available bins and bandwidth reported. Clipping is flagged.

Within-note baselines use sustained-interior medians after 60 ms edge margins
(or half a window, if longer), with at least three frames. Absolute note medians
are retained so an entire textured note does not disappear after subtraction.
Short notes without this support get no invented baseline.

The disclosed navigation index is the maximum of these available positive terms:
absolute brightness rise / 6 dB, relative brightness rise / 6 dB, and off-harmonic
share rise / 0.15. Brightness terms require at least 0.005 current power share to
avoid highlighting tiny numerical tails. The index has no physical units and is
not a learned or calibrated perceptual score. Each frame retains its contributors.

A default index of 0.2 corresponds to a 1.2 dB brightness-share rise or three
percentage points of off-harmonic-share rise. Two consecutive samples form a
navigation event; adjacency never bridges note IDs. This is 20 ms sampled
persistence from overlapping 80 ms observations, **not 20 ms resolved acoustic
bite duration**. Event files retain baseline support and timing qualifications.
All below-threshold continuous features remain available.

## Completed pilot and model implications

`build/bow-bite-v2` contains all three phrase sidecars, plots and 27 controlled
probes. No instrument parameters were fitted. Version 1 remains an exploratory
archive; version 2 adds the relative-brightness navigation term, full-window
overlap qualification and synthesized-pitch conditioning audit.

The real recordings have more time-varying texture than the frozen expressive
renders under these descriptors. Reference above-screen exposure was 6.87 of
18.41 eligible seconds for violin, 5.14 of 15.09 for viola and 4.70 of 16.56 for
cello. The corresponding render values were 0.99/19.51, 0.67/15.39 and 0.39/16.69.
These are descriptive threshold exposures with differing eligibility, not
classification accuracy or a causal estimate of missing bow pressure. The raw
116/67/65 versus 22/17/8 event counts are sensitive to fragmentation and are less
useful than trajectories and exposure.

Attack regions have more above-screen exposure than sustained interiors in all
three excerpts: approximately 57% versus 31% for violin, 71% versus 27% for viola,
and 47% versus 27% for cello. Violin/viola rises associate more with increasing
energy than decreasing energy; cello's rising/falling exposure is nearly equal.
Above-local-energy moments do not consistently have more texture rises: quieter
moments also show changes. Natural decay, weaker tonal energy, source noise,
attack transients and pitch changes remain possible explanations. No universal
force or loudness threshold follows from these three recordings. Inferred strings
and note pitches are reported as descriptive strata, not known playing geometry.

Each family was probed at one stable pitch on string 2, five semitones above open:
MIDI 67 violin, 60 viola and 48 cello. All use the same frozen fitted model and
non-expressive performance mode. The nine conditions are baseline, pressure
0.3/0.9, contact multiplier 0.5/2, color -6/+6 and nominal bow fraction 0.04/0.12.
Renders retain raw levels and full four-second tails; diagnostic matching applies
one constant gain from the sustained 0.2–0.8 second interval.

**The current pressure control changes amplitude, not contact texture.** All six
pressure contrasts reproduced the baseline level-matched waveform within
1.4e-15 maximum absolute sample error. In the present code, pressure applies the
same `(pressure/.6)**.55` factor to tonal and noise excitation. The result says
nothing about real bow force; it exposes a missing physical dependency.

Contact drive does change off-harmonic energy. Color and bow position change
harmonic balance, with differing sensitivity by family/register. These controls
can model some observed texture independently of amplitude, but are authored
response controls. They do not yet implement force/speed/position-dependent
friction, partial slipping across bow hair, or an irregular stick-slip regime.

Published reference F0 also conditions the synthetic comparison, so the study
reruns the same synthesized audio against its reconstructed bend trajectory.
The worst change in off-harmonic share is 0.00213 violin, 0.000886 viola and
0.000991 cello (absolute fractions), at excerpt seconds 2.96, 14.07 and 8.50.
Those local differences are retained, not silently attributed to contact noise.
Neither score is a unique estimate of physical model error.

The next physical experiment should independently vary contact texture and tonal
balance through time, first testing the existing typed contact/color curves
against these features at matched level. A subsequent force-law candidate needs
explicit speed, force and position hypotheses and independent synthetic sweeps;
these recordings cannot uniquely supply those parameters. Preserve the continuum
and distinguish regular bright attacks, noise growth and irregular vibration.

## Inspect and listen

`bite-trajectories.png` and `.pdf` compare reference/model trajectories. Each family
folder contains reference and expressive analysis JSON, a synthesized-own-pitch
check, a summary with source times and matched event features, and
`bite-listening.wav`. The listening file presents subtle, middle and strong rises,
then an eligible untagged context; each selection plays **reference then expressive**.
Selection labels mean index rank, not verified perceptual strength. Whole-phrase
listening gain is inherited, with only a common montage headroom adjustment and
10 ms edge fades. No individual excerpt is independently normalized.

The source-time tags and full continuous traces are reusable evidence for later
physical-model experiments. Actual force, speed, bow reversal, material, recording
chain and player intent remain unknown. Audio has not been perceptually validated
by the script.

## Physical background

Finite bow-hair width can permit parts of the string/contact region to slip while
other parts remain stuck, introducing irregular spikes and audible noise. Higher
force can also move the system into different vibration regimes; there is no
single amplitude-only threshold. See Schumacher and Woodhouse,
[The physics of the bowed string](https://euphonics.org/wp-content/uploads/2022/03/ContempPhys.pdf).
Attacks depend on the combination of bow acceleration and force; see Lampis,
Mayer and Chatziioannou,
[Acta Acustica 2024, 8, 44](https://acta-acustica.edpsciences.org/articles/aacus/pdf/2024/01/aacus240063.pdf).
These sources motivate descriptors and future experiments; they do not validate
this detector or establish the cause of an event in URMP.

## Validation

The completed implementation passes ten focused synthetic tests covering gain and
smooth amplitude invariance, independently bright/noisy bursts, sustained texture,
tracked vibrato, pitch transitions, missing/invalid F0, low-register resolution,
full-window overlap, short notes, clipping, silence, relative-band availability,
per-note event boundaries, deterministic output and actual Config substitution.
The full repository suite passed 727 tests with four skips. All six pressure
negative controls passed on the complete float64 waveform, and the completed
sidecar audit verified source/input/artifact hashes. Existing frozen expression
artifacts were audited before analysis and remain unchanged.

The first model-owned effective pressure response is now implemented separately;
see [pressure response](bowed-pressure-response.md) for the individually tested
attack, color and contact laws and level-matched auditions. It remains an authored
candidate, with no force inferred from these bite tags.
