# XA23 — Can we observe the early jet without a crossing detector?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

## Frozen on af8e8c6 before turbulence capture

[XA22 and its replications](luthier2-dry-onset.md) lack a qualified dry forecast. Test the **measurement** first. Hypothesis — in Pajupilli's concert flute a seed-specific measurement of internal jet turbulence during the first 6 ms will agree with an independent run with direct hiss enabled and distinguish a wrong excitation at the same aim and ramp. The [existing onset grids](luthier2-lag.md) are development evidence. Their first 5% brackets informed the 6 ms cutoff. Do not use these cases as fresh forecast validation.

Freeze all 6 mm rows of XA20, RE07, RE09, XA22, RE12 and RE13. Keep 48 kHz, open fingering, 500 Pa ramps and 0 and 100 µm aims. Capture only samples 0–287 from the internal turbulence velocity before the jet filter. Stop each pass there. No pressure or output threshold enters the observation. Separately verify that even the left edge of the first crossing bracket for every pressure, dry and wet threshold exceeds frame 288. Preserve three-window persistence and every phase at 5%, 10% and 20%.

Compare a seed-blind control (averaged dry descriptor within grid, aim and ramp) with individual dry observations. Target six signed means and six RMS values in m/s from a separate hiss-on run, one pair per millisecond. Compare maximum absolute component error. Cyclically shift seeds by one within each matched condition as a negative control. Require every individual error ≤1e−10 m/s, every shuffled error >1e−6 m/s and a strict reduction in total error versus the seed-blind control within every grid and aim. One trial. Missing rows, timing brackets or incompatible evidence invalidate the comparison.

## XA23 verified for the measurement

[Pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/flute.cc#L706-L736) supplies the upstream flute, under Apache-2.0. The [local build script](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/scripts/luthier2_jet_turbulence.sh) inserts a read-only callback into a temporary copy at the turbulence calculation. The [probe](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/scripts/luthier2_jet_turbulence.cc) checks exactly one call per frame. It stops after 288 samples and never reads acoustic pressure or emitted audio. The internal velocity includes filtered noise, the instantaneous jet speed and glottal modulation. It can reflect earlier feedback in the simulation. It is neither a microphone signal nor a measured player parameter.

Each [observation](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/data/luthier/xa23-pajupilli.json) contains aim in µm, seed, ramp in ms, then six 48-frame bins. Each bin stores the dry velocity sum, sum of squares, hiss-on mean and hiss-on RMS. The target uses a second instrument instance with direct edge hiss 4 instead of 0 and extended precision accumulation on this Linux build. The [baseline](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_turbulence_study.py) groups by ramp, grid and aim. The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_turbulence_trial.py) resolves individual signatures from dry sums alone. The shuffled control uses the next seed in original grid order with wraparound.

* All 714 pairs matched across 92 conditions. The earliest left brackets occurred at frames 364 for pressure, 521 for dry output and 476 for hiss-on output. The shortest margin was 76 frames (1.583 ms).
* Maximum matched error was 6.94e−18 m/s. Minimum shuffled error was 8.47e−4 m/s. Summed absolute maximum-component error fell by 2.19036 m/s across all cases and decreased in each of the 12 grid and aim combinations. The [injected controls](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_turbulence.py) rejected loss of sign and a cutoff touching the first pressure bracket.
* RE14 and RE15 can now compare paired and shuffled dry descriptors. Freeze any mapping before new capture. Exclude hiss-on targets, seed IDs, bracket positions and timing errors from forecast inputs. Check the cutoff again on every new attack and report any violations. RE11 still needs a qualified dry forecast. No study here establishes predictive power or changes playback.

## Replay

Normal replay uses the packaged scalar data. Use fresh output paths.

```sh
python scripts/instrument_study.py luthier turbulence-study --output build/luthier2/XA23/before.json
python scripts/instrument_study.py luthier turbulence-study --baseline build/luthier2/XA23/before.json --output build/luthier2/XA23/after.json
```

Optional recapture from the repository root needs a clean checkout of the pinned Pajupilli revision and GCC 14.2 on Linux. Use an empty capture directory. The script compares two independently launched probes with empty environments before checking against the packaged reference below.

```sh
PJ=/path/to/pajupilli bash scripts/luthier2_jet_turbulence.sh
cmp build/luthier2/XA23/observations.json src/submediant/data/luthier/xa23-pajupilli.json
```

