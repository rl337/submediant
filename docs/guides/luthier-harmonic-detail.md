# Sustained harmonic detail

Use this report-only diagnostic to distinguish upper-energy balance, concentration around harmonic peaks, and changes in sustained harmonic balance. It reads sealed performance-matched waveforms from the crispness study; it neither refits nor promotes instruments.

```sh
python3 scripts/instrument_study.py luthier harmonic-detail register build/luthier-crispness-v1 build/luthier-harmonic-detail-v1
python3 scripts/instrument_study.py luthier harmonic-detail run build/luthier-harmonic-detail-v1
python3 scripts/instrument_study.py luthier harmonic-detail audit build/luthier-harmonic-detail-v1
```

Use a new directory for each study. Registration pins the parent, prepared corpus and frozen-control manifests, plus an implementation archive. The fixed inventory includes all 54 reference recordings, four receivers, the original and flat controls, and all four arms of the three-note factorial reel. It does not assume the listener selected a particular arm.

The linked parent report retains reference-percentile diagnostics and listening comparisons. New measurements use complete 2048- and 4096-sample Hann windows at 24 kHz, with 256-sample hops and identical center times. Their temporal support is about 85 and 171 ms; the hop does not imply equivalent temporal resolution. Stereo channels contribute mean powers, avoiding waveform cancellation.

Two pitch views remain separate: the frozen bend curves used in synthesis, and independently tracked realized pitch. The latter uses the existing anchored autocorrelation tracker; rejected frames remain unavailable. The strongest reference channel supplies pitch tracking while spectral measurements retain both channels. Frames shared by all arms and receivers support paired comparisons. Frozen tracked/fallback status and train/development/evaluation roles remain explicit; previously inspected material is not fresh validation.

Complete midpoint-bounded harmonic cells plus residual power cover DC through Nyquist. Harmonic count is shared within each note, capped at 24. A fixed-Hz minimum core width enables the resolution sensitivity check. The report measures upper energy above 4.5 times pitch, energy above 3500 Hz, upper harmonic share, and core concentration. Static profiles sum powers before normalizing, so louder windows receive more weight. Spectral motion instead normalizes each window separately and measures adjacent Hellinger distance; missing frames are never bridged. Upper-only motion requires at least 0.1% of total power. None of these quantities identifies a physical noise source or measures perceived crispness directly.

Each recording supplies one summary; receiver values are averaged within each note before reporting paired medians across notes. Overlapping windows and receivers are not independent replications. JSON retains individual receivers and the valid transition counts. Synthetic stationary, amplitude-modulated, vibrato, changing-harmonic-balance and detuned signals expose finite-window and pitch-mask effects.

Body accuracy above 3600 Hz, unknown instrument dimensions, recording-chain differences, inherited onset alignment and corpus licensing limitations remain unresolved. Do not interpret narrow-core spread as identified bow noise, or a spectral-motion difference as proof of the listener's perceived cause.

## First study findings

The balanced baseline has less energy above 3500 Hz in every inherited pitch-tracked recording (13 Iowa, 23 TinySOL). At the 2048-frame resolution, reference/model medians are 2.43%/0.063% for Iowa and 7.09%/1.89% for TinySOL. The combined shelf/attack challenger reaches 0.091% and 2.70%, respectively. These are group medians, not paired ratios or a perceptual scale.

Sustained harmonic-distribution motion is also lower in all 36 tracked recordings. Reference/model median Hellinger distances multiplied by 100 are 0.910/0.199 for Iowa and 1.954/0.210 for TinySOL. Upper-only normalized motion remains lower in all 36, so simple scarcity of upper-band power does not fully explain that measurement. Both resolutions and frozen/realized pitch views retain the pattern. All 54 recordings retain all 48 centers; the common-valid-frame mask removes no samples. Fallback cases are reported separately.

The stationary, AM and vibrato controls have nonzero full-distribution motion, approximately 0.16–0.46 on that scale, demonstrating a finite-window nuisance floor. Upper-only synthetic motion is much smaller. Do not convert the measured model/reference ratios into a percentage of perceived liveliness. Core concentration differences are small in absolute terms and do not identify missing noise.

The first predeclared G3 comparison overweights harmonic 2 and lacks particular higher harmonics. Harmonic 2 excess is not universal: it occurs in 8/13 tracked Iowa and 14/23 tracked TinySOL recordings. Broad shelves cannot independently restore selective peaks or their evolving amplitudes. The next diagnostic should separate targeted harmonic balance, sustained relative-amplitude movement and their combination while holding overall pitch/amplitude controls fixed. Reference-conditioned reconstruction would test audibility, not establish a general physical law.

`scripts/luthier_harmonic_detail_findings.py` generates the readable findings sidecar from the sealed study. Run with the project interpreter as `-m scripts.luthier_harmonic_detail_findings STUDY NEW_OUTPUT` and `PYTHONPATH=src`. The historical source archive remains intact; a subsequent audit hardening additionally verifies prepared artifacts against their pinned manifest and rechecks frozen control files. This changes input verification, not numerical measurements.
