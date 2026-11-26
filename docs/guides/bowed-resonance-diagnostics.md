# Persistent bowed discrepancies and matched-reference variability

Use this report-only workflow to distinguish a recurring model discrepancy from
note-edge effects and differences between reference instruments/recording sessions.
It does not optimize or promote a model. Existing synthesis and objectives remain
unchanged. The 2026-11-24 run analyzed all 771 previously qualified arco recordings
from the earlier position study, plus the three existing URMP phrase comparisons.
Reserved audio was not opened. These are retrospective diagnostics, not new test data.

## Commands

```sh
python3 scripts/instrument_study.py bowed-resonance prepare build/bowed-position-v1 build/bowed-texture-v1 build/bowed-resonance-many-v1
python3 scripts/instrument_study.py bowed-resonance analyze build/bowed-resonance-many-v1
python3 scripts/instrument_study.py bowed-resonance summarize build/bowed-resonance-many-v1
python3 scripts/instrument_study.py bowed-resonance finalize build/bowed-resonance-many-v1
python3 scripts/instrument_study.py bowed-resonance match build/bowed-resonance-many-v1 build/bowed-matched-reference-v1
python3 scripts/instrument_study.py bowed-resonance events build/reference-energy-bands-v1 build/bowed-texture-v1 build/bow-bite-v2 build/bowed-resonance-events-v1
python3 scripts/instrument_study.py bowed-resonance findings build/bowed-resonance-many-v1 build/bowed-matched-reference-v1 build/bowed-resonance-events-v1 build/bowed-resonance-findings-v1.json
python3 scripts/instrument_study.py bowed-resonance audit build/bowed-resonance-many-v1
python3 scripts/instrument_study.py bowed-resonance audit build/bowed-matched-reference-v1
python3 scripts/instrument_study.py bowed-resonance audit build/bowed-resonance-events-v1
```

Use new directories for a new run. Registration pins inputs, selected inventory,
model snapshots, preprocessing and source archive before analysis. Completed sample
and report artifacts are hashed. Later reference-control/event stages have separate
source snapshots and completion manifests; historical evidence stays intact.

The reusable services are `ResonanceAnalyzer`/`ResonanceConfig` and
`MatchedReferenceAnalyzer`/`MatchedReferenceConfig`, with immutable options and
implementation hooks. Tests cover gain/polarity invariance, attack-only texture,
silent model windows, harmonic-order notches at different pitches, shared masks,
tuning/vibrato sensitivity, complementary energy and actual Config substitution.

## What was measured

The six family/source groups contain violin Iowa54/TinySOL192, viola68/205 and
cello58/194 recordings. Existing onset/F0 qualification is reproduced exactly.
Each frozen Contact model is given the recorded string, nominal pitch, labeled
dynamic and a constant bend to the qualified measured F0 (at most50 cents).
Automatic editorial expression is disabled; pp/mf/ff velocity proxies remain
.35/.6/.8. This is pitch-conditioned diagnosis, not replay of an old fitting score.

Sustained spectra use five complete 8192-frame symmetric Hann windows at24 kHz,
2048-frame hop, per-window demeaning and one-sided Parseval powers. Their union is
200–882.67ms of the one-second clip: 682.67ms unique support, not five independent
samples. Bin spacing is2.93Hz; Hann main-lobe width limits actual resolution.
Mean spectra are independently normalized for shape; raw waveform RMS ratios remain
separate. The reference-only percentile view is retained alongside narrower common
absolute bands and common paired harmonic masks. Model and reference share masks
covering the measured pitch range plus two-bin allowance. Unresolved harmonics
remain explicit. Ratios require at least0.1% reference energy in the region.

Short-window event comparisons use1024-frame windows and256-frame hops for both
attack and interior. A single whole-observation RMS gain is held fixed for the
energy/error view; independently normalized window shapes are a separate view.
Weak spectra are not normalized into invented shape observations. Silent model
windows still contribute fixed-gain mismatch. Short- and long-window numerical
scores cannot be interchanged. Isolated one-second clips do not establish release
behavior; URMP offset-edge regions are not identified free-decay tails.

Body-disabled comparisons subtract the actual final-sum body stem, after proving
`out = level * (pitched + body + bite)` to2e-14. Fixed-gain and independently
renormalized shape changes are retained separately. This tests the implemented
body contribution, not whether a different body response would be beneficial.

## Reference-to-reference control

There are136 unique Iowa–TinySOL pairs:41 violin,50 viola,45 cello. They match
family, nominal pitch, physical string, arco and ff. TinySOL digitally retuned or
resampled rows are excluded from this primary comparison. No approximate matching,
waveform retuning or target selection by measured error is performed.

A jointly defined relative harmonic support is applied to both references and
both pitch-conditioned model renders. Energy outside resolved harmonics goes into
an unassigned complement bucket, including higher/unresolved harmonics and other
energy. It is not labeled noise. Harmonic-order mask width accounts for both
references' qualified F0 spread and the FFT resolution allowance. Overlapping or
out-of-band harmonics are unresolved. Native frequency resolution still differs
slightly in harmonic units. Full DC–Nyquist energy remains accounted for.

The primary distance is100 times Hellinger distance of the energy-share vectors,
with range0–100. This is symmetric, unlike a reference-normalized error percentage.
The coarse absolute-band distance is a secondary view, retaining fixed-frequency
coloration. Results are also stratified by4–7,8–15 or16 resolved harmonics; the small
highest-register strata should not be generalized from their two pairs per family.

