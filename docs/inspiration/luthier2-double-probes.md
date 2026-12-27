# REF07 · Can the available double-reed observations calibrate a narrow bore?

## Scope at 367c907

A pressure peak can shift because the pressure tap moved, a vent opened,
or the player changed the embouchure. To separate those effects in WIND06
we need the measurement plane and adapter geometry, pressure and volume
flow in compatible units, calibration loads, uncertainty and permission
for reuse. Keep fixed-fingering overblowing separate from player and vent
changes. Check oboe and bassoon independently. Stop before fitting if a
required observation is missing. No performance audio was fetched.

## Batch 30 evidence

The [Detmold probe](https://github.com/eti-hfmdetmold/ImpedanceCalculation/tree/aeb4f10df492661f664f979a2aee26a737cca5a2)
and [Shen survey](https://github.com/Yvhann/bassoon-clarinet-acoustics/tree/7e579adbf5c55b74067926f7f6b4572d0fec7568)
still resolve to the two revisions in the [prior review](luthier2-reference-qualification.md#ref07--double-reeds).
Their recursive trees contain 3 and 26 entries respectively. Neither
adds a calibrated simultaneous opening, pressure and flow record. The
[Almeida preprint](https://arxiv.org/pdf/physics/0607011), [DAGA paper](https://pub.dega-akustik.de/DAGA_2016/data/articles/000484.pdf)
and [UNSW guide](https://newt.phys.unsw.edu.au/jw/double-reed-acoustics.html)
returned proxy HTTP 403 on this run. That access result says nothing
about the evidence in an unavailable paper.

| Source | Eligible observation | What remains unidentified |
|---|---|---|
| Oboe probe | Poster geometry and comparative resonance plots | Complex calibration loads, raw cross spectra, adapter error, pressure loss and rights |
| Bassoon playing | F2 and G2 intervals exceed an octave by 39.51 and 31.01 cents from printed frequencies | No pressure taps or uncertainty across repeats. G also changes a half-hole. |
| Blade simulation | [XA31](luthier2-blade-area.md) separates a slit and volume motion on prescribed data | No measured oboe staple or bassoon bocal loss |

### How a missing plane affects interpretation

For a lossless straight adapter a displacement Δx changes the phase of
a reflected wave by magnitude 4πfΔx/c radians. At 344 m/s a hypothetical
1 mm shift contributes 2.09° at 1 kHz and 10.47° at 5 kHz. Keeping that
contribution below 1° at 5 kHz would require Δx below 0.0956 mm. These
are sensitivity examples at the probe bandwidth, independent of any
assumed error distribution. They cannot assign a confidence interval
to the poster. A physical comparison needs the actual reference-plane
tolerance and the taper, seals and losses in the adapter.

## Additional leads

Searched public GitHub READMEs for `oboe impedance`, `bassoon impedance`
and `clarinet reed flow measurement`. Two geometry leads illustrate
why a simulated peak cannot fill the measurement gap.

* [Openhorn oboe](https://github.com/gazillion101/openhorn/blob/2c993fb61189cb6d2c70179af7c27c9299416659/synth/cone/measured/oboe/README.md#L1-L19)
  explicitly uses provisional geometry despite the directory name.
  Cane and staple form part of the solved bore. The two octave vents
  act at different distances and the top notes have limited support.
  Submediant should keep separate labels for a tuned vent target,
  a sustained note and a measured fingering.
* [Plastic Wind](https://github.com/jamescarruthers/plastic-wind/tree/02b36aea2116816de2230f3ba63d9c0bc7ab661b)
  designs printable wind instruments. Its [solver](https://github.com/jamescarruthers/plastic-wind/blob/02b36aea2116816de2230f3ba63d9c0bc7ab661b/src/acoustics/solver.ts#L31-L36)
  declares an equivalent closed inlet length in mm and its
  [transfer matrix](https://github.com/jamescarruthers/plastic-wind/blob/02b36aea2116816de2230f3ba63d9c0bc7ab661b/src/acoustics/tmm.ts#L122-L161)
  includes parallel mouthpiece volume and refines impedance peaks.
  For Submediant a volume correction and a displacement of the
  measurement plane need separate controls. This is design software,
  with no paired double-reed pressure-loss data identified. No license
  file was found in its pinned tree. Reference only.

**REF07 remains open.** Seek repeated complex measurements with a
known reference plane and pressure taps before and after the staple or
bocal. Report opening and closing separately, keep vent states explicit
and obtain data reuse terms. No calibrated coefficient enters WIND06.
