# Luthier bowed experiments

These are three related experiments, not a single promoted compound instrument.
All candidates use frozen observed amplitude/pitch controls; pressure and geometry
remain hypotheses. The corpus and URMP phrases have already informed prior work,
so nontraining results are development validation, not fresh confirmation.

## Localized source correction

On the original source law, only harmonics with absolute sine coupling below a
floor change. Floors are 0.08, 0.16 and 0.24, with mixtures 0.25, 0.5 and 1. The
corrected magnitude is `sqrt(sine² + mix * max(floor² - sine², 0))`; negative signs
are preserved and exact zero uses positive phase. The original normalization
denominator remains, preserving every unaffected coefficient exactly. Source
energy can increase; it is not a constant-power correction.

The baseline and historical broad correction are separate comparators. Selection
chooses the lowest inherited harmonic-share error among baseline/local candidates
whose full-spectrum shape loss does not exceed baseline. This is the best feasible
localized candidate, not necessarily the best source model overall. Fit/evaluation
roles and source separation come from the completed matched study.

## Finer dynamics

Each dynamic gets the exact prior incumbent plus localized-source candidates with
rolloffs from 0.6 through 1.8 in steps of 0.1 and the exact incumbent rolloff. Damping
uses the incumbent's per-dynamic coefficient. The full incumbent bundle remains
selectable, including its differing coupling coefficients.

The new versioned objective is full-spectrum squared Hellinger distance:
`0.5 * sum((sqrt(reference/sum(reference)) - sqrt(model/sum(model)))²)`.
It uses complete 8192-frame symmetric Hann windows, 2048-frame hops inside
200–900 ms at 24 kHz, per-window demeaning and one-sided powers, then mean power.
Within each dynamic, existing string/pitch/repeat weights are retained; the three
dynamics receive equal weight. All incumbent scores are recomputed under this
objective. Historical harmonic metrics remain diagnostics.

Choose minimum shape loss subject to both shape and mean per-triplet squared
ff-minus-pp upper-energy-share error being no worse than the incumbent. The upper
region begins at 4.5 times each qualified note's fundamental. Store every bundle
and the Pareto frontier. Percentile diagnostics share one partition derived from
the pooled normalized reference spectra of a complete triplet. Incomplete groups
retain per-recording diagnostics but do not enter the contrast score.

Low/middle/high auditions contain reference, incumbent, selected; each arm plays
pp, mf, ff. Common-gain and separately labeled triplet-level-matched files preserve
within-triplet dynamic relationships. No per-note loudness normalization is used.

## Event-driven texture

Keep the original independently fitted URMP seeds and frozen note-group splits,
AM/pitch, contact evidence and evaluation windows. No transfer from the isolated
note experiments is assumed. Color strengths -4, 0, 4 and 8 combine with clone
gains 0.2, 0.35 and 0.5 and rates 40, 80, 120, 160 and 200 Hz, plus neutral and
color-only arms: 64 candidates per recording. Gate boost is fixed at 3.

Native pressure and amplitude controls remain unchanged. The bounded reference
contact proxy adds `color * log2(1 + 0.5 * gate)` to source color, and an additive
pitched-drive copy is modulated before passive resonance. Independent contact
noise is unchanged. This is an effective texture response, not identified bow
pressure. No Gaussian-noise component is introduced.

Select on the existing conditional texture objective with its harmonic and
low-bite guards. That historical fixed-band fitting objective is unchanged;
new reference-percentile reports accompany it. Constant-proxy and mean-cycle
controls are evaluated without refitting. The constant proxy matches boosted
event-gate RMS over the same valid note intervals with the same edges. Record
actual waveform energy too: equal gate RMS need not yield equal audio energy.

Each family gets a phrase audition ordered reference, neutral, selected,
constant-proxy, mean-cycle. Common gain is shared across all arms. Individual
window diagnostics retain attack, interior-texture and low-bite strata. Exact
neutral, silence, pizzicato, coefficient, serialization and block tests accompany
the opt-in source. Selected phrases also undergo 137-frame native studio replay.

## Limits

Unknown sample dimensions, recording chains and unresolved corpus permissions
are inherited explicitly from the parent protocols. These experiments do not
reclassify licenses or establish universal bow laws. Source archives, frozen
selections and artifacts are hash checked. A new objective or expanded grid needs
a new registered run; evaluation results must not silently enlarge this search.

## Audited report

```sh
python3 scripts/instrument_study.py luthier experiment-report build/luthier-bowed-experiments-v1 build/luthier-bowed-experiments-report-v1
```

The report preserves the completed experiment, pins its completion manifest and
writes a new JSON report plus comparison plot. It exposes texture strata, added
power, gate-RMS controls and level-independent fine-spectrum Hellinger distance,
recovered from the per-bin discrepancy accumulated by the percentile analyzer.
This does not replace the frozen candidate-selection objective or select a winner
from validation results.

Use `luthier experiment-components <run> <new-output>` to replay frozen conditional
scores and emit per-window term breakdowns plus targeted harmonic deficits.
See [the first results](luthier-bowed-experiment-results.md) for interpretation.
