# Five Solos / Chrome Pedalboard

One solid-body electric plays five original solo passages on a single tabletop
rig. Each starts with the same dry reference lick. The selector then sends the
riff and solo into the chosen pedal chain. All returns feed the main stereo
mixer and its post-mix mastering row. Hard adjacency constraints keep the guitar
beside the selector and each pedal chain together in signal order.

| Start | Solo | Signal path after the selector |
| --- | --- | --- |
| 0:00 | Clean melodic | Compressor → Chorus → Reverb |
| 0:14 | Blues-rock | Overdrive → Short delay |
| 0:28 | Hard-rock lead | Distortion → Flanger → Delay |
| 0:42 | Psychedelic fuzz | Fuzz → Phaser |
| 0:56 | Neoclassical finale | Tremolo → Reverb |

The finale plays the same held chord and short answering note twice. The dry
pass starts at 0:56, the tremolo/reverb pass at 0:59, and the solo at 1:02.5.
The held chord exposes the pulse and the space after the short note exposes
the reverb tail.

The cleaner path uses a slow-attack, high-threshold pedal compressor and a
lighter chorus/reverb blend. Each mixer return has its own input calibration.
The blues-rock section uses heavy soft saturation with a darker return EQ. The
finale uses E harmonic minor, repeated B pedal tones, and diminished arpeggios
over tremolo and a short, low-mix reverb. A higher resolution and a bass cut
on the finale return keep the direct guitar clear through the tail. Fast
same-string attacks leave room for the guitar release to decay before a re-pick. The mastering stage applies a common loudness gain
and retains its true-peak safety limiter.

The selector uses sample-clock cues, with a 5 ms fade on each side of a switch.
The fades leave at most one output active per sample. Effects can finish ringing
through the mixer after their input goes silent. The rotary selector points to one of six labeled stops without changing the
splitter's enclosure or socket positions.

Run from the repository root with the video extra installed and FFmpeg on PATH.

```sh
python examples/performance/pedal-solos/render_pedal_solos.py build/pedal-solos
```

The script writes the authored score and equipment descriptors, a chaptered AAC
playback MP4, an ALAC verification MP4, a 24-bit WAV master, and a report. The
report records nonzero sample counts for all selector outputs. The lossless movie
audio is decoded and verified against the WAV samples during export.
