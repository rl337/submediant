# Batch 31 · String and tube evidence audit

These are qualification decisions. The arithmetic checks below test
whether the cited records can answer the original questions. They do
not fit a model or score an earlier failure. All five remain open.

## REF10 · Which bow experiments are traceable?

[Two conflicting page ranges](luthier2-bow-recovery.md#ref10-remains-open)
refer to Part 2. The [Pajupilli bibliography](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/research/cello.md#L736-L743)
now leads to two distinct Cambridge records,
[261228](https://www.repository.cam.ac.uk/handle/1810/261228) and
[261227](https://www.repository.cam.ac.uk/handle/1810/261227).
Confirm part, DOI and pages on each title page before choosing between
them. The [ribbon notes](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/research/bow_width.md#L11-L22)
cite Pitteroff through other authors. Their most useful experimental
lead is variation of bow distance divided by speaking length at .045
and .057. For a finite-width benchmark record which edge slips first
and the edge-to-edge time, controlling tilt, distance and load.
[The reported 167 to 152 µs range](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/research/bow_width.md#L205-L217)
is a numerical variation with chosen friction randomness. Smith and
Woodhouse's temperature dependence cannot validate that spatial spread.
A thermal comparison requires friction and temperature against time,
normal load, slip history, preparation, uncertainty and reuse terms.

## REF21 · Can the separate expression input supply speed?

The [manual travel result](luthier2-bow-speed.md) stands. Inspect
instead the [automatic expression mapping](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/bowed_string.rs#L1035-L1054).
With accent zero, setting expression to .4 or .8 gives full commands
.012895 and .128160 in wave units. To reproduce these numbers use
x = (expression − .12)/.88, s = (x + √(x² + .002))/2 and speed =
.25 s^2.6. The [pre-slip gain factor](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/bowed_string.rs#L1776-L1790)
.25 + .75 (s^2.6)^.45 also changes from .44755 to .80524 when that
path is active. The command is upstream of envelope, normal-force
target and velocity smoothing. It cannot supply an isolated speed tap.

[Native note velocity](../../src/submediant/bowed_dsp.py#L155-L184)
also changes amplitude and spectral slope. The offline
[SurfaceBow](../../src/submediant/bow_return.py#L52-L81) already accepts
separate speed and load arrays. Connecting its inputs to the dry voice
without a calibrated conversion to PMS wave units would leave the
quantity being compared unknown. Require independent measurements at
the two contacts. Do not use expression to authorize RE23.

## XS02 · Is the reported linear density independent?

The [guitar table](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/research/guitars.md#L51-L81)
infers wound mass from nominal pitch and remembered tension. Substituting
that mass in the tension equation simply recovers the input. There is
a separate [plain G3 lead](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/research/guitars.md#L536-L541).
At the quoted .629 m, .0011 kg/m and 69.4 N, √(T/μ)/(2L) gives
199.665 Hz, 32.08 cents above 196 Hz. Resolving 196 Hz would require
about 1.14 g/m, consistent with coarse rounding. That difference
cannot identify bending stiffness. The [cello set](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/research/cello.md#L35-L52)
lists masses and losses but supplies neither the paired guitar samples
nor independent stopped decays. Preserve measured precision and record
remounts when qualifying plain and wound pairs.

## XS23 · Which wolf reference is independent?

[PMS](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/bowed_string.rs#L113-L132)
cites a player-held cello at 175.1 Hz and Q = 13.4. This implies a
nominal bandwidth of about 13.1 Hz. It supplies neither the amplitude
nor the phase of the bridge impedance. [Its regression check](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/bowed_string.rs#L3488-L3491)
asserts those same constants. The [coupling code](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/bowed_string.rs#L2416-L2438)
also scales the bridge path by wear. Record that value separately.

[Other reports](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/research/cello.md#L201-L222)
describe a split peak near 155 Hz on another cello and notes around
173–174.6 Hz. The [ISMA paper](https://www.conforg.fr/isma2014/cdrom/data/articles/000010.pdf)
and the JASA table cited in code must be traced independently. Do
not mix instruments or infer the envelope rate from pole width.
Require identified complex mobility, stop and support conditions,
calibrated steady bow force and speed, and an independently clocked
envelope for that cello before RE48.

## XK16 · Is a strike label independent of the partials?

The [tube survey](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/research/tubular_bells.md#L86-L104)
has four sample columns. Three supply a lowest partial. All four
normalize their fourth partial to exactly 2 by construction. The fifth
ranges from 2.932 to 2.970. None therefore supplies an independent
strike-pitch judgment. The church-tube aggregate lacks the required
per-tube lowest frequency and pairing. The [source list](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/research/tubular_bells.md#L698-L700)
describes 233 tubes while the table describes 217. Verify selection
and identifiers before pooling. Require independent listener labels
with explicit octave treatment and uncertainty for each identified
tube. Never use a label computed from P4–P6 to judge that estimator.

## Access and provenance

Checked Git blob IDs of Pajupilli's Apache-2.0 notes at the links above
against tree 066976b4340ef19eb4c53dccdb098b36f41644bf.

| File under research | Git blob |
|---|---|
| bow_width.md | 1b344fb868a9fe6d0cf5c1ee59be85b1a55044af |
| cello.md | b40ebb44efc8febe4201d78f33c6effd2c27e1be |
| guitars.md | 02b9d865b62d5470431e699ad48e23c83d77499f |
| tubular_bells.md | 0f5745ee112aef8e6c240f6867e8bd7b357184d1 |

PMS was inspected at e788369a3627d0229de073af0173968975e3efc7
(MIT or Apache 2.0). Project licensing does not establish permission
to redistribute the measurements cited in those projects. The network
tunnel returned HTTP 403 for the Cambridge records, Crossref query,
[Galluzzo](https://www.repository.cam.ac.uk/handle/1810/244810),
[Paté et al.](https://www.lam.jussieu.fr/Membres/LeCarrou/Articles/A8_Pate_PredictingDecayTime.pdf),
[Lampis et al.](https://pub.mdw.ac.at/pubmdw/publication/50841b67-c7f9-43fa-b05d-8314c1edd2c1/pdf),
the ISMA paper, [Euphonics](https://euphonics.org/9-4-chasing-the-wolf/)
and the [Hibbert survey](https://www.hibberts.co.uk/tubular-bells/) and
[mode notes](https://www.hibberts.co.uk/modes-of-vibration-of-a-tubular-bell/).
These access results say nothing about whether the publications are
publicly available elsewhere.
