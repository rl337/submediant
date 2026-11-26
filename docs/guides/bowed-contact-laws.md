# Bow position and footprint scaling with matched controls

This study separates nominal stopped-length scaling of bow position from scaling
of contact footprint width. It follows the [source/body ablation](bowed-source-body-ablation.md)
and BOW-09–11, with common initial values, bounds, fitting budget and body response.

For nominal offset `s = note MIDI - open-string MIDI`, let `r = 2**(s/12)`.
The first cell digit enables `position = position0*r`; the second enables
`width = width0*r`. Disabled factors retain their open-string fractions. Thus
00 scales neither, 01 scales width only, 10 scales position only, 11 scales both.
The prescribed harmonic drive remains
`sin(pi*h*position)*sinc(h*width)/h**rolloff * exp(-damping*h*h)`, normalized by its
coefficient norm. This is not nonlinear bow friction or a continuous geometry
solution during vibrato/portamento.

All cells start at position .08, width .01, rolloff1 and damping .0005. Shared
bounds are position .04–.16, width .002–.018, rolloff .5–2, damping0–.008. The width
upper bound keeps the footprint strictly inside the string even when only width
scales and position is at its lower bound. All 192 parameter-box corners and all
supported nominal string offsets0–24 preflight before fitting.

Each family's body is frozen from the preceding study's training-fitted00 model:
profile, modes, scale, body gain, color and contact-noise amount are unchanged.
Results are therefore conditional on that body, previously fitted with the naive
source, not rankings over every possible body. Four active parameters receive six
complete coordinate sweeps (.20,.10,.06,.03,.015,.005 of each interval), at most49
unique objective evaluations per arm. All twelve source fits share the same31
qualified Iowa training recordings, weights and objective. They freeze together
before scoring. Prior four-cell contrasts and refitted contrasts remain separate.
Historical models retain distinct labels because their priors/bounds/body search
differed. All previously examined validation remains retrospective.

Pizzicato uses one fixed .18 relative pluck position and is independent of all four
fitted source parameters and both switches. Actual PCM must match exactly across
all eight prior/fitted cells for every qualified pizzicato recording. It is an
invariance diagnostic, not learned plucking performance. Older model playback and
historical per-recording errors must replay unchanged.

The analysis reports common-weight simple effects and interaction, plus separate
metadata groups for dynamics, string, nominal stopped register, retuning flag,
instance and official fold. These are diagnostic strata, not additional optimizer
inputs or independent replications. Instance and string are redundant in this
selected TinySOL corpus; official folds are retained although this experiment
uses its declared whole-pitch partition.

## Commands

```sh
python3 scripts/instrument_study.py bowed-contact metadata build/bowed-corpus-expansion-v1 build/bowed-tinysol-catalog-v2 build/bowed-ablation-v1 build/bowed-metadata-audit-v5
python3 scripts/instrument_study.py bowed-contact register build/bowed-ablation-v1 build/bowed-metadata-audit-v5 build/bowed-contact-v1
python3 scripts/instrument_study.py bowed-contact fit build/bowed-contact-v1
python3 scripts/instrument_study.py bowed-contact evaluate build/bowed-contact-v1
python3 scripts/instrument_study.py bowed-contact summary build/bowed-contact-v1
python3 scripts/instrument_study.py bowed-contact audition build/bowed-contact-v1 build/georgia-bowed-contact-v1
```

Use fresh output directories. The source archive and metadata inputs are pinned
before audio fitting. `summary` audits hashes, budgets, common weights and freeze
boundaries. `tests/test_bowed_contact.py` covers analytic mixed laws, matched
endpoint oracles, occupancy, immutable bodies, strict switches and injection.
`tests/runtime_bowed_contact_probe.py` replays all snapshots without filesystem
reads/offline compilation and compares expressive full-graph versus137-frame
spooling. Auditions preserve the Georgia score, expression, gains and full tails.

## Metadata coverage and modeling implications

The companion [metadata audit](bowed-corpus-metadata.md) inventories every published
field and accessible embedded annotation in the registered bowed corpus. No
published numerical bow-position or footprint metadata was found. Those controls
are latent effective hypotheses, not recovered measurements. Known dynamics and
string labels reveal modeling gaps; recording-chain metadata belongs to the
observation comparison rather than silently becoming instrument resonances.

## Verification of the registered implementation

