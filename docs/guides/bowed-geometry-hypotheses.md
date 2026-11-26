# Maker-informed bowed geometry

The offline geometry compiler translates an explicit dimensional hypothesis into
an existing playable bowed model. It currently changes only body-mode frequency
scale. It does not solve wooden plates, air cavities, string stiffness/tension,
material properties or bow friction. Speaking lengths are retained as evidence
but explicitly inactive. See [BOW-10](../requirements/bowed-performance.md).

## Evidence and estimates

The Iowa session pages identify a [1998 Nicolai Tambovsky violin](https://theremin.music.uiowa.edu/MISviolin2012.html),
[2001 Anton Krutz viola](https://theremin.music.uiowa.edu/MISviola2012.html), and
[1923 Charles Quenoil cello](https://theremin.music.uiowa.edu/MIScello2012.html).
Their actual dimensions have not been established. The tracked JSON descriptions
under `examples/instruments/bowed-geometry/` use these explicit approximations:

- Violin back length358mm, with authored354–360mm range. [Tarisio](https://tarisio.com/cozio-archive/property/?ID=68463)
  documents358mm for a different Tambovsky violin, circa1995.
- Viola back length406.4mm (16in), with authored393.7–419.1mm (15.5–16.5in) range.
  [K.C.Strings](https://www.youtube.com/watch?v=Z2kDRiPwmj4) documents a different
  2002 Anton Krutz16in viola. Current KRUTZ Series specifications are not assigned
  to the2001 instrument.
- Cello back length760mm, with authored750–770mm range. [Tajan](https://www.tajan.com/auction-lot/quenoil-charles-mirecourt-1878-1952-un-violonce_6F90579B96)
  documents760mm for a different Quenoil cello from1925.

These intervals are plausible modeling ranges, not measured tolerances or
statistical confidence intervals. Manufacturer reference speaking lengths from
[Pirastro](https://www.pirastro.com/public_pirastro/pages/en/Vibrating-String-Length-00001)
are325mm violin,370mm viola and690mm cello. These do not identify the recorded
string brand, gauge or setup. TinySOL's specimens remain unidentified.

## Translation

`BowedGeometryCompiler` is injected through `GeometryStudyConfig`. It produces a
complete `BowedPhysicsModel` plus a translation report:

```text
new_body_scale = baseline.body_scale * reference_body_length / proposed_body_length
```

This is uniform geometric similarity using back length as a proxy. Real air and
structural modes need not move together. Reference lengths356/406.4/760mm are
explicitly authored anchors for the existing violin/viola/cello snapshots, not
recovered dimensions or physical explanations of their original modal frequencies.
Consequently the nominal viola and cello proposals exactly embed their baselines.

Source profile, bow fraction, contact width, damping, gain, color, bite and body
mode decay times are unchanged. Keeping decay times fixed does not preserve
modal Q. Runtime bounds are validated rather than clamped. Reference-length
compilation preserves exact model identity and audio. An inactive speaking-length
edit changes hypothesis provenance but leaves the sonic model identical.

## Reproduce the experiment

```sh
python3 scripts/instrument_study.py bowed-geometry register build/bowed-expanded-study-v1 examples/instruments/bowed-geometry build/bowed-geometry-study-v1
python3 scripts/instrument_study.py bowed-geometry fit build/bowed-geometry-study-v1
python3 scripts/instrument_study.py bowed-geometry evaluate build/bowed-geometry-study-v1
python3 scripts/instrument_study.py bowed-geometry summary build/bowed-geometry-study-v1
```

Registration snapshots the compiler and study implementation, pins parent
completion/model/protocol/training/analysis relationships and each physical JSON,
and preflights five uniformly spaced length values plus nominal and reference
values. No audio is decoded during preflight. The previous mixed-source fitted
models are baselines. Selection uses exactly the previous Iowa optimizer IDs and
qualification; only the eligible per-recording training baseline losses are copied
from the previous report for numerical replay checks (absolute tolerance1e-14).
No evaluation criterion enters selection. Every physical string retains coverage.

All six choices freeze before baseline/nominal/selected diagnostics are scored.
The evaluation recordings have already been examined and are retrospective;
reserved recordings remain untouched. TinySOL scores describe unidentified
specimens already present in the baseline study, not independent source transfer.
Detailed shared timbre reports remain hashed per-recording artifacts. Model
snapshots are standalone: runtime playback does not read dimensions, sources,
corpora or optimizer state. Nothing is automatically promoted.

## First experiment results

`build/bowed-geometry-study-v1` retained 31 qualified recordings from the same36
Iowa optimizer IDs; the five existing failures were unchanged. Every per-recording
baseline loss replayed within the registered1e-14 tolerance. All grid candidates
passed preflight. Training used350 actual renders. All six choices froze before
846 qualified retrospective observations were scored; the146 existing unavailable
observations remain explicit.

- Scratch violin selected355.5mm: training error decreased0.046%; Iowa evaluation
  error increased0.009%, and TinySOL decreased0.031%. The nominal358mm proposal
  decreased Iowa error0.046% and increased TinySOL error0.104%. These effects are
  very small and do not support identifying the actual violin's dimensions.
- Scratch viola selected400.05mm: training error decreased0.905%, but Iowa and
  TinySOL evaluation error increased1.164% and2.229%. This candidate is a regression
  on both evaluation sources and is not promoted.
- Scratch cello selected765mm: training error decreased0.235%; Iowa evaluation
  error decreased0.582% and TinySOL decreased0.077%.
- Extended cello selected770mm: training error decreased1.577%; Iowa evaluation
  error decreased3.937%, but TinySOL increased0.250%. Selection reached the authored
  upper bound; this is not evidence that the recorded cello is770mm long.
- Extended violin and viola retained their baselines. Both inherited zero body
  gain, so changes to body-frequency scale cannot change their output. Their
  geometry is unidentifiable through this experiment.

Nominal viola and cello models equal their baselines by the declared reference
convention. Geometry ranges enable a sensitivity experiment; they do not make the
existing authored modal profiles a first-principles prediction from dimensions.
These results suggest modest cello sensitivity but no general improvement from
uniform body-frequency scaling. No candidate is automatically accepted or placed
in the installed hierarchy.

The full scripted suite passed667 tests with four skips. Five focused compiler
tests passed. All18 baseline/nominal/selected snapshots replayed with filesystem
reads prohibited during DSP, and all18 whole-graph WAVs matched137-frame spooled
exports exactly. The new study preserves the previous experiment and its audio.

`build/georgia-bowed-geometry-v1` contains completed same-score, same-control,
same-gain Georgia auditions of both selected paths. The historical original WAV
replayed exactly; all renders were unclipped with zero final tails. Completion
hashes were verified. These are experimental auditions, including the selected
viola regression, rather than a promoted replacement ensemble.

The subsequent [end-to-end comparison](bowed-end-to-end-comparison.md) evaluates
fresh geometry-naive, incremental and independently compiled geometry-first
models with a common training set and bounded search budget. It retains this
study's fitted snapshots as historical references and reports source-dependent
results rather than promoting a universal winner.