Median reference/reference distances are43.33 violin,39.19 viola,39.53 cello.
Median model/Iowa distances are33.10,24.71,26.61; model/TinySOL distances are44.63,
38.22,37.50. This is substantial matched-reference variability, not a universal
error floor. The current seeds exactly match the earlier position study's fitted
models, whose shared parameters were fitted on31 Iowa recordings. Closeness to
Iowa is therefore unsurprising; this does not establish a nonexistent averaged
instrument or successful unseen-source validation.

A synthetic identical-envelope control at220 versus222Hz gives0.497 distance;
adding modest5Hz vibrato gives2.603. This quantifies a residual measurement bias,
not a universal tolerance. Matched real distances are much larger. ff categories
are not calibrated bow forces; specimens, players, radiation and recording chains
remain different.

## Findings and ranked explanations

1. **A source-law notch is the strongest specific model hypothesis.** In matched
   pairs where the harmonic is measurable in both references, violin H8 is more
   than3dB deficient against both in28/28 pairs; H9 in20/20. Viola H8 is deficient
   in22/22, with median shape deficits33.33dB/Iowa and36.61dB/TinySOL. Cello H9 is
   deficient in26/26. The current `BowedContactSource` multiplies harmonics by
   `sin(pi * harmonic * bow_fraction)`. Its frozen fractions .1172/.1244/.107
   place deep dips at these exact harmonic orders. Their frequency moves with
   pitch, so adding a fixed-frequency body resonance is unlikely to address the
   whole pattern. This supports testing the source coupling law; it does not yet
   validate a replacement friction model.

2. **Dynamic spectral response is missing or too weak.** Exact unprocessed TinySOL
   pp/mf/ff triplets match pitch, string, instance label, technique and processing
   status:43 violin,42 viola,45 cello. Median reference ff-minus-pp share above4F0
   rises by11.32,5.74,6.59 percentage points; model changes are−0.39,+0.11,+0.22.
   Reference increases occur in91%,90%,96% of these groups. Dynamic labels do not
   identify pressure, but this is evidence against representing dynamic changes
   mostly through amplitude. Small F0 differences and the4F0 threshold also
   affect these descriptive shares.

3. **Attack/contact errors coexist with persistent shape errors.** At the same
   short-window resolution, isolated attacks are worse than interiors in64–98%
   of recordings across the six groups. In URMP, selected-model attacks exceed
   interiors by median4.91/5.16/8.81 shape points across59/29/15 paired notes.
   Sustained harmonic deficits remain, so the issue is not exclusively event
   driven. High-versus-low spectral-bite comparisons have only5/8/4 paired notes,
   mixed results and circular spectral tagging: they cannot establish bow force.

4. **Body/bridge/radiation and recording response remain plausible secondary
   explanations.** Removing the current body changes median normalized shape error
   by no more than0.12 points in any family/source group. That describes the typical
   score effect, not absence of real body resonances or localized body effects
   (see the sensitivity checks below).
   Its feed is low-passed at1kHz and its highest modes are1921.5/1568/533.2Hz.
   A richer bridge/body response is physically plausible, but the present evidence
   favors first separating excitation defects from source-specific coloration.

The physical motivation for a bridge/body alternative is the measured coupling
behind violin formants, described by [Woodhouse](https://euphonics.org/5-3-signature-modes-and-formants/).
His [bowed-string discussion](https://euphonics.org/9-2-beyond-helmholtz/) also shows
that string losses and bow interaction affect harmonic balance. These are candidate
mechanisms, not identification of our recordings' construction or bow parameters.

The next experiment should compare alternative excitation laws with frozen body
parameters and separate source groups, then add dynamic response using matched
triplets. Future fits should distinguish shared physical laws from specimen,
string/setup, performance and recording parameters. Do not make the common model
absorb every source difference through one averaged spectrum. Evaluate common
improvements against both references, while retaining source-specific outcomes.

Iowa's documented permission, TinySOL CC BY4.0 and URMP CC0 evidence remain in the
parent acquisition records. No raw corpus redistribution is added. Actual string
properties, bow force/speed/position and specimen geometry remain unmeasured.

## Sensitivity checks from review

```sh
python3 scripts/instrument_study.py bowed-resonance sensitivity build/bowed-resonance-many-v1 build/bowed-matched-reference-v1 build/bowed-resonance-sensitivity-v1.json
```

The4F0 boundary cuts through H4's spectral peak. Moving it between harmonics to
4.5F0 preserves the dynamic finding: median reference ff-minus-pp increases are
10.14/6.10/6.42 percentage points for violin/viola/cello, while corresponding model
changes are only0.0085/0.0086/0.0067 points. Thus the large reference/model contrast
is not explained by splitting H4 at the threshold. The original result remains
unchanged; this is a separately pinned sensitivity report.

Matched neighboring-harmonic checks qualify the same pairs for all three orders.
For14 viola pairs, Iowa median H7/H8/H9 deficits are10.89/34.38/13.77dB; TinySOL
13.74/39.34/14.32dB. The local H8 depression is much deeper than adjacent harmonics,
consistent with a notch rather than a smooth rolloff alone. Cello and violin
neighbor comparisons likewise retain a local trough, with broader violin H8–H9
suppression. Qualification counts differ from the single-harmonic summaries.

Small median body-removal changes conceal localized effects. The95th percentile
of absolute shape-score change spans1.60–5.98 points across groups; the maximum
is8.01 points for TinySOL cello. Fixed-gain effects can also be substantial locally.
The body is not negligible on every note; the finding is only that changing its
current overall contribution does not explain the shared harmonic-order notch.

Follow-up: [source coupling and dynamic response experiments](bowed-source-response-experiment.md) test the two source-law hypotheses with the body fixed.
