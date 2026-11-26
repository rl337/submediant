# Luthier bowed experiment results

Run: `build/luthier-bowed-experiments-v1`. Audited report:
`build/luthier-bowed-experiments-report-v2`. Frozen-score component replay:
`build/luthier-bowed-components-v1`. These are previously examined development
recordings; no fresh confirmation or production promotion is claimed.

All three fits froze before evaluation. Local fitting used 231 clips and evaluated
436 nontraining clips; primary clean summaries retain 105 Iowa and 283 unretuned
TinySOL observations. Dynamic fitting used 156 clips in complete triplets; its
nontraining contrast result uses 78 complete triplets, alongside 49 additional
unprocessed notes used only for spectral diagnostics. Reference pitch/amplitude
controls and pitch-tracking fallbacks were inherited unchanged.

## Localized source correction

All six family/source fits selected floor 0.24, mixture 1: the strongest tested
localized setting. Target harmonic deficits shrink, particularly viola H8:
its TinySOL median deficit changes from −36.18 to −16.91 dB over 46 eligible notes.
Violin H8 changes −17.26 to −15.48 dB over 59 notes; cello H9 changes −17.35 to
−11.09 dB over 55 notes. These use this run's masks and reference-share threshold;
counts need not match older diagnostic masks.

However, registered-weight TinySOL harmonic error only changes 37.625→37.573 for
violin, 30.569→30.455 for viola, and 33.250→33.180 for cello (0–100 Hellinger).
The prior broad cello source remains better at 32.447. The prior source-only fits
for violin/viola selected zero broad coupling, so their plotted broad arms equal
baseline. A narrow missing harmonic is real but does not explain most total error.
These boundary settings are not continuous optima. Keep the practical incumbents.

## Dynamic refinement

Viola and cello retain their exact incumbent bundles. Violin selects pp rolloff
1.5, mf 1.2 and its incumbent ff model. Its registered-weight nontraining fine
Hellinger improves slightly, 41.830→41.681, but median error worsens 36.903→37.730
and per-triplet contrast MSE worsens 0.01208→0.01364. Thus the training guard did
not generalize uniformly. Retain the incumbent violin bundle; do not portray the
small weighted average gain as an across-note improvement.

## Texture

All three independent fits select color −4, clone amplitude 0.5 and rate 200 Hz,
at tested boundaries. Conditional validation loss improves:

- Violin: 0.8182→0.7678; constant-proxy control 0.7504.
- Viola: 0.9039→0.6435; constant-proxy control 0.5428.
- Cello: 0.6470→0.5361; constant-proxy control 0.4814.

The constant proxy wins this criterion in all three recordings without refitting,
so the present event timing is not supported as the cause of the benefit. This
does not disprove event-driven bite in real instruments. Mean-cycle controls have
similar added power but losses close to baseline, indicating that rapid modulation
matters beyond simply adding average level.

Normalized full-spectrum Hellinger tells a more restrained story: violin
32.593→32.665, viola 37.341→36.763, cello 36.170→36.175. The large conditional-loss
improvements are dominated by its historical fixed-band log-power term, not a
large improvement in energy-weighted spectral shape. Replayed intermittency terms
are mostly unchanged; some interior/low-bite envelope terms worsen. Quiet-band
sideband energy can improve that legacy term substantially while changing little
overall energy. This is not evidence that the missing resonant-body sound is fixed.

Retain the candidates as experiments. Before expanding the texture search, register
a new objective with explicit full-spectrum/percentile and non-bite guards, and
compare persistent versus event-driven modulation and fixed-Hz versus
pitch-relative sidebands. Use independent performances when available. Do not
silently replace the historical objective or select new parameters from these
validation results. Geometry and recording-chain uncertainties remain unresolved.

## Evidence and playback

All original experiment artifacts pass their hash audit. Selected phrases replay
exactly through the native studio at 137-frame blocks. The full regression suite
ran 810 tests with four skips; two added report-math tests also passed, followed
by all 12 Luthier-specific tests after final CLI routing changes.

The [protocol guide](luthier-bowed-experiments.md) documents the methods and
commands. `experiment-report` emits the comparison plot and both medians and
registered-weight aggregates. `experiment-components` rerenders frozen selections,
checks exact conditional-score replay and records every window's component terms.

Texture auditions are under `build/luthier-bowed-experiments-v1/texture/<family>/comparison.wav`:
reference, neutral, selected event texture, constant proxy, mean cycle. Common
headroom is shared. Dynamic auditions under `dynamic/auditions/` contain reference,
incumbent, selected, with pp/mf/ff inside each arm; common and triplet-level-matched
versions preserve the relative dynamics. No listening preference is inferred from
the numerical results alone.