Linux SHA-256

* Observations `581050816db5bfc39c6fcd79ee06761fc7e1eb2c140dbf2da9b5c43fccc3be69`
* Baseline `eef7a62760e1e221db8cc6aa8a61f47e82fdfe09c63d85585402b30dab7ba2e1`
* Paired `4ac58e1490b44960da96a4e57da9d6dcee9b0180e84d267b7fb1622022ee8323`

## REF06 — Flute equations and citation limits

**Still open.** The [registered leads](luthier2-sources.md#flute-references) point to three different questions. The Stanford waveguide and Aalto publication pages, the Csound chapter and the EarLevel filter article returned HTTP 403 through the available proxy. The inspected GitHub sources are secondary evidence. No paper equation numbers or measured dimensions are adopted.

| Question | Evidence inspected | What remains to verify |
|---|---|---|
| Jet nonlinearity | [Brochec’s staccato notebook](https://github.com/nbrochec/flute-physical-modelling/blob/d0fbe3c1f94357483367db5eca5dc0fa8d461049/python/stacc_valimaki92.ipynb) cites Välimäki, Karjalainen, Jánosy and Laine, ICASSP 1992 vol. 2 pp. 249–252. The notebook marks itself unfinished. Cell 6 uses a delayed input minus its cube, with a second feedback term added afterwards. | Confirm the original input scaling, sign and feedback path. The pinned [flute-lv2 source](https://github.com/timowest/flute-lv2/blob/f9c46c8a4a3836cf8377fa95c5ba6ce33e26d7d9/faust/flutelib.dsp#L75-L115) instead points to the 1996 improved model for its shifted tanh. Its bibliography also lists the 1992 paper and a 2001 Chinese flute simulation. Do not infer identical jet laws. |
| Hole return | [Brochec’s bibliography](https://github.com/nbrochec/flute-physical-modelling/blob/d0fbe3c1f94357483367db5eca5dc0fa8d461049/README.md#L19-L25) gives pp. 56–63 for the 1993 ICMC paper. [An independent bibliography](https://github.com/dimitriaatos/prepared/blob/ab35c514a05b292e3bad639d0a82bdcdc1a3b894/thesis/refs.bib#L332-L340) gives pp. 32–39 and also [cites Scavone and Smith (1997)](https://github.com/dimitriaatos/prepared/blob/ab35c514a05b292e3bad639d0a82bdcdc1a3b894/thesis/refs.bib#L216-L222). Brochec’s [two pass-through functions](https://github.com/nbrochec/flute-physical-modelling/blob/d0fbe3c1f94357483367db5eca5dc0fa8d461049/python/main_valimaki93.ipynb#L53-L57) cannot validate a shunt. | Resolve pagination and check the wave variables, branch impedance, discontinuity correction and reference plane against the original proceedings. Compare with [P66a/b](luthier2-vent.md). |
| Delay accounting | Smith's 1992 paper is listed in Brochec's bibliography. In [flute-lv2](https://github.com/timowest/flute-lv2/blob/f9c46c8a4a3836cf8377fa95c5ba6ce33e26d7d9/faust/flutelib.dsp#L59-L105) the nominal period is sample rate divided by frequency. The jet takes a fraction of that period, the upper bore half and the lower bore half minus one sample. The jet has a DC blocker and the bore and reflection each have a low-pass filter. | P85a should count explicit and implicit feedback delays and measure filter phase before attributing a pitch error to the jet. Verify the original delay convention separately from the Faust implementation. |

The inspected documents are reference-only. SHA-256 in order of Brochec README, staccato notebook, independent bibliography, flute-lv2 [README](https://github.com/timowest/flute-lv2/blob/f9c46c8a4a3836cf8377fa95c5ba6ce33e26d7d9/README.txt) and Faust file

```text
1f2ad93e1b4fda2903d19a4e43aecdcbb4817110190ffccc507af014ce28375e
fcaf178ee25ee0af49bc479e3aae8048f5f5d676a0a2ff3cf0050425ab461b3d
5d3939d20aa9a8260d0425da945a340d60d04df991789f1ac117606bdec35db7
80388767d150323b9fd77cf8a4af0f9c9452d30a077580a028f15d3828555629
27612259c2f22db29450c5d75123fe9d0c812d5a62e8af3b9faa1d3bb56d9ffe
```
