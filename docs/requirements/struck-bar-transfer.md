# Experimental struck-bar transfer

## Purpose and ownership

The shared response graph owns bounded synthesis. Candidate profiles own
modal-ratio priors and effective coefficients. Offline study services own fitting
and analysis; command scripts own corpus access and evidence publication. Existing
xylophone renderers, profiles and native definitions retain their behavior.

## BAR-01 — Explicit effective response

A shared response MUST declare ordered modal frequencies, signed participation
amplitudes, T60, contact-pulse policy, level, version and evidence qualification.
It MUST validate finite bounds before allocating kernels. Frequency-ratio priors
MUST remain separate from the concrete response. Tuned frequencies MUST NOT imply
known undercut mode shapes. The initial graph MUST reuse existing contact filter,
finite modal filter, sum and composite primitives; it MUST NOT claim bar–tube
coupling or material identification from effective acoustic coefficients.

## BAR-02 — Compatibility

Historical xylophone code and packaged pins MUST remain unchanged. A compatibility
adapter MUST reproduce all existing response branches, both mallets, pruning and
finite tails. New study graphs MUST have their own identities and Config-injected
renderer/analysis services. The study MUST NOT silently register a native marimba
or inherit the xylophone VM bridge's numerical acceptance domain. Explicit native
integration is governed by BAR-06 below.

## BAR-03 — Prospective evaluation

Before fitting and reserved-source decoding, a versioned protocol MUST specify
source hashes, conditions, pitch splits, preprocessing/quality gates, temporal
windows, absolute and relative bands, coverage, objective weights, candidate
initializations/bounds/budgets and validation selection. A frozen result MUST bind
protocol, code, sources, environment and every candidate. An exclusive test-access
marker MUST precede holdout decoding. Failures MUST remain explicit for all reserved
slots; retuning, replacement cohorts or reopening a trial MUST NOT be disguised as
the original untouched evaluation. Post-development registration MUST be labeled.

## BAR-04 — Reporting

Reports MUST retain optimizer/bound status, level error, band-share errors,
relative-band coverage and late-decay diagnostics. Auditions MUST use common
authored notes and gain without post-render normalization. Published source terms,
actual file format, physical-measurement gaps and the distinction between two-prior
comparison and arbitrary topology discovery MUST remain explicit. No authenticity
claim follows solely from optimizer convergence or successful graph rendering.

## BAR-05 — Effective geometry inversion

Offline geometry fitting MUST distinguish normalized shape from arbitrary metric
scaling and MUST NOT report inferred parameters as measured dimensions. Peak
assignments, missing/ambiguous slots and unexplained resonances MUST remain visible.
Expanded shape families MUST preserve prior results and keep assignment rules fixed.
Reports MUST retain starts, minima found, convergence, boundary contacts, mesh
checks and sensitivity; multiple fitting geometries MUST NOT be collapsed into a
uniqueness claim. A selected representative MUST disclose its selection policy.
Numerical verification MUST include rigid-motion preservation, analytic uniform
beam modes, eigen residuals and finer-mesh inverse recovery. Previously examined
recordings MUST be labeled in-sample; fitting their modal ratios does not establish
waveform accuracy, material identity or resonator coupling.

Acceptance: `tests/test_bar_geometry.py`, `marimba-geometry inspect/fit/audition`
and `scripts/report_marimba_geometry.py verify build/marimba-geometry-v2`.
See [effective geometry study](../inspiration/marimba-effective-geometry.md).

Acceptance: `tests/test_marimba_transfer.py`, frozen marimba protocol and the
`marimba fit/evaluate/audition` script commands. See
[study notes](../inspiration/marimba-transfer.md) and
[equipment workflow](../../.cursor/skills/equipment-studio-development/SKILL.md).

## BAR-06 — Native effective marimba

The explicit `marimba` equipment kind MUST derive from the mallet instrument
hierarchy, use the xylophone's NAVY family skin and shared ascending-pitch vertical
readout arrangement, and expose actual C3–B4 bar output signals. Skin, visibility
and layout choices MUST NOT change audio. The yarn response MUST use the frozen
24-pitch register-law model; loading or rendering MUST NOT fit parameters, access
reference recordings, import offline geometry/fitting modules or extrapolate.

Native preparation MUST verify canonical little-endian float64 response pins,
record the numerical environment and fail explicitly on a mismatch. These pins
qualify an environment; they do not assert cross-platform floating-point identity.
Config MUST own replaceable renderer/provider/factory services and preparation
options; render identity MUST include the actual resolved implementations. Each
execution MUST own immutable kernels and release its state on failure/cancellation.
Preflight MUST bound retained kernels and preparation work/temporary-cost proxies
before DSP. Cost proxies MUST NOT be described as allocator or RSS ceilings.
It MUST reject unsupported gestures and limit simultaneous attacks to two
distinct bars and natural overlapping rings to 32. Note-off MUST NOT truncate rings.

The current calibrated Bach performance MUST be deterministic. Historical
experiment PCM remains research evidence rather than a supported playback mode.
Block partitioning MUST preserve every observed signal. Reference-data licensing and missing physical
measurements MUST remain explicit; the native model is an effective response,
not a recovery of measured dimensions or a coupled bar/resonator simulation.

Acceptance: `test_marimba_equipment.py`, `test_sonic_score.py`, the installed-wheel
probe, legacy `equipment check`, and `marimba-equipment check/video/duet-video`.
Video verification MUST compare complete lossless audio with the WAV and inspect
rendered panels. Existing xylophone recipes, audio pins and behavior MUST remain
unchanged.

Marimba MUST ship one current sonic profile, without a runtime profile-version
selector or archived profiles in package data. JSON and Python construction MUST
resolve to the same current profile. Updating that profile deliberately changes
historical unversioned descriptions' sound; old results belong in experiment
archives and Git history, not permanent runtime compatibility branches. The
accepted correction changes only effective decay coefficients; frequencies,
mode strengths, contact and renderer remain unchanged. Profile identifiers and
hashes retain provenance without exposing multiple selectable instruments.

Decay revisions MUST retain frozen failed experiments and a numerical promotion
policy, distinguish development checks from fresh holdouts, and compare identical
score/gain with full natural tails. Report improvements and accepted regressions
separately; an improved decay score alone does not establish acoustic fidelity.
See [the current marimba](../guides/current-marimba.md).
