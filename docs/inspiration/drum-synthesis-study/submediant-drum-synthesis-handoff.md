# Submediant drum synthesis: experiment record and Codex handoff

**Status:** Research prototypes and listening tests, November 2026. No code was merged, pushed, or substituted into existing songs. This handoff is for the agent who wrote the original drum models. It is also a source record for a future Substack article.

**Contents:** [Decision](#decision-in-one-page) · [Cymbals](#cymbals-stock-rock-kit-listening-decisions-and-strike-strength-modeling) · [Amen kick/snare](#amen-break-from-a-listening-test-to-bounded-kick-and-snare-fitting) · [Toms and hardware](#tom-velocity-drum-geometry-head-tuning-and-damping) · [Submediant design](#how-to-represent-this-in-submediant) · [Publication](#editorial-outline-for-a-future-substack-post) · [Reproduction](#reproducing-the-auditions-and-checks)

## Decision in one page

We asked whether a synthesized, sample-free kit can reproduce the changing character of real drums and cymbals, not merely their overall level. The answer is **yes in the recordings we measured**, with different amounts of evidence for different instruments. Use real one-shots to learn the voices; validate with a controlled sparse groove; use the original Amen break as a dense stress test. Keep the synthetic model, the kit preset, the player's strike, and the recording chain separate.

- **Keep the architecture; add models behind it.** The existing typed percussion system already gives us stable piece IDs, a piece inventory, strike/choke events, separate stems, kit routing, and panel composition. Do not replace that with a monolithic “Rock kit” synthesizer or a sampler.
- **Begin with the center-struck high/low tom and edge crash.** Relative spectrum and energy decay improved on held-out hits. Ride bow was better on the fitting mic, but the improvement did not carry to the overhead. Keep ride as an experimental profile; don't claim a general damping law.
- **Use the Amen kick and snare as a recognizable alternate kit voice, not a universal default.** They were fitted to estimated stems and evaluated on other bars of the same recording. Quiet center-snare one-shots were a cleaner follow-up. The one-shot pilot is not a full continuous-velocity snare.
- **Preserve what listeners liked.** Richard rejected a “big metal tube” and later a crash that sounded like a wave. He preferred the sharper second crash, could distinguish the parts on the third Amen take, and said the latest envelope and hardware tests were “sounding a lot better.” That is encouraging listening feedback, not a blinded listening result, approval of each voice, or approval to replace the defaults.
- **No mandatory ADSR plateau.** We measured a stick transient, relative band excitation, changing tail shape and occasional bloom. A struck instrument decays without a held gate; a playing action such as a hat close or choke can end that tail.

### Evidence map

| Question | Evidence we have | What we do not have yet |
| --- | --- | --- |
| Can per-band dynamics outperform volume alone? | Actual emitted synth audio versus held-out hits: crash 2.587→2.255, ride 1.613→1.293, high tom 2.008→1.787, low tom 2.515→2.023 dB normalized spectral-energy MAE. The cymbal and tom scores use different windows, so compare within rows only. | A score that predicts listening preference; another kit for all four voices; a blind comparison. |
| Did harder hits always sustain longer? | Bright crash tail increased relative to attack by about 14 dB in 6–12 kHz on two mics. Ride mids decayed more slowly; its highest band did not gain relative tail. Hard center-tom hits deposited energy earlier; low-tom rimshot changed in another direction. | A universal bright/long rule, a measured force axis, or proof of a sustained plateau. |
| Can the hardware explain tone? | Named drum dimensions and low peaks from four Big Rusty toms; separately a controlled 12-inch tom damping experiment. | A learned causal mapping from inches, head tension or alloy to this kit’s exact spectra. Different recorded shells are confounded with tuning, heads, and capture. |
| Can source audio be shipped with Submediant? | None is needed. The models use coefficients, seeded oscillators and filtered noise. Some references are CC0. | Permission to republish the Winstons recording, estimated stems, or any other research references with unclear rights. They are not in the source bundle. |

### Reading the numbers

For an onset-aligned reference hit, apply the same filter and windows as for the generated hit. Let `P[b,j] = sum(x_b[n]^2)/N_j` be mean band power in band `b`, window `j`. Use `10 log10` for a power ratio, `20 log10` for an amplitude ratio, and save the denominator and noise floor with the result. `E90` is the first time that 90% of the total energy in the stated analysis window has passed. It is not a T60 or a measured modal decay constant. Tail/attack ratios tell us whether a louder hit merely stays audible longer or changes shape when gains are accounted for. Different captures of one hit are not independent samples.

Some measurements use band/time fractions of total energy, others use windowed power relative to first-50-ms broadband RMS squared. Do not compare the magnitude of a tom score to a cymbal score or combine heterogeneous scores. A filter cancels exactly in an ideal per-frequency ratio only under a shared linear response; finite windows, crosstalk, noise, and compression can defeat that. Avoid interpreting a low-energy bin as a physical measurement.

### Where the investigation started

The inspected repository snapshot was `rl337/submediant` at `122cdc86719d0b819dd15e66b72bfa13ee4409f2` on `songs/full-length-video-single-references`. Refresh the branch before implementation; it may have moved. The legacy Pocket kernel is a compatibility surface, with MIDI kick 36, snare 38 and hat 42; the Pocket audition intentionally folded the ride/crash gestures into that hat. Rock is an authored procedural kit. Its membrane uses four inharmonic ratios (1, 1.59, 2.14, 2.65), decaying noise and a decaying pitch excursion. Its cymbal uses 18 shared inharmonic ratios, zone-dependent bell/wash and decay multipliers, and a common onset/decay; hit velocity mostly scales amplitude. Those were reasonable first models. The new contribution is evidence-driven, articulation-specific response and an audition protocol that can expose where the simple models fail.

### Source and rights conventions

Sources are identified by creator, stable links, version and role in the sections below. **Analyzed** means used in a measurement or fit; **listening comparator** means not a fitting target; **lead** means not measured in this project. Keep analytical reference audio outside the project and cite sources even when CC0. The reproducibility ZIP ships code, event tables, parameter files, reference manifests and numerical reports, not audio from any third party. The main document contains the exact formula definitions; the profile JSONs hold the complete matrices and scalar coefficients used in the renders. Do not replace these matrices with values copied from a rounded text table.

---

## Cymbals: stock Rock kit, listening decisions, and strike-strength modeling

### What to preserve

The goal is flexible, **sample-free** percussion from small jazz setups to kits with several cymbals. Recordings are analysis references, not playback assets. No experiment in this chapter changed Submediant. Keep Pocket exact and offer new Rock behavior behind explicit profiles until approved. The sharper crash was the accepted listening direction. The newest dynamics model is a separate experiment, not an approved replacement. It implements normal crash and ride bow only; it is not a hat, bell, edge, or native event-routing replacement.

### Baseline and diagnosis

The audited [Submediant snapshot](https://github.com/rl337/submediant/tree/122cdc86719d0b819dd15e66b72bfa13ee4409f2), branch songs/full-length-video-single-references, uses 24 kHz CymbalAudio (src/submediant/percussion_dsp.py with definitions in percussion_models.py). Stock Rock has 18 fixed modal ratios, one shared attack/decay envelope across modal and white-noise contributions, per-zone bell/wash/decay settings, gain-only velocity, and hi-hat state and detuning. Native tuning, global/closed decay, wash and zone retunes especially helped closed hat; long washes often hit the native 3 s global decay ceiling. Do not confuse one decay knob with relative excitation of different modes.

The first source-free band probe (cymbal_fit/fit_band_probe.py and preset_pack.py) separated contact/tick, inharmonic ring, and independently filtered per-band noise wash with separate bloom and damping. On same-kit, harder held-out hits, previous composite error for **stock → tuned stock → probe** was **10.19 → 7.55 → 3.33** open hat, **10.32 → 9.14 → 3.17** crash, **8.58 → 6.84 → 3.12** ride. Closed hat 11.36 → 3.17 → 2.57 same-kit, but the original probe underperformed the native retune on the first independent sample. The overhead-balanced closed-hat probe and added independent checks produced 6.31 vs tuned native 6.46; too small to treat one voicing as universal. The early metric weights log spectrum 42%, log time envelope 38%, and time-varying spectral shape 20%, ignoring overall gain. The newer dB MAE is a different metric.

**Metal tube.** The exact stock groove's four-hit figure near :04 comprised ride+kick at 3.12 s, isolated ride at 3.37, ride+kick+snare at 3.62, and crash+kick at 3.87. Stock ride put about 53% of its unmasked stem power near 306/450/589/689 Hz vs ~3.3% for the shorter-ring ride. A stock open hat held a ~610 Hz line; a retuned native crash concentrated 26.4% in ±23 Hz near 355 Hz during 85–285 ms, vs the recorded crash's ~5.1% around its strongest ~3.145 kHz line. Controlled edits showed that removing a short body knock did not remove the persistent line; removing/replacing the sparse steady modal component did. User said pipe tone was in the first 2–3 s of the stock stem diagnostic, not the ensuing hybrid. They singled out favorable moments near 7, 10 and 20 s of the 19.83 s ring audition, not an exhaustive vote. Retain useful body but guard against narrow, long, strong harmonically suggestive lines.

**Wave crashing.** The diffuse crash fixed much of the low ring but pushed too much energy into a delayed swell: first 30 ms held 1.5% of energy, loudest 20 ms began 89 ms into the hit, and E90 was 1123 ms (E90 is time to accumulate 90% energy, not RT60). In cymbal_v3/crash_metal.py the bright-metal replacement has an immediate bandlimited contact transient, 202 dense jittered inharmonic modes (33/74/95 in overlapping banks spanning 1.45–10.35 kHz), phase modulation, decay dispersion and a much quieter onset-decaying hiss. First 30 ms held 23%, loudest 20 ms began ~1.5 ms, E90 381 ms. A shorter variant had E90 275 ms; user explicitly preferred the second sharper crash in the groove A/B, not necessarily the shortest option. A reference sample can itself contain a wash the user dislikes: a lower fit score cannot overrule that preference. Bridge prototype cymbal_dynamics/dynamic_crash.py gave each of the sharp model's three banks a separate velocity-dependent gain and decay, producing +12.49 dB high-band soft-to-hard contrast but a still-too-weak absolute tail. It is not the final fit.

**Hi-hat semantics.** For two hats and two crashes, closing/choking one at 150 ms left other stems bit-identical, and the affected earlier stem unchanged before the event and silent after default 120 samples (5 ms). HatPosition stays silent; same-frame position selects the state of a new hit; Choke does not mute same-frame new hits. Optional source-free foot chick (cymbal_v2/pedal_chick.py, fit_pedal.py, pedal-chick-fit.json) belongs on explicit foot hits only. It improved the earlier harder-hat holdout over a closed-stick surrogate (5.98 → 4.34 on earlier composite error), but its E90 83 ms was longer than measured 47–50 ms, and velocity in this variant changes gain only.

### References and physics the data support

- [Virtuosity Drums](https://versilian-studios.com/virtuosity-drums/) by Versilian and Karoryfer, [pinned tree](https://github.com/sfzinstruments/virtuosity_drums/tree/9f04cf9a734527edfbb0a4eee1f674e45bbf71bc), [CC0](https://github.com/sfzinstruments/virtuosity_drums/blob/9f04cf9a734527edfbb0a4eee1f674e45bbf71bc/LICENSE): Austin McMahon, sticks, one jazz house kit. Use original 48 kHz stereo files, not versions with deliberate tail caps/fades. Same physical hit from mid ribbon and overhead is a mic comparison, not independent performance. Exact cymbal diameters, models, alloys, mount tightness and physical strike force were not verified.
- Main and sizzle crash each have 3 strengths × 4 takes; ride bow 3×4, bell 3×3, flat ride bow 3×4; closed, half-open and ¾-open hats each 4×4, fully open hat 4×3, pedal 3×4. Keep zone, openness and intensity distinct.
- [Salamander by Alexander Holm](https://rytmenpinne.wordpress.com/sounds-and-such/salamander-drumkit/) provided independent cymbals in the early band-probe evaluation. Creator's 2022 public-domain statement differs from the [pinned mirror's legacy CC BY-SA](https://github.com/studiorack/salamander-drumkit/tree/8b6faa8847b4c02f4b5dd42c1836c28ffbe89d33); do not repackage pending provenance decision. Historical normalization makes absolute energy curves unsuitable.
- [FreePats MuldjordKit](https://freepats.zenvoid.org/Percussion/acoustic-drum-kit.html) is a literal .sf2 (single acoustic kit recorded 2010, later stereo port CC BY 4.0). Its [sibling SFZ map](https://github.com/freepats/muldjordkit/blob/main/MuldjordKit%2020201018.sfz) assigns distinct recordings to velocity zones, not merely gain. Prefer original 16-channel recordings for component analysis; the stereo variant's articulations are less detailed than Virtuosity for hats. This is a candidate for future validation, not part of the latest cymbal fit score.

Pre-fit strike comparison on three takes per extreme: crash's 6–12 kHz mean 300–800 ms power relative to that band's first 50 ms rose **14.6 dB** mid and **14.2 dB** overhead; 3–6 kHz increased **9.0/8.2 dB**; 250–750 Hz relative tail fell. Top-band direction held in all nine soft/hard pairs for each mic, but only six takes underlie them. Full-note crash E90 was not monotone. Ride 150–650 ms slopes became less steep in 1.5–3 kHz (**−13.5→−3.2 dB/s** mid, **−15.8→−7.8** OH) and in 3–6 kHz (**−27.2→−11.6** mid, **−27.4→−16.4** OH), with no corresponding rise in 6–12 kHz relative tail. Hat results were weak/mixed when withholding intermediate layers as well as takes. Model **specific** frequency groups at different times; do not make all resonances longer with strike strength.

### Latest renderer, exact setup

Standalone validated_cymbals/cymbal_model.py + sibling profile.json (NumPy, SciPy). Import RATE and synthesize; call synthesize("crash", strength=.75, seed=304, policy="combined"). Dry mono 24 kHz; default length 3.8 s. For an audition use attack_match=True to match first-50-ms broadband RMS across variants (the later delivered four-instrument A/B matched *total energy*, not attack RMS).

Each of five groups, frequency edges **[300,750,1500,3000,6000,10500] Hz**, uses **16/27/44/66/92** log-spaced jittered modes with explicit seeded random phase and gain, light phase modulation, and normalized diffuse band noise. Mode carrier fraction per band is [.32,.35,.42,.39,.30] crash and [.42,.45,.52,.40,.23] ride. Banded noise is FFT-masked seeded white noise, not a sample. Dense modes reduce accidentally singled-out pipe tones.

    u = clip((strength - .56) / .32, -1, 1)
    C_i(t) = sqrt(m_i)*summed_modes_i(t) + sqrt(1-m_i)*band_noise_i(t)
    dB_i(t,u) = base_i(t) + use_attack*u*attack_i + use_decay*u*decay_i(t)
    y(t,u) = (1 - exp(-t/.00065)) * sum_i(C_i(t) * 10**(dB_i(t,u)/20))

The soft/medium/hard anchors .24/.56/.88 are arbitrary control points ordered like the recordings, not measured force. Each group contour interpolates between centers of windows with edges **[0,8,20,50,90,150,240,360,520,720,960,1250,1580] ms**. Extrapolate after final center using terminal slope forced to fall 13–52 dB/s. Apply final 42 ms fade and optional 5 ms raised-cosine choke; strength=0 is exact silence. Separate overall gain divides by synthesized first-50-ms RMS, then scales by .055*min(strength/.24,1)*10**((strength-.56)/.32*g/20), where g is fitted broadband attack gain per unit u. In attack-match mode use fixed .055 RMS. This gain is calibration, not an ensemble mix decision.

#### Fit and score

Downmix and antialias to 24 kHz, align via 1 ms smoothed high-passed onset estimate. Measure each band/window through a 6th-order Butterworth analysis filter; each feature is 10 log10(P_band,window / P_broadband,0–50ms) (mean powers). Gain-only baseline is the mean learned contour, not a straw-man stock voice. Half of hard-minus-soft mean-feature difference gives slope; early duration-weighted slope is the band excitation/attack offset. Subtract it to get late residual, zero that residual during the initial windows and smooth in later windows by [1,2,1]/4. Overall attack gain is learned separately from broadband power. This “attack” chiefly measures initial spectral balance, not proven changes in physical rise time; “sustain” is a ring that may evolve or bloom briefly, not a flat ADSR plateau or literal damping.

Four controlled variants: (1) fixed learned shape + overall gain; (2) attack-only, changing each band's initial excitation and retaining that change along the shared envelope; (3) decay-only, changing relative post-attack contours while leaving early balance fixed; (4) combined. Train on layer 1–3 mid mic RR1–3. Choose shrink and architecture via training-only leave-one-RR-out CV with 35% early, 65% late dB MAE. Combined selected for both (crash slope multipliers attack .7/decay 1, ride 1/1). Freeze profiles **before** accessing RR4. Score actual renders, four previously unused seeds, against one new acoustic hit per layer (RR4). OH RR4 are same hits observed by another mic, not external performances. Test all-window error averages windows equally, unlike selection objective.

| Mid RR4 dB MAE (early 0–50 ms / tail 50–1580 ms / all) | Crash | Ride |
|---|---:|---:|
| Fixed gain-only | 2.284 / 2.689 / 2.587 | 1.754 / 1.566 / 1.613 |
| Attack only | 2.243 / 2.722 / 2.602 | 1.682 / 1.491 / 1.539 |
| Decay only | 2.302 / 2.289 / 2.292 | 1.743 / 1.298 / 1.409 |
| Combined | **2.251 / 2.256 / 2.255** | **1.654 / 1.172 / 1.293** |

Most benefit is in the tail. OH crash all-window error 2.635→2.168; OH ride 4.786→4.773, so no useful mic-independent ride win. Same-kit known-strength new strikes only; no proven interpolation at held-out physical velocities, new cymbals, or audible preference. Delivered 24.78 s joint A/B fixed at 0 and fitted at 12.64, each in crash/ride/high center tom/low center tom order, each soft-medium-hard, paired total energy matched before edge fades. Earlier bright-metal approval was not approval of these new models.

### Artifacts and next checks

- **Runnable:** the companion [research source](README.md), validated_cymbals/cymbal_model.py + profile.json (no raw audio); fit.py, selection-frozen.json and test-report.json hold validation. audition.py + audition-cues.json reproduce the standalone 27.2 s attack-matched preview (fixed/fitted crash 0/6.8, ride 13.8/20.6).
- **Refit:** python fit.py --train-only expects original decoded 48 kHz stereo mid WAVs in ../cymbal_refs/raw_wav/{crash,ride}_vl{1,2,3}_rr{1,2,3}.wav. Full fit.py also expects rr4/{mid,oh}_{crash,ride}_vl{1,2,3}_rr4.flac; FFmpeg decodes the held out. In the pinned source tree names are e.g. Samples/mid/crash/mid_crash_crash_vl1_rr4.flac and Samples/oh/ride/oh_ride_ride_vl1_rr4.flac. Keep raw files out of runtime.
- **Earlier experiments:** cymbal_fit/{README.md,acoustics.py,fit_current.py,fit_band_probe.py,preset_pack.py,reproduce.sh} and rock/ profiles; cymbal_fit/tube_check/{README.md,analysis.json,check_tube.py}; cymbal_v2/pipe_diagnostic.py and manifest; cymbal_v3/{CRASH-METAL.md,crash_metal.py}; cymbal_dynamic/{compare.py,results.txt,overhead.txt,robust.txt}. Joint preview script/cues in percussion_envelope_delivery/ with corresponding tom source and profile.

Check an independent acoustic kit, same articulation/mic role, with no refit before calling this transferable. Hold entire intermediate layers out when a sufficiently deep bank is available. Measure narrow modal concentration and attack versus later wash alongside spectral score. A/B the user-preferred sharp crash/shorter ride against new dynamics and stock at identical events, seed and matched gain, in sparse ~70 BPM material first and Amen second. Verify native natural-tail limits, independent per-ID choke/opening, deterministic seed, and legacy Pocket exactness before moving the model into default serialized kits.

---

## Amen break: from a listening test to bounded kick and snare fitting

### A common performance for all comparisons

Gregory C. Coleman played the break on the Winstons’ 1969 recording “Amen, Brother.” The comparison was a transcription, **not a replay of the original audio**. We followed Rowan Oliver’s TUBS notation and Patrick Ainsworth’s measured offsets ([article](https://www.gmth.de/zeitschrift/artikel/1224.aspx), [Table 2 SVG](https://storage.gmth.de/zgmth/media/1224/Ainsworth_Microtiming_Tab02.svg)). There are 67 events in the original four bars; ten masked timings were placed on the grid and velocities were authored, not measured strike forces. The rendered bars accelerate from about 136.83 to 139.98 BPM; their total is 6.946 s versus about 6.963 s in the AudioLabs mix. The initial A/B repeated bars 1–2 after the original four and used 10.8 s per take. It compared native Pocket (kick, snare, single hat standing in for ride and crash) with Rock (native kick and snare, shorter-ring synthetic ride, sharper crash). Later controlled comparisons used just the original four bars and froze event times, velocities, and cymbals.

| Reference | What it was used for | Limitation |
|---|---|---|
| [Wikipedia in-context Ogg](https://en.wikipedia.org/wiki/File:The_Amen_Break,_in_context.ogg) | Original listening comparison; break approximately 4.59–11.55 s in the clip; direct broad-band check | Non-free original recording, link rather than bundle; mix includes overlaps and a transfer chain |
| [AudioLabs Erlangen Amen demonstration](https://www.audiolabs-erlangen.de/resources/MIR/2016-IEEE-TASLP-DrumSeparation/AmenBreak) | Mix for chain fitting; estimated kick and snare stems for onset-aligned shape measurements | Algorithmically separated estimates, **not** independent original microphone stems. Cymbal estimate combines ride and crash; bleed matters |
| [Library of Congress registry announcement](https://blogs.loc.gov/now-see-hear/2026/05/25369/) and [direct listening clip](https://tile.loc.gov/storage-services/media/recordedsound/Amen-Brother_The-Winstons_1969.mp3) | Additional digital transfer checked after the main fit; break roughly 2.13–9.07 s in 29.96 s clip | Same performance, not a new validation kit or proven archival master; not used for fitting |
| [Virtuosity Drums pinned raw files](https://github.com/sfzinstruments/virtuosity_drums/tree/9f04cf9a734527edfbb0a4eee1f674e45bbf71bc) | Clean, close-miked soft-snare follow-up | Another kit, not Coleman’s; layer order is not physical force |

Do not pack the original recording or separated audio with the implementation. The synthesized A/B, event map, measured aggregate features, formulas, and fitted values are enough to show what changed. AudioLabs and Wikipedia differed by several dB in some bands; a check against a second transfer of the same playing is useful but not independent validation.

### EQ versus changing the source

An optional comparison chain over the **same** dry Rock performance was a two-pole Butterworth high-pass at 176.225 Hz, a peaking biquad at 758.466 Hz with +4.130 dB and Q = 0.55, and a one-pole Butterworth low-pass at 6 kHz. The fit minimized weighted RMS across 14 bands (35–11800 Hz overall) of Welch power in dB after subtracting the weighted mean gain difference, with a small penalty of 0.06 per dB of presence boost. Fit bars 1–2; check bars 3–4. On the AudioLabs mix the held error dropped from 9.03 to 4.16 dB, but the Wikipedia transfer across the four bars went from approximately 5.58 to 5.61 dB. Therefore the EQ is a useful demonstration of coloration, not evidence of a universal fix, and should stay out of the instrument. [Rodney Mills’ account of his career](https://rodneymills.com/about-rodney-mills/) supports the LeFevre Sound/Winstons connection; an [attributed recollection](https://www.dogsonacid.com/threads/original-percussion-kit-used-in-the-winstons-amen-brother.818380/) describes the recording equipment, but establishes no verified filter or compression settings.

The stock kick put about 59% of measured power below 90 Hz versus roughly 1% in the estimated stem; the stock snare concentrated too much in a narrow low band. The dry body redesign moved the kick toward the 110–220 Hz thud and split snare head, wire, and stick sound. The three-way audition was dry original Rock at 0:00, EQ-only at 0:07.68, and redesigned dry kick/snare at 0:15.36. Richard preferred that third take because he could hear the distinct drum pieces. The subsequent A/B used the exact delivered third-take PCM at 0:00 and the optimized take at 0:07.63, with the same timings, velocities and cymbals, shared gain, and no added room or master EQ.

### What the objective can and cannot learn

For each onset-aligned hit, compare the band power fractions and time-bin energy fractions, each normalized by its own total before applying dB. Measure weighted mean absolute error in feature space: no alignment against oscillator phase and no waveform matching. Fit parameters on bars 1–2 and freeze them for bars 3–4. In particular, **per-hit normalization removes absolute loudness**, so a score reduction does not establish that ghost/backbeat level contrast improved. Sparse one-shots are preferable for that test: use common gain, separate scalar ghost-to-accent energy ratio from timbral shape, compare well-excited bins in identical attack and decay windows, and use a gain-only null. An identical static filter cancels in the ideal binwise ratio; bleed, dynamic processing, and windowing invalidate exact cancellation. Mark overlapping windows rather than compensating for them with unconstrained model parameters.

#### Kick: six inharmonic modes, pitch settle and a short contact

Use a dry 24 kHz render lasting 0.29 s. With seconds `t`, strike velocity `v` in [0,1], and per-hit seeded RNG:

```text
P_i(t) = 2π f_i (1 + δ_i) [t + b_i s_i (1 − exp(−t/s_i))] + φ_i
x(t) = .18 (v/.8)^1.04 F(t) ×
        { (1 − exp(−t/.0014)) Σ_i a_i exp(−t/(d_i D)) sin(P_i(t))
          + g_contact n(t) (1 − exp(−t/.00025)) exp(−t/.003) }
F(t) = clip((.29 − t)/.04, 0, 1)
```

- Frequencies `f = [124.859479, 173.531720, 219, 66, 296, 387]` Hz.
- Modal gains `a = [.506973, .590000, .442201, .166455, .20, .14]`; decay scale `D = 1.035061`; contact gain `g_contact = .072643`.
- Base decay constants `d = [.037,.038,.029,.032,.020,.011]` s; pitch-bend depths `b = [.023,.150,.055,.030,.045,.060]`; settle times `s = [.009,.013,.011,.019,.007,.005]` s.
- `δ ~ U(−.007,.007)`, `φ ~ U(0,.22π)` independently per mode. Contact noise is Gaussian through a 280–2700 Hz order-2 Butterworth bandpass, normalized to unit standard deviation. Exact RNG ordering is in the implementation.

The eight learned controls are the first two frequencies, gains of modes 1–3, common decay stretch, gain of the 66 Hz mode, and contact gain. Fit 8 kick onsets and held 6; omit masked offsets. Use 12 kHz analysis, Tukey alpha .15 on 97 ms captures, 2048 FFT, kick spectrum bands [0,90,130,160,200,250,300,500,1000,2600,6000] Hz and time edges [0,8,18,32,50,72,97] ms. The onset search is within ±9 ms around the event, using a 4 ms energy envelope; it is not per-voice timing retuning. Objective: 0.67 × weighted spectral dB MAE + 0.33 × weighted time-energy dB MAE, with 0.18 quadratic anchor around the preferred dry prototype; the exact band weights, bounds, and `+.001` spectral/time fraction floor live in `fit_kick.py`. Bounded differential evolution, 2,388 evaluations. The fitted mid mode gain hits its lower bound; treat this as a useful preset, not uniquely identified physics.

#### Snare: distinct accent/ghost excitation, head, wire and tick

Render at 24 kHz for 0.26 s with a final 16 ms linear fade. The full waveform is `(head + wire + tick) × (v/.9)^p × fade`, with `p=.95` for accents and 1.18 for ghosts. For the head:
```text
phase(t) = 2π f0 [t + depth × .013 × (1 − exp(−t/.013))]
head(t) = .085 (1 − exp(−t/.0007)) Σ_i a_i k_i sin(r_i phase(t) + φ_i)
          × exp(−t/(d_i D))
r = [1,1.63,2.39,3.44,4.18,5.11,6.35]
```
`f0 = 191 Hz` accent or `180 Hz` ghost times seeded `U(.93,1.07)`; depth `.002+.007 clip((v−.2)/.7,0,1)` for accents, `.002` for ghosts. Use `k_i=fundamental` at `r=1`, `lower_heads` for the other `r<3.5`, `head_stack` otherwise. Fund phase `U(0,.18)` radians and the others `U(0,π)`.

| Base layer | Accent | Ghost |
|---|---|---|
| Head gains | .50,.11,.24,.38,.63,.54,.28 | .78,.11,.19,.30,.55,.30,.17 |
| Head decay (ms) | 31,19,23,29,35,25,18 | 35,17,22,21,27,18,14 |
| Wire gains | .083,.073,.047,.019 | .060,.027,.016,.006 |
| Wire decay (ms) | 35,31,22,12 | 27,20,14,9 |
| Fitted [fundamental, lower_heads, head_stack, low_wire, middle_wire, high_wire, D] | 1.280205,1.738138,.633382,.727270,.629988,1.337359,1.066871 | .888136,1.720982,.610686,.721670,1.042431,1.347897,1.039090 |

Wire: sum four unit-RMS bandpassed Gaussian noise streams (580–1250, 1150–2750, 2450–5300, 5100–9700 Hz). For each stream set `a=max(0,t−δ)`, seeded `δ=U(.5,2) ms`. Multiply by `(1−exp(−a/.0015)) exp(−a/(wire_decay×D)) (1+.19 sin(2π×57t+φ))` with seeded phase `U(0,2π)`. Apply the fitted low/middle/high wire gain factors to streams 1/2/(3,4). In the second and third streams multiply by `floor+(1−floor)exp(−a/τ)`: accent floors .62/.83, ghost .82/.94, `τ=6/7 ms`. Stick tick is 1450–6800 Hz filtered independent Gaussian noise with `(1−exp(−t/.0002))`, gain .049/.015 and decay 3/2 ms (accent/ghost). The voice’s optional `tape` voicing has a two-pole wire low-pass (3200/2800 Hz), ×.78 tick, ×1.10 head. This is a local voice color, **not** the separate master-EQ comparison and not a reconstruction of tape physics.

Snare onset: 1050 Hz high-passed stem, search [−12,+21] ms, 4 ms energy window; choose first ≥35% of local peak before the peak and lead by 1 ms. Measure 104 ms at 24 kHz with a 160-frame end taper for the spectrum. Band edges [0,160,300,550,1000,1600,2500,3700,5500,8500,12001] Hz, time edges [0,6,13,24,39,60,86,104] ms, fraction floors `1e−5`, objective 0.63 × weighted spectral MAE + 0.37 × weighted envelope MAE + 0.5 times mean squared log-parameter displacement from neutral. Fit/held counts = 4/3 accents and 6/6 ghosts. Mechanism multipliers are separately bounded per articulation and fitted via 560 differential-evolution evaluations (two synthetic seeds in training, three new seeds in held-out assessment).

| Held bars, weighted dB error | Preferred dry comparator | Hand tune | Optimized |
|---|---:|---:|---:|
| Kick | 4.672 | 4.705 | 4.222 |
| Snare accent | 3.748 | 3.495 | 2.454 |
| Snare ghost | 4.572 | 4.656 | 3.598 |

Accent improvement came from frequency balance (4.923 → 2.828 dB); its time profile worsened slightly (1.748 → 1.817 dB). Ghost frequency/time errors both improved (5.718 → 4.272 and 2.620 → 2.451 dB). Kick envelope error is still large (6.974 → 6.432 dB). In the optimized synth groove, snare 160–300 Hz share rose 6.85% → 15.88% (AudioLabs estimate 33.12%, stock 89.7%) and its 1–3 kHz fell 40.69% → 23.77%. An isolated synthetic 40 ms ghost-to-accent attack was −15.75 dB, compared with −16.30 dB preferred prototype; that is a synthetic check, not the historical target. With the dry optimized kit, broad whole-mix frequency-shape error against Wikipedia moved 6.367 → 5.524 dB and AudioLabs 4.003 → 3.340 dB. Do not use these errors as listening scores or evidence for unseen performers, kits or tunings.

### Soft close-mic one-shot pilot

The valid question is whether the same sample-free architecture can move toward low-strike acoustic recordings, not whether we can match one noisy historical ghost with a stronger attenuated backbeat. Use Virtuosity raw `Samples/snaremic/snare/snaremic_snare_center_vl{1,4,8,14}.flac` without sampler velocity gain: layers 1 and 8 fit; layers 4 and 14 held. Decode mono at 24 kHz; locate onset from 1 ms mean power at 1% of the first-quarter-second maximum (lead 0.5 ms); measure 100 ms. Tukey α .12, 4096 FFT and bins [80,160,300,600,1000,1800,3000,5000,8500] Hz; time edges [0,6,13,25,45,70,100] ms. Minimize .7 spectral + .3 energy-envelope dB MAE with a .18 squared log-ratio regularizer about the Amen ghost fit. Reuse seven synth controls, bounds [.28,3.6] × 6 and [.45,1.7] for decay. The velocity proxy is `.17+.26×layer/14`, not a force calibration, and fit and held seeds differ.

Held frequency/energy-envelope MAE moved **7.256 → 4.806 / 2.686 → 1.146 dB** versus Amen’s ghost profile on those two isolated hits. The fitted vector is `[1.150064,2.212274,.402734,.284269,.310594,3.449449,.769327]` in the same snare parameter order. This is a different-kit soft center profile, not a replacement historical profile or a validated continuous intensity-response curve. It did not fit the output gain curve or off-center hits; low-strength behavior elsewhere in the kit remains open. Prefer several quiet and loud takes with one mic and consistent articulation, then test a sparse ~70 BPM groove before returning to Amen as a stress test.

### Reproducibility artifacts for this section

Keep the paper/reference links and measured JSON in the bundle. Runtime sources, independent of reference recordings: `cymbal_amen_tune/kick_learned.py` + `kick-learning.json`, and `cymbal_amen_tune/snare_optimized.py` (coefficients inline). Numerical evidence: `snare-optimized-report.json`, `snare-optimized-groove-metrics.json`, `cymbal_amen_compare/chain-fit.json`, `cymbal_oneshot/pilot-report.txt`. The actual comparison events and design are in `cymbal_amen/{amen-events,amen-render-manifest}.json`; the snare fitter uses the separate unpadded reference-alignment map `cymbal_refs/amen_internal/amen_events.json`. The refitting scripts are `fit_kick.py`, `optimize_snare.py`, and `pilot.py`; the bundled copy uses a relative import path. Include `snare_wire.py`, `snare_tuned.py`, and `acoustics.py` if bundling refitting helpers and explicitly document their offline inputs and original relative paths. `chain.py` also needs the regenerated original Rock render and downloaded AudioLabs reference; `compare_transfers.py` needs the two supplied transfers and audition. Do not mistake a packaged renderer smoke test for verified regeneration of the complete fitting pipeline. No repo code or release defaults were changed in this study.

---

## Tom velocity, drum geometry, head tuning, and damping

### Status and scope

This is an offline, sample-free experiment, not a change to the Submediant runtime. The reusable prototype is shared by two center-hit presets; it is not yet a general physical drum definition. Richard said “These new tests are sounding a lot better” after the combined velocity-envelope audition and the Big Rusty size audition. That approves the direction collectively, not each voice or production integration.

### Reference and measurement

Data: [Virtuosity Drums, pinned CC0 source](https://github.com/sfzinstruments/virtuosity_drums/tree/9f04cf9a734527edfbb0a4eee1f674e45bbf71bc), `Samples/mid/{htom,ltom}/mid_*_vl*.flac`. The [publisher’s manual](https://versilian-studios.com/wp-content/uploads/2023/10/virtuositydrumsmanual.pdf) identifies the Boston shop house kit played by Austin McMahon, with velocity ranks formed from alternating crescendo/decrescendo strikes rather than calibrated velocities. Mid is a Samar stereo ribbon, so treat observed high-frequency response as conditional on this mic. Center high and low tom have 16 independent physical strikes at each articulation (one hit per layer, not 16 repeats per layer). Two center-hit presets are calibrated independently; no gain, pitch or response across sizes was assumed in fitting.

Decode FLAC through ffmpeg to 24 kHz mono float PCM. Smooth squared samples with a centered 24-sample (1 ms) boxcar; onset is the first sample whose smoothed power exceeds 0.0025 of the peak (about −26 dB); retain 12 samples before the detection and zero-pad or truncate to 600 ms. Filter the entire hit with a causal Butterworth bandpass (`butter(3,..., output='sos')` + `sosfilt`) for each band defined by edges [55,130,300,700,1600,3600,8000] Hz; window edges [0,12,35,90,180,340,600] ms. For band b and segment j, `E[b,j] = sum(filtered_band[b,t]^2)`. `E_total = sum(E)` is a proxy energy, not exact broadband energy (filters overlap); `P[b,j] = E[b,j] / E_total`. Work in `D[b,j] = 10*log10(max(P[b,j], 10^(-4.5)))`. For scored cells use median training P > 10^(-3.8), avoiding reliance on low-energy bins. Report arithmetic mean absolute dB error across scored cells and held-out hits. Attack is the first 35 ms, decay 35–600 ms. E90 is the first sample at which unfiltered broadband cumulative energy reaches 90% of the analyzed 600 ms hit.

#### Observed reference contrast

Initial exploratory measurement on 112 sample files, 8 articulations. Soft/strong are medians of bottom/top layer quartiles. The final fit uses only center hits. The descriptive shape scores below compare predicted **features**, not synthesized audio.

| Center articulation | Strong vs soft total band energy | E90, soft → strong | Energy before 35 ms | Energy above 700 Hz | Descriptive held-out fixed → velocity-shaped MAE |
|---|---:|---:|---:|---:|---:|
| High tom | +19.36 dB | 178 → 100 ms | 37.8% → 57.2% | 3.68% → 5.34% | 1.29 → 0.74 dB |
| Low tom | +21.98 dB | 366 → 236 ms | 20.5% → 34.3% | 0.42% → 2.26% | 1.55 → 0.86 dB |

Hard center strikes therefore changed the body and attack/decay balance, not just amplitude. Do not copy a universal “brighter and shorter when hit harder” rule: high tom off-center E90 was 264 → 260 ms despite brightness changes; floor-tom rimshot E90 remained about 150 ms while >700 Hz share fell from 62% to 17% as low body strengthened. Those are different strike/contact conditions, not extra training for the center preset. All 8 showed lower held-layer feature error with a velocity slope; the exploratory feature mask uses all-layer median, so rely on the final training-only mask for validation.

### Runtime-free prototype and ablation

Files to carry forward: `validated_toms/tom.py`, `validated_toms/fit.json`, `validated_toms/validate.py`, `validated_toms/validation.json`, plus reference preparation and exploratory measurement `velocity_tom/fetch.py`, `velocity_tom/measure.py`, `velocity_tom/report.json`. Reference FLACs are regenerated, not required for synthesis or for normal CI. The bundled validator uses the companion archive’s relative reference directory. Python requires NumPy and SciPy; reference validation also requires ffmpeg. A single-hit example: `python tom.py htom_center 0.75 high.wav --stage both`. CLI applies fixed 0.45 gain across invocations; package QA should separately assert final exported WAV headroom, not normalize each hit.

For v in [0,1], fit ordinary least squares on training data for each cell:
```
D[b,j](v) = intercept[b,j] + slope[b,j] * (v - 0.5)
gain_dB(v) = gain_intercept + gain_slope * (v - 0.5)
goal[b,j] = 10**(D[b,j](v)/10) / sum(10**(D(v)/10))
```
Clamped velocity is a normalized shape input, not physical strike force. Fit intercept and slope using layer v=(index−1)/15, training 1,3,5,7,9,11,13,15,16 and held 2,4,6,8,10,12,14. Fit seed-independent target profiles only on training. Selected training mean Welch peaks in the 65–250 Hz search band are 181.64 Hz high, 117.19 Hz low. These are observed-mode anchors, not measured isolated batter/reso pitches.

Synthesize length 600 ms with random-phase damped-by-envelope membrane modes derived by multiplying the anchor by [1,1.49,1.95,2.30,2.65,3.16,3.58,4.13,4.71,5.35,6.07,6.87,7.75]. Members are grouped by the six filter bands; normalize coherent carrier RMS within each band and blend colored noise. Modal contribution is 0.96 for a band containing modes, with normalized noise weight 0.12 below 700 Hz or 0.60 in higher bands; where no modes fall in a band, its carrier is only filtered noise. Use deterministic seed for each realization. Initial envelope control at each segment midpoint is sqrt(target band-energy / segment samples), linearly interpolated in amplitude, anchored at 0 initially and 0.12 times last control at 600 ms. Iterate five times on each **synthetic** band, multiplying controls by sqrt(target power / achieved power), bounded to [0.3,3] per iteration. Sum the band audio and apply common gain to yield target full-hit broadband energy. There is no reference waveform, IR or recorded transient in this render. Envelope cutoff at 600 ms and approximate shape across crossover bands remain experimental. Carrier frequencies do not change with velocity in this prototype; modeled pitch glide could be a later independent ablation.

All four ablations retain the identical gain slope: fixed (gain only) uses no band-shape slopes; attack enables slopes within 0–35 ms; decay enables slopes after 35 ms; both enables all slopes. Renormalize shape globally after toggling. Indirect coupling from sum normalization and finite-band filter memory means an ablation can also influence the other scoring window. Validation measures emitted waveform after passing back through the measurement filters, averaging features across three synthesis seeds (20,21,22), then scoring held layer by held layer.

| Held waveform MAE (dB) | High all / attack / decay | Low all / attack / decay |
|---|---:|---:|
| Gain only | 2.01 / 2.47 / 1.71 | 2.51 / 3.30 / 2.02 |
| Attack only | 1.95 / 2.38 / 1.68 | 2.33 / 2.73 / 2.08 |
| Decay only | 1.81 / 2.43 / 1.42 | 2.20 / 3.23 / 1.56 |
| Both | **1.79** / **2.37** / **1.41** | **2.02** / **2.70** / 1.60 |

This is within-kit interpolation (only 7 held strikes per drum), not a statistical or listening claim. Decay has the larger overall effect here, particularly for high tom, but even the best combined result does not uniquely identify a physical damping mechanism. Separate note: the combined audition script `percussion_envelope_delivery/audition.py` matches cropped paired hit energy before applying the identical 35 ms tail fade, preserving each piece’s soft-to-hard hierarchy rather than peak-normalizing each hit. Gain-only tom cues high 8.48/9.06/9.64, low 10.30/10.88/11.46; fitted cues high 21.12/21.70/22.28, low 22.94/23.52/24.10. Hits use same paired seeds. The audition and JSON cue sheet are optional attachments, not source dependencies.

### Hardware observations and next controls

| Source | Known | Not controlled or documented |
|---|---|---|
| [Virtuosity manual](https://versilian-studios.com/wp-content/uploads/2023/10/virtuositydrumsmanual.pdf) | House kit, player, documented six mic channels/positions, many strikes. | No verified hardware sizes, head models, tensions, calibration of force or measured mic distances. GUI tuning is sampler pitch adjustment. |
| [Karoryfer Big Rusty](https://shop.karoryfer.com/pages/free-big-rusty-drums), [pinned CC0 sample mirror](https://github.com/sfzinstruments/karoryfer.big-rusty-drums/tree/f07ce00df34a46b6b08375be56fe116cf15782bc) | Szpaderski 14×14, 15×15, 18×16 and RMIF 22×16 (kick laid horizontally). All four as center hits in matched close-mic sample category. | Different shells, depths, heads/tuning not fixed, not known actual mic distance, and relative middle layer does not guarantee matched force across drums. |
| [Salamander original creator readme, reproduced](https://github.com/endolith/Salamander-Drumkit/blob/master/readme.md#original-readme) | Thick birch stave shells with rope tensioning; 12×7 rack tom with Aquarian Modern Vintage; 14×14 floor, Remo Emperor or Evans G2 (author unsure); 18×18 kick with Remo Pinstripe batter and coated Ambassador resonant head; 14×5 and 14×6 birch/mahogany snares with Evans coated Power Center Reverse Dot and Evans Genera Dry (most muffling ring removed), respectively. 14″ Stagg SH hat, 18″ Paiste Innovations medium crash, 20″ Paiste Rude Thin crash, 20″ Paiste PST5 medium ride. | No measured head tension, fixed-retuning protocol, consistent size axis. Second ride is ambiguously labeled. Creator’s later public-domain statement conflicts with CC BY-SA mirror metadata; no need to copy audio into this handoff. |
| [FreePats Muldjord](https://freepats.zenvoid.org/Percussion/acoustic-drum-kit.html) | 2010 kit, real layered SF2, CC BY 4.0, derived from original 16-channel DrumGizmo; stereo SFZ exposes four sampled toms and several cymbals. | No verified head specs, tensions, dimensions or joint strand of repeated tunings in the port documentation. |
| [SM Drums raw Reaper edition](https://smmdrums.wordpress.com/for-reaper/) | Main snare: 1965 Ludwig Jazz Festival 5×14; creator documents unprocessed/unnormalized samples, separate top/bottom/overheads and up to 127 layers × 4 RR for that snare. | No measured tension or controlled retunes verified. |
| [Gothenburg, Tuning the Snare Drum](https://hdl.handle.net/2077/77242), [direct six WAV listings](https://gupea.ub.gu.se/server/api/core/bundles/654e2363-6de0-42f9-8144-bf23f9bda991/bitstreams?size=40) | Same two drums (maple/brass) at low, medium, high physical tension, wires on/off; six audio files, first downloaded and verified as 24-bit mono PCM at 48 kHz. PDF §3.1/§3.2 and Media List index the conditions. | Pianissimo–fortissimo marked strikes are ordinal, force not calibrated; confirm capture/gain comparability from paper and controls. File redistribution permission not verified. Analysis-only and link to originals. |
| [SDDS data paper](https://www.open-access.bcu.ac.uk/13027/) | 10 snares, multiple dampings, 53 mic placements/channels; useful same-drum damping comparisons under matched mic. | Direct audio access and playback/redistribution rights not established. |

Big Rusty exploratory results, two independent round robins each: 14″ 95.2 Hz, 15″ 90.8 Hz, 18″ 61.5 Hz, 22″ 45.4 Hz (rounded identifiers are diameters, not notes). Procedure: select middle of available velocity labels (4/4/5/4), decode close mic to mono 24 kHz, align on 0.005 relative-power onset then use 20–250 ms Hann segment, zero-pad to 16384 and take strongest FFT bin in 34–225 Hz. This is not precise physical ground truth despite RR agreement; unpadded frequency resolution is about 4.35 Hz. The example file is a 4-second **acoustic** audition (14/15/18/22 at 0/1/2/3 s), discrete normalization of peak for each drum, hence not a cross-size loudness comparison. Source and pinned input paths: `percussion_hardware/check.py` and its sibling `big-rusty-tree.json`. The 22 was originally a kick, so the correlation is only directional. A useful **test** of size must vary known radius holding tension, membrane mass, shell, strike and mic controlled; a per-drum reference is only an anchor and size is not a license to interpolate a custom kit into these exact measurements.

#### Physics-informed controls and validation proposal

- Keep physical drum specification and event articulation separate. Possible controls: effective batter and resonant tuning, diameter/depth, free-head damping, coupling, optional muffler mode/level and strike position/force. Use anchored, monotonic physical relationships only where valid; moving a tuning knob should not run the entire patch through a pitch shifter, and varying size must not transpose noise or mic room response wholesale.
- Ideal single-head modal prior: `f_mn = j_mn/(2*pi*a)*sqrt(T/sigma)`, with radius a, membrane tension T (force per length), areal density sigma, and j a Bessel root. Actual drums couple two membranes through trapped air, with depth/radius, shell, added mass and damping altering the spectrum. Allow separate batter/reso priors. A minimal coupled model uses 2×2 mass-normalized stiffness proxy `[[omega_b²,c],[c,omega_r²]]`, eigenvalues positive for `|c|<omega_b*omega_r`; use eigenvalues to infer paired frequencies with separately measured gains/decays. Do not infer actual T or material solely from one radiated note. [Fletcher and Bassett, primary bass-drum experiment](https://physics.byu.edu/docs/publication/1492) and [Dahl, five toms at four strengths](https://www.speech.kth.se/qpsr/1997/1997_38_1_059-065.pdf) show why a shift of the entire spectrum is not equivalent to a head adjustment. Dahl reports more excited modes, shorter stick contact and an initial low partial frequency shift at greater force; Table 1 cites different bass-drum modal patterns with equal and reduced carry-head tension. That supports testing a strike-dependent pitch transient separately.
- Use known same-drum repeated tunings to test whether changing head-tuning parameters yields the direction of modal changes while retaining realistic strike intensity and wire response. First run Gothenburg per drum, tuning, matched ordinal hit and wire state, with fixed analysis windows/reference gain; report if capture gain or strike-position confounds cannot be resolved. For actual clean open reference recording: one drum, one mic and unchanged preamp, unchanged striker and marked strike location, capture 3–5 strikes per condition at low/mid/high velocity; document measured lug/self-resonance frequencies of both heads muted separately, then assembled open-head measurements, physical dimensions, coating/plies, gel/muffling and placement, shell, stick and mic distance. Change one parameter at a time and randomize/block strike order. Analyze 10–30ms pitch transient, 30–120ms modal peaks, 50–600ms band-dependent decay, and early/late energy; hold an entire intermediate tuning or all recordings of one drum out before evaluating. Compare to a sampler transposition null and gain-only null. Keep raw references optional/licensed, publish parameters and scripts, and do independent listening.

---

## How to represent this in Submediant

### Current seams and proposed ownership

| Layer | Current anchor | Proposed role |
| --- | --- | --- |
| Authored kit | `RockDrumKitDefinition`, `PercussionPiece`, `Membrane`, `CymbalExcitation` in `percussion_models.py` | Typed piece instances with stable IDs, each referencing a versioned acoustic model and preset. Preserve independent levels, stems and UI routing. |
| Performance | `DrumStrike`, `CymbalStrike`, `HatPosition`, `Choke` in `percussion_events.py` | Normalized strength 0–1 and explicit articulation. Keep timestamp and piece ID. Mechanical controls are events: open/close and choke should not masquerade as new strikes. If foot chick is wanted, make it explicit. |
| Dispatch | `PercussionKitFactory` and `create_kit_audio` | Resolve typed, immutable model config once; deterministic DSP from event + model + seed. No registry I/O or reference audio in the render loop. |
| Rendering | `MembraneAudio`, `WireAudio`, `CymbalAudio`, component tree | Use existing routing; model provides a band/modal voice and bounded tail. Separate room/EQ from the drum. Keep component panels descriptive and traceable without exposing every fit coefficient as a knob. |
| Serialization | `decode_device` in `equipment_model.py` | As inspected, `rock-drum-kit` JSON accepts only `level`, `seed`, `showComponents` beyond common keys. Typed Rock supports 1–16 pieces; the generic channel mixer allows 12. Do not advertise arbitrary JSON inventory or >16-piece kits as already implemented. |

Separate four kinds of data:

1. **Physical descriptor:** optional diameter and shell depth, shell/plate material, batter and resonant heads, measured head or lug frequency (explicit measurement kind and units), damping treatment, snare wire state, cymbal model/diameter/weight or thickness where known. Do not infer physical tension in N/m from one audio frequency. Leave unknowns null. A measured low peak or fitted modal center is an acoustic observation, not a head-tension reading.
2. **Acoustic response profile:** render implementation version, calibration anchors, band edges in Hz, time edges in ms, base and strength coefficients in dB with the exact denominator, output gain calibration, model-specific noise/modal carrier controls, fade/tail bounds, and choke behavior. Coefficients are versioned and immutable. Only band/control inputs the actual render consumes should be writable. Distinguish user-facing tuning from shifting a measured reference profile.
3. **Performance:** stable event ID and piece ID, frame, strength, strike zone/articulation and applicable implement (stick, brush, or mallet), hat position, choke. Don't pretend a kit with recordings for two positions supports a measured continuous strike coordinate. An authored continuous control later needs bounds and interpolation tests.
4. **Observation provenance:** bank, creator, pin, take/layer, mic, method/score, train/test split and known limitations. Provenance lives beside the model for reproducibility, not as a runtime import from the fitting data. Room and recording-chain emulation are separate optional render nodes or presets, not baked into the acoustic piece.

### Sketch: proposed contract, not accepted JSON today

```json
{
  "kind": "procedural-percussion-kit",
  "id": "small-club",
  "label": "Small Club",
  "modelVersion": "1",
  "seed": 338,
  "pieces": [
    {
      "id": "rack-1",
      "label": "High tom",
      "role": "tom",
      "model": "membrane-band-v1",
      "preset": "virtuosity-high-center-v1",
      "level": 0.5,
      "physical": {
        "diameterInches": null,
        "shellDepthInches": null,
        "batterHead": null,
        "resonantHead": null,
        "batterLugHz": null,
        "resonantLugHz": null,
        "damping": null
      }
    },
    {
      "id": "crash-left",
      "label": "Left crash",
      "role": "crash",
      "model": "plate-band-v1",
      "preset": "virtuosity-crash-v1",
      "level": 0.45
    }
  ]
}
```

Keep `model` (DSP implementation) distinct from `preset` (coefficients) and `id` (the player's physical target). A jazz preset can be three pieces; a Rush-inspired preset can reuse multiple tom/cymbal models with distinct roles, tuning, or surfaces. For big kits, first test grouping/outputs and memory, then decide whether to grow the 16-piece limit or use rack/group subcomponents. Grouping metadata should collapse panels programmatically, not collapse audio state. Keep per-piece routing stable regardless of list order; if continuing indexed outputs for compatibility, test serialization and reorder semantics.

For the first opt-in implementation, do not turn the illustrative field names into a migration by default. Verify latest repo rules and naming, use strict unknown-key and range checks, pin the sample rate and integer frame conversion, and use the existing parameter/DI contracts. Prefer a separate new kind or explicit model version that cannot silently reinterpret existing `rock-drum-kit`, `pocket-drum-kit`, or legacy `drum-kit` data. For a missing articulation profile, use a documented explicit fallback or reject it; don't interpolate between a bell and an edge by assuming they are adjacent on a linear axis.

### Work order and acceptance tests

1. **Pin legacy behavior.** Render golden Pocket and Rock fixtures using unchanged definitions, seeds, sample rates and gain. Preserve the authored/compatibility distinction, event decoding and binding resolution. Legacy audio should be bit-identical. Confirm the actual branch and its current requirements before editing.
2. **Bring in center tom + crash as opt-in.** Wire the real fitted prototype shape tables, not arbitrary EQ. Validate mono output, bounded frame count and finite samples, zero velocity silent, fixed-seed repeatability and seed diversity, stable routing by ID, no sample access, and a reproducible serialized round-trip. Preserve output headroom in mixtures, not via per-hit peak normalization.
3. **Protect state.** Two hats, two crashes and two same-model toms must respond independently. Same-frame hat position selects the new strike state's profile; strictly later closure can damp an already-open sound. The existing default 120-frame release is 5 ms at 24 kHz. A choke applied to one piece must leave other stems bit-identical before and after the event; do not add a foot sound to silent legacy `HatPosition`. Test block boundaries, short output frames, tail limits, negative-time/reversed event rejection, interleaved event order and partial renders.
4. **Validate the feature and the sound separately.** Test gain-only vs attack-only vs decay-only vs combined, same velocity and event map, both normalized-shape and common-absolute-gain metrics. Rerun the soft/mid/hard isolated A/B. Add a ~70 BPM sparse groove with matched events and genuine low-intensity strokes, then the faster Amen stress test. A held-out capture should not become the parameter-selection set. Treat two mics as sensitivity, not independent takes.
5. **Add remaining pieces deliberately.** Keep the ride as an engineering preview until it translates on overhead and in a groove. Fit hats by openness and explicit pedal articulation; model floor tom and rimshot only after their own sufficient data. Offer the Amen kick/snare as an alternate authored voicing. Profile per-hit time and peak allocation; the current cymbal prototype allocates dense oscillator-by-time matrices, so use chunking/cache optimization and a render-budget test before a large-kit rollout. Optimization should preserve fixed-seed output or version the change.
6. **Record evidence with the presets.** Give each release preset its source pin, parameters, unknowns, holdout type and listening outcome. A good in-bank fit is a reason to ship an opt-in audition, not to claim the model predicts arbitrary hardware.

### A useful next experiment on physical controls

Record one tom with the same stick, position, microphone, preamp and distance. Vary one of: batter tuning, resonant tuning, or damping; log the isolated head/lug frequencies and the assembled center tone. Strike each condition softly and firmly at center and off-center with repeated takes, capture room noise before hits, preserve gain and avoid a mastering chain. Repeat the design on a second diameter. Report pitch, partial balance and decay by band with uncertainty; only then decide which controls map across drums rather than only within a preset. A reference such as the [University of Gothenburg snare retuning archive](https://hdl.handle.net/2077/77242) can check direction before we record new data. It contains real retunings, but strike forces are ordinal and companion audio redistribution rights were not verified.

## Editorial outline for a future Substack post

1. **The pipe and the surf.** Open with the two listening failures, then explain why the meter and the ear were both needed. Distinguish the approved short-ring/bright-metal revision from the later band-model comparison; neither is an acoustic capture.
2. **Why we stopped training on a famous break.** The Amen recreation made musical weaknesses obvious, but overlapping hits and estimated stems can lead a fitter astray. “Bars 3–4 held out” is not “new drummer held out.”
3. **Same kit, different strikes.** Show two level-matched spectrograms or energy curves and the crash's high-band tail ratio. The counterexample is the harder center tom that gets shorter. Add a separate Big Rusty physical-size clip with a causality disclaimer.
4. **The synthesis recipe.** Split one modeled hit into bands; explain seeded resonances and noise, excitation vs damping, and why no sustain knob was assumed. Put equations and actual profiles in a technical sidebar.
5. **Honest wins and remaining tests.** Show the held-out table and the ride’s mic caveat. Describe the slow-groove protocol as a next test, not a performed result. Feature scores complement listening rather than substitute for it.

For publication, use original charts, synthetic audio, and properly credited CC0 excerpts if desired. Link to the Winstons clip and any research datasets rather than embedding or redistributing them. Do not guess that the original recording had no EQ or assert precise historical mic settings. Do not report audition preferences as blinded study results.

### Paste-ready Codex brief

> Read this handoff and the companion source archive. Verify the current Submediant branch and repo requirements. Keep legacy Pocket and Rock renders unchanged. Plan an opt-in procedural percussion profile for crash and center high/low tom behind the existing typed event, kit, factory and routing abstractions. Import the actual final fitted coefficients and verify repeatability without reference audio or new runtime I/O. Preserve per-piece choke and hat semantics. Add regression and serialized round-trip tests plus a sparse soft-hit audition fixture. Treat the ride and other incomplete articulations as experimental unless separately validated. Send back the proposed schema/compatibility plan, tests, and remaining limitations before changing the default kit.

---

## Reproducing the auditions and checks

The companion [research source directory](README.md) stores all four later audition profiles (crash, ride, high tom and low tom), the Amen kick/snare prototypes, raw input manifests, fitting scripts, and the unrounded verification reports. It does not contain acoustic audio or the current Submediant checkout. Read its README first. The combined audition script runs on NumPy/SciPy alone; the optional refits need original reference bytes and FFmpeg.

```sh
python smoke.py
python percussion_envelope_delivery/audition.py
python fetch_references.py cymbals toms snare  # offline fitting inputs; optional
```

The verified score is an error on the reported feature, not evidence of authentic hardware simulation. The verified reproduction is a byte-identical render of the combined velocity audition in the recorded environment; older experimental scripts and the full historical refitting chain were not replayed end-to-end. The smoke check exercises seven synth voices for finite output, repeatability and seed diversity, and the standalone cymbal choke. It does not test integration or old songs.

**Audio editorial sequence:** Rock versus Pocket → diagnosis of tube-like ringing → dry second sharp crash → same-performance EQ versus source redesign → frequency/energy fitted Amen → isolated strength comparison → acoustic physical-size comparison. First compare each new voice on its own. Put the identical sparse rhythmic phrase under the voices only after individual articulations sound right. This avoids fitting a famous mix's bleed, overdubs or transfer as if they were characteristics of the drum.

