# Cymbal fitting references

Use these as calibration and validation inputs only; the Submediant kit should continue to synthesize audio. No raw audio needs to be added to Submediant.

## Primary bank: Virtuosity Drums (CC0 1.0 Universal)

[Creators’ repository](https://github.com/sfzinstruments/virtuosity_drums/tree/9f04cf9a734527edfbb0a4eee1f674e45bbf71bc) · [license at pinned commit](https://github.com/sfzinstruments/virtuosity_drums/blob/9f04cf9a734527edfbb0a4eee1f674e45bbf71bc/LICENSE). Versilian Studios and Karoryfer Samples’ acoustic jazz kit, played with sticks by Austin McMahon and recorded at Virtuosity Musical Instruments in Boston. No EQ, normalization, downmix, resampling, artificial fade, or tail crop was performed while preparing `raw_wav` (mid microphone) and `raw_oh` (overhead); originals decoded from FLAC to 48 kHz 24-bit stereo WAV. Stems abbreviated locally:

- `hhc`: closed hat; `hho`: open hat; `hhh`: half-open hat; `hh34`: three-quarter-open hat; `hhp`: pedal hat; all from `Samples/{mid,oh}/hh/`.
- `crash`: ordinary crash (not sizzle), `Samples/{mid,oh}/crash/`.
- `ride`: ride bow; `ridebell`: ride bell, `Samples/{mid,oh}/ride/`.

Each `vlN_rrN` suffix retains source velocity layer and round robin. `raw_wav` contains 84 WAVs across the above articulations; `raw_oh` contains four alternate microphone versions at layer 2 / RR 1, not independent performances. `processed` is a rescue source from the CC0 Ferrosíntesis crates, with deliberate fades/1.2 s bank caps on hats/ride; **do not use for tail measurement** when raw samples are available.

## External held-out bank: Salamander Drumkit

[Original creator’s release page](https://rytmenpinne.wordpress.com/sounds-and-such/salamander-drumkit/) reports that Alexander Holm placed the original garage recordings in the public domain in 2022; [StudioRack mirror](https://github.com/studiorack/salamander-drumkit/tree/8b6faa8847b4c02f4b5dd42c1836c28ffbe89d33) maintains its legacy CC BY-SA notice. Files under `salamander` are overhead microphone files, losslessly decoded from that mirror with no additional processing. The original readme warns peak normalization at authoring time can cause a small terminal pop. Prefer the unambiguous CC0 Virtuosity bank for shared comparisons; if reproducing a Salamander waveform, credit Holm and preserve the mirror’s license information. Known instrument mapping from [original README reproduced by endolith](https://github.com/endolith/Salamander-Drumkit/blob/master/readme.md):
- `hihatClosed_OH_F_1` and `hihatOpen_OH_F_1`: 14-inch Stagg SH.
- `crash1_OH_FF_1` / `crash1_OH_P_1`: 18-inch Paiste Innovations medium crash.
- `crash2_OH_FF_1`: 20-inch Paiste Rude Thin crash.
- `ride1_OH_MP_1`: Paiste 20-inch PST5 medium ride. The readme inconsistently labels both rides as ride 1 in its equipment list; do not infer exact model for `ride2` from it.

## Measurement caveat

`reference-metrics.csv` shows coarse checks (4% peak onset, first 60 ms Welch power/centroid, full-file energy decay to −20 dB). It is not the fitter’s loss. Matched mid and overhead hits reveal different spectra without changes to articulation; Salamander differs in cymbal, performer, acoustic space, and mic. Treat apparent cross-kit precision or a single target brightness as misleading. A 17/18-inch crash and 21-inch ride were available for topology-independent anechoic verification via the [University of Iowa source](https://theremin.music.uiowa.edu/MIS-Pitches-2012/MISCymbals2012.html), whose [terms](https://theremin.music.uiowa.edu/MIS.html) allow use for any project; downloads timed out from this workspace and were not analyzed.
