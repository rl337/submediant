# Cedar Changes — jazz arpeggio study

An original thirty-second, single-instrument listening study using the accepted
physical **Cedar semi-hollow guitar** (`cedar-electric-guitar`). The physical model,
handling and sympathetic-resonance implementation are unchanged. This uses the
native Cedar, rather than the older generic-guitar Cedar-room preset.

Sixteen bars of 4/4 at 128 BPM give exactly 720,000 samples / 30 seconds at 24 kHz.
The harmony is a ii–V–I with a VI7 turnaround and tonic 6/9 cadence:

```text
Dm9 | G13 | Cmaj9 | A7(b9) | Dm9 | G13 | Cmaj9 | C6/9
```

The second pass varies the arpeggio contours and dynamics. All 144 attacks have
explicit string assignments: 128 melody notes and 16 bass roots, using all six
strings and frets 0–12. The 2:1 swung eighths are encoded as 7,500 / 3,750-sample
onset spacings, not a playback timing effect. The final notes release at the end of
the score and retain their full physical tails. This is an authored musical probe,
not a reference-conditioned fitting or model-promotion result.

## Record and render

```sh
PYTHONPATH=src .venv/bin/python scripts/render_cedar_jazz.py --output build/cedar-jazz-study
```

Use a new directory. Configure another qualified FFmpeg with `--ffmpeg`.
The example uses the existing configured Sharp/Menlo static-plate proof backend.
The script performs source synthesis once, generating the performance movie and
retaining observations from that same open result. The focused board reuses the
existing native-size guitar hardware painter; it crops to the guitar rather than
shrinking the whole recording board. Live string meters and waveform/spectrum
read the actual samples. Harmony is read from `harmony.json` and is not encoded
in renderer branches. A presentation label overlay is applied without audio execution.

The main view is 1920×1080 at 12 fps. It lasts through the complete guitar/amp/room
response, then the connected audio graph and room/microphone positions each hold
for five seconds. Graph port selection explicitly omits unconnected diagnostic
interfaces while retaining those observations; selected and omitted ports are
recorded. Terminal stereo output ports remain visible. The main study keeps the
actual per-string and combined instrument observations available.

The authored chain is Cedar level 0.5 → clean amplifier gain 0.9, drive 0 →
cardioid microphone in the padded booth → stereo console. One mic capture feeds
both left and right at equal gain. The booth's dimensions/material coefficients
are authored approximations from the existing room preset. No additional EQ,
compression, limiter or automatic level normalization is applied.

## Generated inventory and verification

The output contains the WAV, independent observation bundle, original performance
movie, context presentation, final lossless ALAC movie, AAC-LC playback derivative,
cut-check images and JSON manifests. `study.json` identifies the delivery roles;
`recording.json` binds authoring input hashes and observation costs.

The measured local output is **32.544958 seconds of audio**, including the full
finite decay, and **42.583333 seconds of video** including the ten-second context
outro and final fractional video frame. The original PCM remains exact in the
lossless video. The AAC copy is separately identified and checked for rate,
channels, duration, finite non-silent levels and headroom. Final decoded frame count
and both context cuts are checked against this recording's retained plate images.

Retaining Cedar's output, dry/sympathetic and all six strings needs 11,710,801
records for this arrangement, exceeding the small-fixture ten-million default.
The example explicitly injects a **12-million-record** limit, preserving all other
project limits. The preflight predicts about 94 MB retained data, 189 MB temporary
work and 1.3 MB bounded observation working memory. This is local to the example;
reading the bundle also uses that explicit bound (`--max-records 12000000` for the
static-plate proof). Global defaults are unchanged.

After recording, presentation finishing can be repeated without source execution:

```sh
PYTHONPATH=src .venv/bin/python scripts/render_cedar_jazz.py \
  --finish build/cedar-jazz-study --ffmpeg "$PWD/build/recording-tools/ffmpeg"
```

Parents and an existing valid context are verified before reuse. Generated final
media can be regenerated from the retained source/movie; the source WAV is preserved.
The complete first recording is reproduced from the checked-in JSON inputs, not
from private research data or an external score. Native model data ship with the
package. Tests: `test_cedar_jazz_score.py`, `test_cedar_observation_profile.py`,
port-selection cases in `test_component_exposure.py` and the actual rendering proof.
