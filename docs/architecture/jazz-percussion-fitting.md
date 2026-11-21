# Jazz percussion fitting

The Rock v2 kit directly adopts Dot's coherent drum/cymbal synthesis models.
The separate `chicago-jazz` studio tests Dot's **audio fitting techniques** on
hi-hat/snare attacks. It changes ranged controls, not synthesis by song name.

## Reference and scope

The fitting source is bassimat's CC0 [Displaced Hat Chicago Style, 120 BPM](https://freesound.org/people/bassimat/sounds/853459/).
The held-out arrangement is the same author's [Swing Chicago Style, 120 BPM](https://freesound.org/people/bassimat/sounds/853456/).
The author identifies these as loops made with the iPad Jazz Drummer app. They
are programmed examples, not independent recordings of a live kit. Analysis uses
the publicly offered HQ MP3 previews, decoded to mono 16-bit 24 kHz; no login-only
original WAV, source separation, or isolated-stem claim is involved. Downloaded
media stays under ignored `build/jazz-fitting/`. Production uses no reference PCM.

[The evidence report](../inspiration/jazz-percussion-fit/fit-report.json) records
source SHA-256s, candidate frames, fitted controls, seeds, versions and scores.
These are experiment results, not a new platform requirement or a claim that the
parameters identify physical properties of the source instrument.

## Procedure

`scripts/fit_jazz_percussion.py` reuses Dot's analysis helper in the research
bundle. Production rendering never imports the bundle. The script:

1. Detects attacks using positive multi-band RMS flux, a 90 ms minimum spacing
   and fixed thresholds. Hat candidates additionally fall near beats 2/4 and have
   dominant high-band energy; snare candidates have strong 200–1500 Hz energy.
   Candidate selection is fixed before fitting. This is a heuristic, not a stem
   extractor: hats may include ride/snare-wire bleed and snare attacks other drums.
2. Uses Dot's 1 ms RMS onset alignment (7% threshold, up to 1 ms pre-roll), then
   compares 120 ms attacks. Both candidate and generated windows receive the same
   causal Butterworth band mask: 6–11 kHz hats, 200–4500 Hz snare. Filtering begins
   at the crop boundary; this is an additional attack-boundary approximation.
3. Uses Dot's 512-point STFT features with 10 ms hops, normalized spectral and
   micro-time energy, and evolving band energy. Distances are dB MAEs with Dot's
   floors (-56 dB spectrum, -48 dB time, -47 dB motion); weighted objective is
   .42 spectrum + .38 envelope + .20 evolving spectrum. Scale invariance excludes
   recording gain from the fit. Musical strength is fixed at .56 for fitting.
4. Fits existing typed controls with bounded differential evolution, seed 337,
   population multiplier 5, 20 iterations, no polishing. Up to 12 evenly spaced
   training candidates and synthesis seed 338 are used. Controls are rounded to
   their actual typed precision before the final scores. The script scores
   continuous candidates during search, so it is not an exhaustive search of the
   quantized space.
5. Freezes those quantized controls before scoring the other arrangement, using
   new synthesis seeds 991/992/993. Neither those seeds nor that clip drive tuning.

The fixed result is hat brightness 11.8 dB, damping 0.1/s, noise gain .84; snare
pitch -.1 semitone, damping 0, noise gain 1.98, wire gain .14. These are ordinary
`AcousticControls` in a reusable two-piece studio. Brightness and snare noise gain
approach their bounds; noise/wire gain are coupled. Treat this as a useful preset,
not a unique identification. One training synthesis seed is a further limitation.
No damping is fitted from unobserved long tails; complete natural profiles and
finite releases remain intact. The first 120 ms does not validate long decay.

Training weighted distance changed 4.826→3.297 for hats and 5.897→5.299 for snare.
Held-out distance changed 4.188→3.182 (**24.0% lower**) for hats and 5.479→4.753
(**13.3% lower**) for snare. These scores support transfer to another pattern/mix
from the same synthetic source family, not hardware fidelity or perceptual proof.
The experiment baseline is the initial Rock v2 voice with neutral controls.
After audition, the fitted hi-hat controls were accepted as the Rock kit default;
the snare tuning remains specific to the jazz studio. The reported before/after
scores retain that original neutral baseline.

## Reproduce and audition

Install the normal macOS/Linux dependencies from
[the setup guide](../production/full-song-video.md), including SciPy. With the
public previews decoded to `build/jazz-fitting/reference.wav` and `holdout.wav`:

```sh
python scripts/fit_jazz_percussion.py
python -m submediant audio examples/performance/chicago-jazz.song.json build/jazz-fitting/jazz.wav --studio studios/chicago-jazz.equipment.json --binding examples/performance/chicago-jazz.binding.json --video build/jazz-fitting/jazz.mp4 --fps 12
```

The checked-in song is an authored eight-bar, 16-second swung hat/snare study,
with varied strength and explicit ghost/accent comping. It is not a transcription
of the source loop. It exports 19.2 seconds including the declared maximum hat
tail. The studio routes each piece to its own mixer strip with fixed 18 dB input
gain. No per-hit normalization or hidden mastering is used. `jazz.wav` is the
normal compiled output; a loudness-matched default-control audition can be kept
as a separate build artifact. Keep masters lossless and create an AAC-LC copy for
browser playback, verifying decoded samples/levels as in the equipment guide.

Tests cover profile/reference fidelity, resource guards, injected controls,
causal close/choke behavior, block invariance, disk cleanup and identical-score
reuse with default versus fitted equipment. The slow full ensemble verification
also checks every lossless decoded sample, timed frames and actual stems.
