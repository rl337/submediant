# Batch 30 · Brass equations and measurement provenance

Starting point [batch 16](luthier2-brass-evidence.md). These two
investigations audit sources and admissibility. They use no held attacks,
fitted instruments or performance comparisons.

## REF03 · Boundary and identification audit

**Partial.** Retrieved two primary calculation notebooks by Yoshinobu
Ishizaki at [calcimp-python 2f31dd9](https://github.com/Yoshinobu-Ishizaki/calcimp-python/tree/2f31dd9bf51315858ff46847012564eece89e164/doc).
The PDF math is legible independently of the legacy text encoding.
Use the notebooks to check the assumptions of the archived C model.
The following checks do not qualify a moving valve or a measured horn.

* [Webster notebook, page 1](https://github.com/Yoshinobu-Ishizaki/calcimp-python/blob/2f31dd9bf51315858ff46847012564eece89e164/doc/Webster_equation.nb.pdf)
  uses diameter varying linearly from d₁ at x = 0 to d₂ at x = L.
  Its cross section is πd²/4. The coefficient of the first derivative
  is 2(d₂−d₁)/(d₁(L−x)+d₂x), which vanishes for a straight tube.
  Scaling both diameters preserves that coefficient but changes pressure
  per unit volume flow. A bore shape alone cannot fix impedance scale.
* [Loop notebook, pages 1–2](https://github.com/Yoshinobu-Ishizaki/calcimp-python/blob/2f31dd9bf51315858ff46847012564eece89e164/doc/loop_impedance.nb.pdf)
  connects two transfer matrices to the same input and output pressures.
  The two inlet flows add, as do the outlet flows. Each branch has a
  downstream port. A blind side cavity with a single junction therefore
  fails to represent this topology. In the [implemented quotient](https://github.com/Yoshinobu-Ishizaki/calcimp-python/blob/2f31dd9bf51315858ff46847012564eece89e164/org/zmensur.c#L1120-L1122)
  substituting two identical matrices (A,B,C,D) and load Z gives
  (AZ+B/2)/(2CZ+D) wherever the denominator and B are nonzero.
  This is the cross-section doubling control for parallel identical
  cylinders. The derivation assumes fixed branches and specifies no
  valve travel, seal, port overlap or time-varying flow storage.
* The [wall branch](https://github.com/Yoshinobu-Ishizaki/calcimp-python/blob/2f31dd9bf51315858ff46847012564eece89e164/org/zmensur.c#L1142-L1182)
  uses mean diameter d and α = (1+(γ−1)/√Pr)√(2ων)/(cd).
  For k₀ = ω/c the enabled complex wavenumber is
  √(k₀(k₀+2(1−i)α)). Its low-loss expansion shifts phase and
  attenuation together, k₀+(1−i)α. Quadrupling frequency doubles
  α at fixed bore. This linear law has no amplitude argument. A
  level-dependent traveling shock needs a separate observation.
* The [radiation branch](https://github.com/Yoshinobu-Ishizaki/calcimp-python/blob/2f31dd9bf51315858ff46847012564eece89e164/org/zmensur.c#L1255-L1294)
  uses pressure divided by volume velocity. At small ka the normalized
  baffled reactance slope from the Struve term is 8/(3π) ≈ .849.
  The pipe branch multiplies this by .7 to give .594 and halves the
  resistance. Compare the previous [Silva implementation check](luthier2-brass-evidence.md#ref03--distinguish-source-code-from-a-published-method)
  (.613 unflanged). Choosing the radiation model changes the apparent
  length even on a cylinder. Do not fold the difference into bore geometry.
* [Ablitzer's own fitted model](https://github.com/FredericAblitzer/PeakPickingTools/blob/89485c46ae5287f5248b9983a706f129877a24b0/PeakPickingTools.m#L813-L888)
  adds a real constant numerator per mode in complex mode. With m
  fixed poles and n retained complex observations the real system has
  2n rows and m or 2m columns. Coincident poles repeat columns. Even
  with 2n sufficiently large the amplitudes can be nonunique. The
  objective divides by n, without a degrees-of-freedom correction.
  Preserve the selected bins, numerator choice and numerical rank before
  interpreting residuals or attributing a pole to a particular tube.

SHA-256 of the Webster PDF
`3c44c520fc05d8d33dd6bb24d76ea5a1b6d9b836580b69a8f4755356217014c3`
and loop PDF
`b1f840c5585cd19f4505cd7c2b96d0297df3d201fe020a3f0039bbc426be8512`.
Only observations and derivations are recorded. The tunnel returned
HTTP 403 for [Berjamin](https://arxiv.org/pdf/1511.04247),
[Harrison et al.](https://www.dafx.de/paper-archive/2015/DAFx-15_submission_55.pdf),
[Silva](https://doi.org/10.1016/j.jsv.2008.11.008),
[Ablitzer](https://doi.org/10.1051/aacus/2021046) and
[Braden](https://www.acoustics.ed.ac.uk/wp-content/uploads/Theses/Braden_Alistair__PhDThesis_UniversityOfEdinburgh_2006.pdf).
Keep the previous primary-paper checks open, especially actual valve
cross sections through travel, nonlinear loss validity, player closure
and published identification uncertainty.

## REF08 · Two named data leads

**Partial.** [Openhorn 2c993fb](https://github.com/gazillion101/openhorn/tree/2c993fb61189cb6d2c70179af7c27c9299416659/synth/cone/measured)
connects a wind-controller model to measurements by fingering and to
a published bore template. Its [Apache 2.0 license](https://github.com/gazillion101/openhorn/blob/2c993fb61189cb6d2c70179af7c27c9299416659/LICENSE)
covers the project. It establishes no permission to redistribute the
underlying institutional files. Neither file qualified for calibration.

### UNSW tenor saxophone

The [tenor reader](https://github.com/gazillion101/openhorn/blob/2c993fb61189cb6d2c70179af7c27c9299416659/synth/cone/measured/unsw_tenor.py#L1-L45)
names [ImpedTenorSax.xlsx](https://www.phys.unsw.edu.au/music/saxophone/ImpedTenorSax.xlsx).
It reports 83 fingerings from 79 Hz to 4 kHz. It reads real and
imaginary parts from worksheets 3 and 4, in Pa s/m³. Both header
rows must match but only the first sheet of that pair supplies the
frequency vector. A shifted imaginary row could thus pass this check.
Our importer should check both axes and cross-check reconstructed
magnitude and phase with sheets 1 and 2 before interpolation.

The [key comparison](https://github.com/gazillion101/openhorn/blob/2c993fb61189cb6d2c70179af7c27c9299416659/synth/cone/measured/unsw_keys.py#L1-L35)
describes a mouthpiece with a sealed reed at 24.5 °C. It chooses 32
written fingerings, B3 through F sharp 6, including alternate names.
It labels the measurement Chen, Smith and Wolfe 2009 while the reader
credits Li, Wolfe and others. Preserve the exact written names. Resolve
authorship and edition from the workbook before treating the two
descriptions as one experiment. A sealed reed does not establish the
probe plane, flow sign, phase convention, calibration or uncertainty.

### Edinburgh trombone

The [template record](https://github.com/gazillion101/openhorn/blob/2c993fb61189cb6d2c70179af7c27c9299416659/synth/cone/measured/brass/trombone_bore_braden_conn88H.json)
points to [Braden, Table 5.1 and Appendix B](https://era.ed.ac.uk/handle/1842/12591).
Checked `table_5_1_verbatim.rows` in that secondary JSON. Summing the
length column gives 271.914 cm for 14 elements. The output radius of
each element equals the next input radius. Rows 2, 4, 6 and 9 are
zero-length jumps. Merging repeated axial positions would discard
these changes. The expanded profile uses **diameters in mm** computed
from **radii in cm**. Its intermediate bell positions are derived.
It supplies no internal detail for the first 261.45 mm of combined
mouthpiece and leadpipe. Conn 88H identity and first position are
inferences. The [synthesizer draft](https://github.com/gazillion101/openhorn/blob/2c993fb61189cb6d2c70179af7c27c9299416659/synth/cone/measured/brass/README.md#L7-L22)
adds its own cup and scales the tube to tune it. Do not use that tuned
profile as measured bore data.

Both institutional links returned HTTP 403 at the tunnel. Resolve
edition, instrument, slide and valve state, reference plane and permission
against the original files and record their hashes before any holdout.
The following SHA-256 values identify **only** the inspected secondary
files at the pinned Openhorn revision.

| File | SHA-256 |
|---|---|
| unsw_tenor.py | `e3d142573bfeb2d83d9f9f87c463c7f0c9a8c84b81af281dcc99d8ca90630cd8` |
| unsw_keys.py | `7d2e21d3183b516add40ce093f27e39a497ff6aec40049629330446fb4d0822b` |
| trombone_bore_braden_conn88H.json | `3f91b7040d27186700916b7cda0bbd652842ae945a91c82d7ceee4e1a0c6e53f` |
