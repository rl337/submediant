# Frozen-body spectral balance and texture

The first study completed in `build/luthier-spectral-balance-v1`. The
percentile-first listening report is
`build/luthier-spectral-balance-report-v1/report.html`.

The tested changes produced modest, source-dependent gains rather than a general
solution to the perceived brass-like timbre. No accepted instruments changed.

## Findings

Across 54 source/note observations, the largest normalized spectral excess within
30–3600 Hz lay near the fundamental or second harmonic in 53 cases. Iowa had
15 H1 and 12 H2 cases; TinySOL had 14 H1, 12 H2 and one H3 case. These are peak-bin
diagnostics, not integrated harmonic error totals. The excess is not confined to
a single absolute frequency. At C5, Iowa's largest excess was H1 on physical
strings 1 and 2, but H2 on string 3; TinySOL's was H2 on all three. Recorded bow
position, source model, body filtering and recording chain remain confounded.

Training selected a frequency-based diagnostic correction at strength 0.75 for
Iowa and a harmonic-order correction at strength 0.5 for TinySOL. The two filter
families have different supported degrees of freedom; winning one comparison
does not identify where the physical error originates.

On evaluation notes, harmonic-envelope distance changed as follows:

- Iowa: baseline 29.47; diagnostic balance 30.05; texture 29.47;
  balance plus texture 30.03; native excitation change 29.82.
- TinySOL: baseline 39.31; diagnostic balance 38.51; texture 39.20;
  balance plus texture 38.39; native excitation change 38.29.

Iowa's balance correction improved development distance from 31.38 to 29.67,
but did not carry over to evaluation. TinySOL's balance correction improved both
development and evaluation. Fine-spectrum evaluation error changed from 43.34 to
43.20 for TinySOL balance, while the native coefficient change slightly worsened
it to 43.43 despite improving the harmonic objective. Keep these competing metrics
visible; the harmonic score alone cannot establish the missing timbre is fixed.

The native sweep selected source rolloff/damping `(1.4, 0)` for Iowa and
`(1.1, 0)` for TinySOL. This damping is the prescribed excitation's
`exp(-damping * harmonic_number**2)` coefficient, **not body Rayleigh damping**.
Nearby small damping values have similar training losses. The coefficients are
not uniquely recovered physical measurements, and their mixed nontraining
results do not justify automatic replacement.

Both sources selected the mildest nonzero texture challenger: 40 Hz with a 0.2
clone coefficient, corresponding to about 9.1% modulation depth after removing
mean gain. This is sinusoidal fast amplitude modulation, not an impulse-like bite
or friction solver. Its tiny harmonic gains accompanied worse fine-spectrum error
on both evaluation sets. The constant-copy control reproduces baseline, so these
differences are not simply increased energy. Interaction losses are stored per
note; combined changes were never retuned on nontraining data.

The next useful investigation is equal-pitch/different-string behavior and the
existing bow-position/contact-width stopped-length laws, using shared equations.
This result does not rule out spectral balance: the diagnostic fit strongly
weights reference-dominant bins and only fits 30–3600 Hz. Weak upper partials and
other correction families remain unresolved.

## Reproduce

```sh
OPENBLAS_NUM_THREADS=1 python3 scripts/instrument_study.py luthier spectral-balance register build/luthier-violin-candidates-v1 build/luthier-spectral-balance-v1
OPENBLAS_NUM_THREADS=1 python3 scripts/instrument_study.py luthier spectral-balance run build/luthier-spectral-balance-v1
OPENBLAS_NUM_THREADS=1 python3 scripts/instrument_study.py luthier spectral-balance audit build/luthier-spectral-balance-v1
```

Use a new directory when repeating an experiment. `fit` and `evaluate` expose
separate lifecycle stages. Bodies, geometry and original performance controls
remain fixed. Reference powers average stereo channels without waveform
cancellation. The nine training pairs choose everything; the previously examined
development and evaluation pairs cannot change the selections.

The diagnostic filter uses frozen reference F0, 12 log-coordinate knots,
reference-weighted smoothed log-power ratios, a reference-only floor, declared
regularization and a ±12 dB requested coefficient cap. Unsupported coefficients
remain zero. Actual 1025-tap FIR output is scored; the requested and realized
responses, including measured overshoot, are saved per note. Zero extension and
delay compensation can produce pre-ringing; this is an offline diagnostic.

Diagnostic balance, texture and combined arms use one per-clip energy-preserving
scalar shared across all four receivers, targeting baseline energy rather than
reference energy. Uncompensated waves and scalar values remain available. Native
source candidates use one training-only recording gain per source. Neither gain
policy identifies physical efficiency or bow force.

Each listening reel contains three predeclared notes. For each note the order is
reference, baseline, balance, texture challenger, both, and native excitation.
One common display gain applies to the entire reel. The full-band diagnostics
retain excess and missing energy beyond the fitting band, and all fast-modulation
sidebands remain in the error calculation. Matched and flat controls, per-channel
attack/decay/local-energy diagnostics, source licensing and geometry limitations
are retained in the artifacts.

## Validation and report recovery

The repository suite passed 885 tests with four skips. New tests cover actual
filtering, boundary impulses, exact neutral behavior, energy conservation,
synthetic spectral redistribution, constant-copy equivalence and analytical
carrier/sideband amplitudes. Selected native source replay was bit-identical.
No realized filter exceeded the requested ±12 dB bound in this run.

The initial run finished its numerical evaluation but failed during HTML assembly:
a local report dictionary shadowed the report function. The dictionary was renamed;
the original source archive, protocol, frozen selections and failure log remain.
`scripts/luthier_balance_report_recovery.py` independently recomputed all 432 saved
arm objectives and full-spectrum diagnostics from the saved waveforms before
sealing the unchanged results. Maximum objective discrepancy was exactly zero.
The recovery manifest records archived/fixed script hashes. Historical audit uses
the archived implementation rather than asserting that the corrected live script
is byte-identical to the original.

The visual sidecar is generated by `scripts/luthier_balance_results.py` with the
study and a new report-directory argument. Both reporting helpers run as modules
with the project interpreter and `PYTHONPATH=src`.

See [Luthier](luthier.md), [the frozen violin candidates](luthier-violin-candidates.md),
and [the modeling requirements](../requirements/luthier.md).
