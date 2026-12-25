# REF07 and REF19 — What can the external measurements establish?

Evidence audit at `af8e8c6`, batch 12. Both tasks remain open. This review checks citations, units, file identity and the scope of published observations. No fitting or playback changes. No audio retrieved. No upstream data tables or executable code imported.

## REF07 — Double reeds

### Bassoon interval evidence

Yuhang Shen’s [playing report](https://github.com/Yvhann/bassoon-clarinet-acoustics/blob/7e579adbf5c55b74067926f7f6b4572d0fec7568/Musical_Acoustics_Report.pdf) identifies the player as the author. See §4.3 for the phone microphone about 30 cm from the bell, Table 2 for the observations and §7 for the fingering caveat. The [Oscar Adler recordings](https://github.com/Yvhann/bassoon-clarinet-acoustics/blob/7e579adbf5c55b74067926f7f6b4572d0fec7568/README.md#L122) represent two pairs. The [analysis](https://github.com/Yvhann/bassoon-clarinet-acoustics/blob/7e579adbf5c55b74067926f7f6b4572d0fec7568/src/audio_analysis.py#L68-L91) takes the median finite pYIN estimate from 30% through 70% of clip duration at native rate, searching 40–1000 Hz. It computes the Hann spectrum separately.

| Note | Ordinary Hz | Overblown Hz | Ratio from printed Hz | Cents above octave | Cents range from rounding alone |
|---|---:|---:|---:|---:|---:|
| F2 | 88.8 | 181.7 | 2.04617 | +39.51 | +38.06 to +40.96 |
| G2 | 99.6 | 202.8 | 2.03614 | +31.01 | +29.71 to +32.30 |

For ordinary frequency a and upper frequency b, compute 1200 log₂(b / (2a)). Evaluate the endpoints with b decreased by 0.05 Hz and a increased by 0.05 Hz, then reverse. This assumes rounding to the nearest tenth. It excludes pitch drift, tracker quantization, register transitions, repeatability and measurement error. There is one published pair per note. No confidence interval can be assigned from these four scalars.

**F and G require different controls.** The player reports changing breath and embouchure to achieve F despite the normally different fingerings of the two registers. G involved a half-hole change. Use F as a qualitative register check, G as a combined vent and player change. Preserve this distinction even if both intervals appear close to an octave. Fingering vectors, blowing pressures and time traces of controls are absent. Neither interval calibrates a bore. In particular, the simulated 61.6 Hz first resonance in Table 1 represents a different idealized geometry.

The [repository license](https://github.com/Yvhann/bassoon-clarinet-acoustics/blob/7e579adbf5c55b74067926f7f6b4572d0fec7568/LICENSE) names software and associated documentation under MIT terms. The appendix links the recordings but does not explicitly address recording reuse. Confirm audio scope and freeze SHA-256 per file before analysis. The following are Git blob IDs from the [pinned tree](https://github.com/Yvhann/bassoon-clarinet-acoustics/tree/7e579adbf5c55b74067926f7f6b4572d0fec7568/data/recordings), for identification only.

| File | Git blob ID |
|---|---|
| F.m4a | `caef020d0460e125e9422170e910b2581561f4c9` |
| F_up.m4a | `450ac31fc0bc02115f40c2c0de3b595acc1a3e64` |
| G.m4a | `6687d3cde69412c8b5ba32ac2ce56b9c3cceb3b6` |
| G_up.m4a | `1ba79f2d47412988aab6d1f8c7074f6b7a420bfd` |

### Oboe probe evidence

Dustin Eddy and Timo Grothe’s [DAGA 2016 poster](https://github.com/eti-hfmdetmold/ImpedanceCalculation/blob/aeb4f10df492661f664f979a2aee26a737cca5a2/Eddy2016_poster.pdf) identifies a 4 mm diameter reference plane, four microphones, a swept sine from 100 to 5000 Hz and a closed validation tube 1 m long and 4 mm in diameter. Its calibration figure labels four straight sections of 33.9, 60.2, 100 and 160.2 cm plus coil. The setup mentions 10 m of coiled tube and separately describes the reflection limit of a 15 m tube. Do not substitute that limit for the actual complex calibration loads. Equations 1–3 solve for pressure and scaled volume flow. With a second state component equal to Zc times U, physical impedance is Zc times the ratio of the first to the second component, in Pa·s/m³. Preserve the actual Zc convention when comparing to [the normalized implementation](https://github.com/eti-hfmdetmold/ImpedanceCalculation/blob/aeb4f10df492661f664f979a2aee26a737cca5a2/dickens_nmics_mcals.m#L43).

The plots compare oboe B♭3 and B4 and illustrate weakening of the first resonance for G4 versus G5. The poster reports adapter distortion above 1 kHz for the compared commercial setup. This observation cannot define a general correction. The [three-file repository](https://github.com/eti-hfmdetmold/ImpedanceCalculation/tree/aeb4f10df492661f664f979a2aee26a737cca5a2) lacks raw complex spectra, numerical error bounds, the transformation to the actual reed seat and an explicit license. The poster calls for temperature measurement and supplies no equivalent bassoon impedance dataset. Keep P77a's synthetic calibration separate from WIND06 empirical calibration.

### Pressure losses and release conditions

The [LumiViz citation](https://github.com/PatrikNeunteufel/LumiViz/blob/299866174dbb89b30ca51187b462bc78700ceaf3/projects/apps/LumiViz/docs/modellierung/gemeinsam/ic/quellen.md#L51) points to Almeida, Vergez and Caussé, [DOI 10.1121/1.2390668](https://doi.org/10.1121/1.2390668), [physics/0607011](https://arxiv.org/abs/physics/0607011). The [cantus-daw wind review](https://github.com/luis314159/cantus-daw/blob/9a0a1cdde5173cf0b9a34ac7ba7b0d210a3e5d01/research/instruments-next/winds-design.md#L292-L301) treats static pressure recovery in the expanding staple as an abstract-level lead. The [earlier Vergez et al. loss paper](luthier2-sources.md#double-reed-references) also needs primary verification. A decelerating flow can gain static pressure while losing total pressure. A single mouth-to-bore pressure difference cannot allocate the two effects.

The DOI, preprint, UNSW page, Dickens DOI and DAGA proceedings endpoints returned HTTP 403 here. **Keep WIND06 blocked.** Seek separate opening and closing observations per reed, opening area in m², volume flow in m³/s, pressure in Pa at the mouth and identified taps on each side of the staple or bocal, geometry, environmental conditions and repeat uncertainties. Require calibrated complex pressure and flow or impedance with reference plane, known load residuals and reuse terms for each instrument. Check a held-out calibration load before fitting losses. Preserve unknowns separately for oboe and bassoon.

## REF19 — Piano parameters

The five [REF09 citations](luthier2-piano-evidence.md#ref09-bibliography-check) remain leads. The linked HAL record and alternate INRIA file, ISMA PDF, Stulov DOI and Crossref lookup, Bank author PDF and Chabassier author PDF returned HTTP 403 here. No primary measurement rights were established. The following observations help reject mistaken substitutions.

| Primary text sought | What can be checked now | Still needed |
|---|---|---|
| [Chabassier and Duruflé, RT-0425](https://inria.hal.science/hal-00688679/document) | [soundgen](https://github.com/blal1/soundgen/blob/4f2723c5537361810bc9f29f0a066acadd210516/soundgen/physical/piano_data.py#L1-L16) labels Appendix A as real lengths with homogenized diameter and density. [Pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/pianostriketable.h#L7-L14) describes the treble strike positions as interpolated. | Identify each measured key and fitted row, confirm units and rounding, and distinguish an equivalent section from the actual steel core. Do not treat interpolated strike positions as measurements. |
| [Horváth and Szalai, ISMA 2016](https://past.isma-isaac.be/downloads/isma2016/papers/isma2016_0229.pdf) | [open_grand](https://github.com/o-zhu/open_grand/blob/f1e77c0a900c6841f443ee666dc9ec5cda4cb781/src/methods.html#L93) models two bare ends. [Resonant Grand](https://github.com/cyrcule/ResonantGand/blob/1f0ba8f7daed7e1bf708101642479e5c3047859d/src/piano.cpp#L35-L49) limits its correction to a specimen. | Recover bare lengths, wrap and core dimensions, line masses and bending measurement uncertainty. |
| [Stulov, 1995](https://doi.org/10.1121/1.411912) | [Pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/piano.cc#L2413-L2425) separates a compression-rate contribution from hereditary relaxation. | Check the measured compression cycles, preconditioning, dwell, impact speeds and force calibration before accepting a time constant. A dwell at fixed compression distinguishes memory from a rate term. |
| [Bank and Sujbert, 2005](https://home.mit.bme.hu/~bank/publist/jasa05.pdf) | [forte](https://github.com/jdthaler/forte/blob/6428c4d0b9e2f101ed0e130fa01c26da38c9302c/grand/README.md#L501-L505) cites measured G1 in setting phantom partial levels. | Verify mechanical boundary conditions, force versus microphone channel and amplitude reference before using those levels for XK05. |
| [Chabassier, Chaigne and Joly, 2013](https://perso.ensta.fr/~touze/PDF/Batwoman/chabassier-jasa.pdf) | [bBpiano](https://github.com/opus-arc/bBpiano/blob/3df959f310811a2c2cfcf6116568b697834ff8be/README.md#L45) links a coupled simulation paper. | Identify the independent measurements and their sensor positions, bandwidth and calibration. Separate simulated fields from measured soundboard and air responses. |

### Dimensional cross-check for P78a

Read the `CHABASSIER_D` literal from the pinned soundgen file as data without importing or executing it. All 84 MIDI keys 24 through 107 were present once in order. For each row take frequency f in Hz, length L in m, diameter d in mm, density ρ in kg/m³ and tension T in N. Compute μ = ρπ(d/1000)²/4 and compare the ideal flexible-string estimate √(T/μ)/(2L) with f. Median absolute difference was 0.897 cent and maximum 16.073 cents at MIDI 107. This is a dimensional sanity check on a secondary transcription. It neither verifies the primary numbers nor distinguishes rounding, stiffness and tuning. No row was fitted. The [software license](https://github.com/blal1/soundgen/blob/4f2723c5537361810bc9f29f0a066acadd210516/LICENSE) and [third-party terms](https://github.com/blal1/soundgen/blob/4f2723c5537361810bc9f29f0a066acadd210516/THIRD_PARTY_NOTICES.md) cannot by themselves establish original measurement rights.

**Keep empirical P78a and P79a blocked.** Obtain the full primary editions, record page and table locations, preserve measured versus fitted provenance by quantity, and check permission for each intended use. Use synthetic wire sections while those details remain unknown.

## File identity

SHA-256 over the unmodified bytes at the pinned links above. The bassoon report, script, README, license and Eddy poster also matched their Git blob IDs. REF09 records earlier piano cross-check hashes. Generated local inspection files belong under `build/luthier2/REF07/` and `build/luthier2/REF19/`.

| File | SHA-256 |
|---|---|
| Shen report | `d62315dc12c7b7f9ebf78e4eb5e6ddbedeb3598734e049055f1b79d793ed1084` |
| Bassoon README | `5c43c7d87e715247f64bfe51550e22816dc2dbdedae544c1416dbe9a05422c75` |
| Bassoon analysis | `f2e3cf16e22aef7da433580e343906bba537f0d4cf0f843bbb06c12dfcc44fa8` |
| Bassoon license | `66d8fa141214c10e4904cf73485f5572adcb7530f0976c224ceba3c8fba6f8ab` |
| Eddy and Grothe poster | `20ee3cb3fee6dd0b58f6eda6a0d410dd84f7ee726185e4b42c1e27f680fdce25` |
| LumiViz references | `d2ed0a2000be13be10122387fad8fc17c59a23f83d94a28c7b37b7ccfa7b9c96` |
| cantus-daw wind notes | `01c7eff519370fd1ec8d429a446fc7ad351e19eed5f76b9ebbed77373cf55b39` |
| soundgen piano data | `01aad7e76e1186d544d78284e0cbf20fb45f599160f783c569048de31e76d1bf` |
| soundgen license | `8c0e35220b688127205e891e8b4e01efad7a25887795fb607e6d8f12b51546ff` |
| soundgen third-party notices | `cc4cacdeac9b68245ee6132dc4e8d1d967318dc16546be67680b2e7a2187677d` |
| Pajupilli strike table | `0acf5418488ef86e9acef91e71e19c652e8a885f83c53a29ba392df9c1861313` |
| Pajupilli piano | `26bda46417b3bae87970624ab9b93023d0c61a1359cdef433aa843c95608f99e` |
