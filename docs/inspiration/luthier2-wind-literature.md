# Batch 31 · Source checks for brass, flute, bars and voice

These are source reviews at `441a7f0`. The links identify the exact
materials inspected. No source code, paper copies, calibration constants
or audio from these projects enter the product. Each partial result
below leaves its original investigation open.

## REF06 · A verified propagation convention

Recovered the author’s 16 March 1993 revision of Julius O. Smith III,
[Physical Modeling Using Digital Waveguides](https://github.com/manjunath5496/Top-8-Most-cited-Papers-in-Music-Technology/blob/aa25e6bc79cc0bb40c202714bb710aca3b12b08c/pimt%285%29.pdf).
Its cover identifies the Winter 1992 Computer Music Journal issue,
16(4), pages 74–91. SHA-256
`b9cb15a684eda29325622f279d6bb3ef07f84b2b187cd3a04192f5a71521738d`.
The inspected revision has its own pagination.

* Pages 2–4 specify the pressure analogy, one spatial step X = cT per
  sample, and traveling components indexed n−m and n+m. A junction m
  cells away contributes 2m samples of round-trip propagation before
  including any phase at that junction. With 331 m/s and 44.1 kHz,
  20 cells span 150.11 mm and return after 40 samples. Treat a feedback
  tap or fractional delay separately when checking our flute clocks.
* Page 19 chooses pressure waves for a clarinet. The crossover analogy
  leads to Keefe's two 1982 single-hole papers (JASA 72, 676–699).
  The article does not resolve the [conflicting ICMC pagination](luthier2-turbulence.md)
  or supply the missing 1992 flute jet law. Keep those two primary checks
  open.

**New implementation lead.** [WhistleSim](https://github.com/petrushy/whistlesim/blob/cdf52fa584f61ca49b9c51940686a0aaf9c3bdaa/Source/Whistle/WhistleModel.cpp#L561-L571)
delays acoustic velocity at the window according to window length,
convection fraction and jet speed. It writes and advances before reading.
At a requested 4.25 samples the interpolator combines samples aged three
and four with weights .75 and .25. The delay of this buffer alone differs
from the complete loop. Its [edge law](https://github.com/petrushy/whistlesim/blob/cdf52fa584f61ca49b9c51940686a0aaf9c3bdaa/Source/Whistle/WhistleModel.cpp#L703-L714)
bounds bend by jet half-width before applying a second saturation to the
jet flow. Submediant should report buffer age, filter phase and physical
travel separately. This newer model cannot settle the earlier citation.

## REF03 · Which boundary conditions identify a bore?

[Slideguide](https://github.com/dwiddows/slideguide/blob/9bed57cab850e547f79215e1fd3a8e15780355b0/horn-equation.js#L1-L55)
integrates the pressure form of Webster's equation using the logarithmic
area slope. It shoots from a rigid boundary to a zero-pressure outlet.
Its [references](https://github.com/dwiddows/slideguide/blob/9bed57cab850e547f79215e1fd3a8e15780355b0/README.md#L133-L151)
distinguish Webster's original equation from the schematic Bessel flare.
The original [1919 paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC1091593/)
was inaccessible through both PMC and Europe PMC (proxy HTTP 403).

This implementation gives a useful independent check of the
[primary notebook derivation](luthier2-brass-primary.md). Multiplying
every radius by two preserves the logarithmic area slope and these
eigenfrequencies. It quarters the characteristic impedance. For example,
at 344 m/s a uniform 430 mm tube has the same ideal first resonance
of 200 Hz for both radii. To calibrate our brass model one needs
a dimensional impedance or flow observation in addition to tuning.
The rigid/open example omits finite radiation load, losses, lip motion
and intermediate valve openings. None can be inferred from its mode
frequencies alone. The remaining primary loss and valve checks stand.

## REF08 · A second transcription of the Edinburgh bell

[PrintBone](https://github.com/pieterbos/PrintBone/blob/75d26a6e75a87e5b0080142196bf871efbab0cfb/README.md#L33-L46)
generates printable trombones from parameterized profiles. It credits
Braden, explicitly distinguishes the leadpipe from a Conn reproduction
and stipulates noncommercial use and share-alike terms. Comparing the
[large-tenor parameters](https://github.com/pieterbos/PrintBone/blob/75d26a6e75a87e5b0080142196bf871efbab0cfb/large_tenor/large_tenor.scad#L63-L75)
with [Openhorn's template](https://github.com/gazillion101/openhorn/blob/2c993fb61189cb6d2c70179af7c27c9299416659/synth/cone/measured/brass/trombone_bore_braden_conn88H.json)
shows agreement on all lengths, inlet and outlet radii and four
exponents of rows 10–14 after converting cm to mm. The cone and four
Bessel sections total 506.98 mm. The outlet radius is 108.60 mm.
Submediant should test units and joins using that span independently
of the leadpipe and terminal load. The [curve generator](https://github.com/pieterbos/PrintBone/blob/75d26a6e75a87e5b0080142196bf871efbab0cfb/bessel.scad#L193-L207)
uses radii despite an internal diameter name.

Two transcriptions of one thesis do not constitute two observations.
Neither establishes the physical slide setting, measurement plane or
data rights. The UNSW workbook again returned proxy HTTP 403. Retain
the [separate phase-axis checks](luthier2-brass-primary.md).

## REF11 · Distinguish a modeled tuning rule from measured tuning

* **Bars.** [GRM Monolith](https://github.com/innermost47/grm-monolith/blob/e62d7f709b6172a36614f172a49c05bf12908b47/src/core/topologies/BarTopology.cpp#L15-L75)
  interpolates the first three ratios logarithmically toward 1, 4 and
  10, shifting the remaining modes together. For example halfway from
  a ratio of 2.76 to 4 the model gives 3.323 compared with the arithmetic mean of
  3.38. The free-bar mode shapes remain separate. A check in Submediant
  needs mode shapes and response to changing strike position in addition
  to frequency ratios. This code's Bork citation supplies neither a
  measured undercut profile nor a mallet shock spectrum.
* **Voice.** [Formant Canvas](https://github.com/egonelbre/formant-canvas/blob/76decce177ef9992ff06eac4dee1ea889a0481a7/README.md#L49)
  corroborates the Henrich, Smith and Wolfe citation and the baritone
  category. Its [response calculation](https://github.com/egonelbre/formant-canvas/blob/76decce177ef9992ff06eac4dee1ea889a0481a7/src/lib/audio/dsp/formant-response.ts#L1-L41)
  illustrates a confound. Cascading two identical resonators narrows
  their half-power bandwidth by a factor of √(√2−1), about .644. A
  tuning decision based on overlap with a harmonic therefore needs
  measured bandwidth or a fixed distance rule, independent of the
  visualization. No verified vocal thresholds follow from this example.
* **Radiation.** [OpenWInD 0.12.4](luthier2-probe-loads.md) explicitly
  credits a corrigendum in `openwind/continuous/radiation_silva.py`,
  lines 28–37. Expanding its fully open implementation (lines 66–67
  and 90–97) in x = kr gives an imaginary linear slope (d₁−n₁)/2
  and real quadratic coefficient (d₁²−n₁²)/4−d₂/2. Numerically these
  are .613 and .24964 for unflanged, .8215 and .49987525 for flanged.
  Positive leading resistance and different end corrections are useful
  checks for a future implementation. Keep these derived release values
  out of calibration until the [original and erratum](luthier2-bar-bending.md)
  can be compared directly, including the noncausal fit.

The Fraunhofer mallet record, UNSW SATB PDF, Silva preprint and erratum
DOI returned proxy HTTP 403. No rights to reuse primary measurements
were established. All new software leads here are reference-only.
