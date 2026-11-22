# Measuring bowed-layer balance

Run original, controlled notes through the actual studio execution to distinguish
excitation spectrum, passive resonance, bow bite and room response:

```sh
.venv/bin/python scripts/check_bowed_layer_balance.py
```

Run from the repository root with its normal Python dependencies installed. Output
is under ignored `build/bowed-layer-balance/`. No recording download, reference
transcription, Matplotlib, video encoder or named performance is required. The
command renders 21 short probes: six pitches with flat/shaped amplitude, two extra
noise seeds, two tone-color alternatives, two pressure alternatives, contiguous
preceding-note detache/shared-slur contexts, and a doubled-layer-gain verification.
Each isolated probe starts with fresh renderer state. All contain explicit release
silence; context probes deliberately retain state into the target note.

The generated score files are original music and pass through the normal serialized
song loader. Each probe WAV and its float64 signals come from one spooled studio
execution. Keep its render ID, WAV hash, source digests, settings and exact phase
centers alongside the features. The report and per-probe NPZ files retain those
features; they are not source fixtures or committed media.

## Coherent energy accounting

Read the actual pitched, body and bite outputs after their respective gains and
apply the common instrument level once. Read the actual room return separately.
Check that the three instrument signals sum to the instrument output and adding
the room return produces the actual master. This is valid for this specific
single-cello, unity-routing study graph; other studios need their own routing.

Use identical 2,048-frame Hann windows, per-window mean removal, one-sided FFT
normalization and the eleven conserving band weights for all signals. For each
band, retain the real Gram matrix of the complex stem spectra. Its diagonal holds
self powers; twice each off-diagonal holds a signed cross term. The mixed power
is the sum of all diagonal powers and signed pair terms. Verify this against the
FFT of the actual mixed signal. Average raw matrices within each phase to retain
mean-square units; normalize afterward for shares.

Report three different quantities explicitly:

- Self-power shares divided by summed stem self powers. These do not uniquely
  allocate audible mixture energy to individual layers.
- Body/pitched and bite/pitched power ratios in dB, gated when either signal is
  too quiet. A body tail with silent excitation has an undefined pitched-relative
  ratio; retain its absolute power rather than inserting an epsilon denominator.
- Signed cross powers and actual dry/master band shares. Keep cross terms in
  absolute power or scale them by summed stem powers, avoiding division by a
  nearly cancelled mixture.

The phase centers are 45–125 ms (early), 720–1,680 ms (sustain), 1,920–2,340 ms
(late), and 2,450–2,700 ms (tail), relative to the target onset. The target lasts
2.4 seconds. Early windows smooth roughly 85 ms and do not resolve bow contact.
Quiet fractions are undefined below -70 dBFS mean-square power. Exact first/last
centers and counts are recorded, rather than assuming decimal bounds fall on the
analysis grid.

## Original-probe findings

At studio color +7, body gain .5, bite .03, level .8, velocity .65 and pressure .6:

- Isolated F-sharp3 (MIDI 54) sustain has about 99.87% pitched, .034% body and
  .096% bite of summed **instrument stem powers**. Body/pitched is -34.68 dB;
  bite/pitched is -30.18 dB. The body/string cross term is not included in these
  percentages and is reported separately.
- E3 (MIDI 52) body self-power share grows from .59% early to 2.01% in sustain.
  Its constructive body/string cross power is about 14.9% of summed four-stem
  powers in sustain. A small self-power fraction can still influence the mix.
- Contiguous E3 into F-sharp3 yields about .33% body self power in the latter's
  early region, versus .03% in isolation. Previous drive matters. Detache here
  means contiguous on-string notes, not a note following a quiet gap.
- At F-sharp3, body gain 0–1 and bite 0–.06 move sustained dry 180 Hz share only
  between 26.38% and 26.52%. The same sweep moves the 720 Hz share between 22.54%
  and 23.87%. These gain controls alone have limited leverage in this example.
- Rerendering color +7 / 0 / -7 gives dry 180 Hz shares 26.49% / 38.19% / 50.21%
  and 720 Hz shares 23.20% / 16.56% / 10.99%. These are controlled original-note
  responses, not fitted settings or a recommendation to replace the preset.
- Pressure .3 / .6 / .9 changes level but leaves these layer ratios and band
  shares essentially unchanged. Current pressure scales pitched and bite drive
  together; it does not yet model a separate pressure-dependent spectral effect.
- Three seeds at F-sharp3 give sustained bite/pitched ratios within about .04 dB.
  This is a local stochastic check, not a universal noise model.

Room comb filtering changes master shares, so the figures above deliberately
refer to the dry instrument. Full master results remain in the report.

## Modeling implications

The useful forward model separates excitation amplitude, excitation spectrum and
bite drive while preserving passive body/room state. Let the body respond to
pitch, changing drive and previous notes; its energy ratio is an outcome. A fixed
body percentage or a per-note body fade would discard that history or attenuate
existing resonance. A changing body ratio alone does not establish that a new
time-varying body gain is needed.

Before adding controls, test the existing excitation-color response across pitches,
dynamics and actual musical contexts. Color currently affects level as well as
spectral shape, so any future tonal contour must be checked alongside the intended
amplitude contour. Pitch-specific resonator behavior and excitation harmonics may
need separate adjustments. Noise changes should address measured bite behavior,
not compensate for pitched-harmonic imbalance.

Static gain counterfactuals are exact here because body gain and bite are
feed-forward multipliers without feedback into their state. Apply a gain vector
to both sides of the measured Gram matrix. The command checks this against an
actual doubled-gain rerender. The prediction excludes room; a changed instrument
must also change the room drive. Sample-varying gain curves require sample-domain
processing/rerendering: inserting a changing gain into successive FFT matrices is
not generally exact when it varies within a window.

The mixed listening reference cannot identify hidden pitched/body/bite ratios.
Use it only for qualified mixed-spectrum observations. Develop and validate
control relationships with original, isolated probes; retain the
[matched-register technique](register-matched-spectral-comparison.md) and inspect
per-note changes rather than relying on cancelling signed averages.

## Verification and review

`tests/test_bowed_layer_balance.py` covers cancellation, reinforcement, analytic
counterfactuals against direct sample mixing, silent/below-gate ratios, body-only
tails, output gain invariance and serialized/context probe planning. Full probes
verify sample and spectral reconstruction plus a real gain rerender.

An independent source reviewer inspected the script, tests, report and matrix
files against the runtime graph. No substantive correctness findings remained.
Two minor review suggestions were accepted: report exact phase bounds and explain
that averaging phase matrices retains mean-square units. No synthesis algorithm,
default parameter, performance model or waveform pin was changed.

The proposed object-model decomposition is described in
[expressive instrument components](expressive-instrument-components.md).
