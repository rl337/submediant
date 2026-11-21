# Submediant percussion research bundle

Read the [Submediant drum synthesis handoff](submediant-drum-synthesis-handoff.md) first. This is archived research code, not part of the production renderer. No audio recordings are checked in. The synthesizers require no reference samples at playback time.

## Run

Run these commands from this directory. The tested Python environment is separate from Submediant’s runtime dependencies.

Create a Python 3.11+ virtual environment and install `numpy` and `scipy`; see `environment-tested.txt` for the versions verified here.

```sh
python smoke.py
python percussion_envelope_delivery/audition.py
python validated_toms/tom.py htom_center .75 high.wav --stage both
```

The combined audition writes its WAV and cue JSON into `percussion_envelope_delivery/`. The WAV is ignored; the generated cue JSON should match the checked-in copy. Baseline = identical engines and seeds with velocity shape disabled, not stock Submediant; fitted starts at 12.64 s. Wave output uses the renderer, not reference samples.

## Optional refitting and historical analyses

The final cymbal fit and final tom fit can be re-run from the pinned bank. You need network access to the pinned GitHub files and local ffmpeg. The fetch helper verifies each input against the recorded Git blob SHA before decoding or writing the final dataset. Use a work copy: rerunning fits overwrites frozen fixture reports and parameters.

```sh
python fetch_references.py cymbals toms snare
python validated_cymbals/fit.py
(cd validated_toms && python validate.py)
(cd cymbal_oneshot && python pilot.py)
```

`cymbal_amen_tune/` has runtime kick/snare and evidence, plus research tools. For Amen refits, obtain the estimated stems and mix from the [AudioLabs source](https://www.audiolabs-erlangen.de/resources/MIR/2016-IEEE-TASLP-DrumSeparation/AmenBreak) separately if authorized. Scripts look for `Amen_KD.wav`, `Amen_SD.wav` and where applicable `AmenBrotherBreakNorm_MIX.wav` in `cymbal_refs/amen_internal/`. The two event maps have different clock domains; do not swap them. Transfer/EQ verification and historical experiments additionally require the exact original Rock and/or comparison render, pinned historical Submediant snapshot, and/or other cymbal samples named in their associated reference notes. These historical helpers are archived for inspection, not certified as portable end-to-end, and are not needed for the current audio or runtime smoke tests. The CC0 fetch helper prepares the final cymbal/tom/soft-snare fits, not every historical bank.

`percussion_hardware/check.py` compares the physical Big Rusty toms; the included compact tree manifest preserves the sample paths and original Git commit selected by the analysis. It downloads the eight short excerpts as needed. The code and coefficient files are evidence for the handoff, not release-level dependency or quality decisions.

The historical `velocity_tom/fetch.py` takes an externally obtained Virtuosity Git tree JSON; use the pinned `fetch_references.py toms` for the final reproducible fit instead.
