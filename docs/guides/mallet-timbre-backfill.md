# Native xylophone and marimba timbre backfill

The shared diagnostics have been applied to all 38 packaged xylophone note/mallet
pairs (F4–B5, hardrubber and rosewood) and all 24 packaged marimba notes (C3–B4,
yarn). Every native response passed its existing runtime hash pin. These are
retrospective comparisons with already-examined recordings, not new holdouts.

Run `python3 scripts/instrument_study.py timbre audit-mallets`. The completed
`build/mallet-timbre-v4` contains an exclusive registration, source archive,
per-note report, per-band and register summaries, and a hashed completion record.
The script verifies original source archives, frozen models, recording hashes and
packaged profile identities. It renders native kernels without fitting, retuning
or gain normalization. Xylophone observations remain 500 ms; marimba observations
remain two seconds. Coverage percentages across these scopes are not directly
comparable. Earlier exploratory audit outputs are retained.

## Findings

Marimba attack centroid is close in this metric: median native-minus-reference
difference −8.4 Hz across 24 notes. This is not perceptual equivalence. Fundamental
band decay is slower in 20/24 notes, with median paired slope difference
+9.5 dB/s. The second band is slower in 14/17 qualifying pairs; the third is
slower in all nine qualifying pairs (out of 24 requested). The lowest notes'
packaged upper-mode envelopes are near their three-second T60 bound, consistent
with the native band slopes near −20 dB/s. Reference band slopes are observations,
not identified physical damping constants.

The fixed 40–120 ms frame-center sensitivity (40 ms Hann windows extend 20 ms
on either side of each center) retains only bands meeting the same energy/drop
and fit-quality gates. At MIDI 52, both upper neighborhoods qualify: reference
slopes are about −98/−286 dB/s, while native slopes are about −39/−39 dB/s.
Thus at least this upper-band mismatch persists on a shared time interval rather
than arising solely from different post-peak fit intervals. Slow fundamentals and
some fast upper decays cannot meet the short-window gates; unavailable results
are retained, not scored as matches.

Xylophone brightness depends on mallet and register. All seven lower-register
hardrubber notes have lower attack centroids than their references (median
difference −759 Hz); upper-register differences have mixed signs. Rosewood
differences also have mixed signs, with 13/19 higher native centroids overall.
The report includes centroid/f0 differences, ranges and sign counts so absolute
Hz averages do not conceal register dependence. Fundamental decay qualifies in
all 19 notes for each mallet and is slower in 12/19. No upper-band decay has a
qualifying reference/native pair under this protocol. That is an analysis coverage
gap, not proof that modes or recordings are missing.

Declared native target centers stay inside every analyzed neighborhood. Xylophone
centers use the unquantized analytic targets, not measured quantized VM pole
frequencies; marimba centers use compiled modal targets. Pitch error in
cents and distance to band boundaries are recorded separately. Center containment
does not establish reference mode identity or exclude leakage/neighboring energy.
The per-note reports retain both post-peak fit intervals and the fixed-window
sensitivity alongside the original diagnostic results.

## Outstanding modeling work

The subsequent [marimba v2 damping revision](marimba-damping-revision.md) addresses
part of the marimba discrepancy with a guarded 30% correction. The original audit
below remains v1 evidence; the xylophone findings are unchanged and still open.

1. **Marimba damping versus register:** use a separately registered experiment to
   test fundamental and upper-band decay while retaining attack/band balance as
   regression checks. Inspect boundary-hitting low-note envelopes. Preserve the
   existing model as comparator; this audit does not select a replacement.
2. **Xylophone mallet/register balance:** localize excitation and spectral-placement
   differences before proposing a global brightness correction. Inspect upper-band
   trajectories and unavailable reasons before using decay estimates to fit them.
3. **Both instruments:** retain listening comparisons and unchanged native rendering
   checks. Unknown physical dimensions, strike conditions and capture response
   prevent unique physical reconstruction. Reference dataset redistribution
   licensing remains unresolved; no source recordings are packaged or committed.

The audit itself changed neither instrument's runtime behavior nor historical
scores. Subsequent changes are tracked separately in the revision linked above.