The final implementation ran690 tests with four skips. All30 saved snapshots
(twelve priors, twelve fits, six historical references) replayed deterministically
without filesystem reads or offline compilation during DSP, and matched complete
expressive graph rendering against137-frame spooling. The fixed bodies were
checked unchanged for every fitted model. Metadata audit v5 is pinned in the
protocol, including its script, raw pages/CSV, completed parent study and file
inventory. No reserved sample was opened by the metadata audit or fitting.

The switches act on **fractions of the sounding string length**. Enabling one
holds its corresponding absolute distance/footprint fixed while the string is
stopped shorter; disabling it holds the relative fraction fixed. “Width” here is
the effective longitudinal excitation footprint, not a measured bow-hair ribbon
width. Neither behavior is asserted to describe the recorded player's motion.

## Completed v1 results

The run scored846 qualified recordings with146 unchanged rejections. All525
new-cell pizzicato comparisons were sample-exact, and both historical references
replayed per-recording losses within1e-14. The completion audit verified hashes,
common training weights, call caps and the freeze boundary. The source-only fits
used33–43 unique objective evaluations per cell.

For **refitted arco evaluation**, percentages below use the matched fitted00
model's loss as denominator. The order is **width only (01), position only (10),
both (11)**; negative means lower error:

- Iowa violin (26 recordings): **+0.65%, +12.39%, +12.37%**.
- Iowa viola (29): **−1.46%, −5.48%, −5.51%**.
- Iowa cello (26): **−2.20%, −7.80%, −7.47%**.
- TinySOL violin (87): **+0.19%, +1.97%, +1.89%**.
- TinySOL viola (89): **−0.97%, +11.30%, +11.29%**.
- TinySOL cello (84): **−0.94%, +3.32%, +3.72%**.

Position scaling is the larger effect in this bounded comparison. Width-only
changes are smaller, and adding width scaling to position scaling changes loss by
at most0.40% of the common baseline across these six overall groups. This does
not establish that contact width is physically unimportant: its source-spectrum
effect can trade against fitted damping/rolloff and base width. The fitted width
is not an independently identified measurement. Cello's width-only fit reaches
the zero-damping bound; all other selected active parameters are interior.

At the common **unfitted prior**, position scaling lowers errors in every overall
family/source group (17.65–50.18%). Refitting substantially changes that picture.
Prior and fitted effects have different denominators and must not be combined
into one claimed improvement. These results are conditional on the fixed body,
common parameter box, starting point, finite search and Iowa ff training set.

Metadata-stratified diagnostics reveal useful differences. For Iowa violin,
position-only refitting changes error by−1.54% in offsets1–7 (8 recordings) but
+34.04% in offsets13–24 (10 recordings). TinySOL viola position-only penalties are
+6.13% pp (30 recordings), +12.43% mf (30), +17.17% ff (29); the transfer problem
is not confined to quiet notes. These are descriptive grouped errors, not
independent replications or causal proof of a player's behavior. Open-string
prior laws coincide because the length ratio is1; fitted open-string differences
come from the newly fitted coefficients, not direct scaling at an open note.

The next priorities remain recorded dynamics and string-specific source response,
and a separately registered test of more flexible contact behavior. Do not infer
bow force or actual bow position from the categorical labels or this fit. Keep
recording-chain differences, stereo downmix and the unidentified TinySOL specimens
explicit. No native instrument or hierarchy entry was replaced.

`analysis.json` contains absolute effects and all strata; `comparison-summary.json`
is a derivative bound to its hash and explicitly declares each percentage
denominator. Historical protocol limitations are retained cumulatively as
provenance; the current experiment holds body, starting values and bounds fixed,
unlike the earlier source/body package comparison.

## Auditions

All four fitted Georgia ensembles and the original baseline completed. Each
preserves1,101 notes, resolved expression and fixed mixer gains. The original WAV
replays exactly; every version is unclipped and has a complete zero tail. The new
candidates last237.117875seconds. Their peaks are0.304 (00),0.282 (01),0.322 (10),
0.321 (11); these are equal-mixer comparisons without loudness normalization.

- [Neither contact fraction scales](../../build/georgia-bowed-contact-v1/fit00.wav)
- [Width fraction scales only](../../build/georgia-bowed-contact-v1/fit01.wav)
- [Position fraction scales only](../../build/georgia-bowed-contact-v1/fit10.wav)
- [Both fractions scale](../../build/georgia-bowed-contact-v1/fit11.wav)
