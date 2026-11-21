# Sample-free velocity cymbal pilot

`cymbal_model.py` renders 24 kHz dry mono ride bow and standard crash. It needs NumPy and SciPy, not source audio or a sampler. Load `profile.json` beside it. Profiles are numeric energy-envelope estimates, not retained reference waveforms. The model excites distinct dense inharmonic modal and band-limited diffuse components, avoiding the stock sparse low-frequency resonance. The fitted controls operate by frequency group. They should not be interpreted as recovered physical damping constants.

```python
from scipy.io.wavfile import write
import numpy as np
from cymbal_model import RATE, synthesize
x = synthesize("crash", strength=.75, seed=304)
write("crash.wav", RATE, np.clip(x, -1, 1).astype(np.float32))
```

## Model variants

- `fixed`: common learned envelope across intensities, with a separate gain curve.
- `attack`: velocity changes the initial balance between spectral groups, sustaining that gain change along the group's existing envelope.
- `decay`: same initial excitation mix; velocity changes the bandwise post-attack contour.
- `combined`: both branches. The effective contour may have early buildup, changing decay rates, and differently sustained frequency groups.

These are exploratory models, not replacement Submediant presets. `attack_match=True` pins whole-signal first-50-ms RMS across velocities and variants. The default instead uses an independently learned attack gain, extrapolated outside the recorded layer range. The 0.24, 0.56, 0.88 synthesis strengths are chosen anchors for ordered sample layers rather than measurements of stick velocity. Continuous contours interpolate within those anchors, but the experiment only tests known layers on new takes.

## Fit and holdout

Fit source: [Virtuosity Drums, pinned CC0 release tree](https://github.com/sfzinstruments/virtuosity_drums/tree/9f04cf9a734527edfbb0a4eee1f674e45bbf71bc). Train on the mid mic, velocity layers 1–3, round robins 1–3. Select slope shrink and architecture by leaving each training RR out in turn on extracted contours. Optimize training objective 35% attack / 65% tail mean absolute dB error. Freeze selection before decoding any RR4 audio. Evaluate the rendered signal, not just the regressed contour, on RR4 at each velocity and four synthesis seeds unused by selection. Overhead version of the same held-out acoustic hits is a microphone sensitivity check rather than additional performances. This is one physical cymbal per articulation, with a small holdout and no kit-generalization claim.

Measured feature: five 300–10,500 Hz bands, twelve windows spanning 0–1.58 seconds; each band-window's mean power is expressed in dB relative to broadband first-50-ms mean power. Early = first 50 ms, tail = 50–1580 ms. Test scores (dB MAE, mid mic):

| Variant | Crash attack | Crash tail | Ride attack | Ride tail |
|---|---:|---:|---:|---:|
| Fixed | 2.284 | 2.689 | 1.754 | 1.566 |
| Attack only | 2.243 | 2.722 | 1.682 | 1.491 |
| Decay only | 2.302 | 2.289 | 1.743 | 1.298 |
| Combined | 2.251 | 2.256 | 1.654 | 1.172 |

Primary conclusion: velocity-conditioned post-attack contours account for most of the measured improvement. Results should not be described as perceptual listening scores. The improvement largely disappears for the ride on overhead; the crash keeps most of its gains across the second mic.

`fit.py --train-only` uses the project's scratch source bank at `../cymbal_refs/raw_wav/` (48-kHz pinned mid-mic decoded WAV files). `fit.py` additionally expects the original pinned mid and overhead files in `rr4/` (e.g. `mid_crash_vl1_rr4.flac`). The training source is not needed for the renderer or the audition. `audition.py` makes a 27.2 s mono listen file at matched first-50-ms attack RMS. Fixed/fitted crash starts at 0:00/0:06.8; fixed/fitted ride starts at 0:13.8/0:20.6. Each group plays soft, medium, hard strikes.
