# Start the ukulele model with an open-string experiment

The initial probe compiles the authored G4/C4/E4/A4 tuning in
`examples/instruments/ukulele-string-probe.json` into four independent Submediant
modal graphs. It produces displacement auditions; it is not yet a native
ukulele, a microphone model or a fitted acoustic instrument.

```sh
python3 scripts/instrument_study.py ukulele validate
python3 scripts/instrument_study.py ukulele compile
python3 scripts/instrument_study.py ukulele audition
python3 scripts/instrument_study.py check --pattern test_plucked_string_model.py
```

Outputs go to `build/ukulele-string-probe-v1/`. `model.json` is a standalone
concrete model. The audition writes three model/WAV pairs for pluck fractions
0.1, 0.2 and 0.5, using the same eight explicit open-string plucks, velocity,
observation position and fixed scale. These comparisons hold initial peak
displacement fixed, not initial energy. Each WAV preserves the final ring.
`report.json` records identities, file/code hashes, environment, pruning and
per-string eleven-band absolute and relative energy diagnostics. Relative shares
cover 0.5–5 times the declared fundamental; retained, below-range and above-range
coverage accompany them. Features cover the first half-second, not the whole decay.

## What is modeled

An ideal fixed-end string is released from a triangular displacement at rest.
This follows the initial-condition distinction in Julius O. Smith's
[Ideal Plucked String](https://dsprelated.com/freebooks/pasp/Ideal_Plucked_String.html).
For pluck fraction `p`, observation fraction `q` and harmonic `n`, the observed
initial coefficient is `2 sin(nπp) sin(nπq) / (π² n² p(1-p))`.

The effective damping extension uses `γ = ln(1000)/T60` and audible damped
frequency `ω = 2πf`. Each mode evolves as
`A exp(-γt) [cos(ωt) + (γ/ω) sin(ωt)]`, giving initial displacement `A` and zero
initial velocity. T60 follows the authored law `T60_1 / [1+slope*(n²-1)]`.
The undamped angular frequency would be `sqrt(ω²+γ²)`; it is not independently
inferred. This is a declared effective law, not a measured ukulele property.
The slope range is 0–0.2. T60 describes the exponential envelope, not a measured
decay of the mixed, tapered output. Displacement already exists at release, so
the first audio sample may be nonzero; this is not an acoustic attack model.

At most 31 modes leave room for the graph's summing child. Frequencies at or
above 0.98 Nyquist are omitted and reported. Each mode ends at one T60 with a
linear taper over its final 5%; this numerical truncation changes the ideal
infinite response. A computational impulse selects these kernels through
`CabinetToneFilter`; it does not represent physically striking the string.
FFT roundoff is environment-dependent, while reload is exact within an environment.

## Integration audit and next experiment

The existing `StringedInstrumentDefinition` and `GuitarFactory` couple procedural
guitar voices to pickup, slide and lift behavior. The bar `SonicModel` is explicitly
bound to struck-bar responses. Neither is changed for this probe. We reuse strict
JSON validation, Config injection, composite routing, finite filters, summing and
spectral analysis; the new model remains separate until its contracts are tested.

Next, model bridge reaction and a separately described body/radiation path, then
fit against licensed reference recordings with explicit pitch/condition splits.
Only after that should it enter native equipment with string ownership, damping,
strumming, expression and video panels. No reference samples have been acquired;
reference-data licensing is deferred, as are real length, tension, mass, body and
microphone measurements. An optimized match will not establish unique dimensions.
Content hashes verify artifact integrity, not proof that arbitrary replacement
coefficients were produced by the stated compiler.

Normative scope: [PLK-01–03](../requirements/plucked-string-probe.md).
