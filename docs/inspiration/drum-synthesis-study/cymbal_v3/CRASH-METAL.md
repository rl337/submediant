# Opposite of the surf-like crash

The exact previously delivered diffuse crash put 1.5% of its energy into the
first 30 ms and had its loudest 20 ms window start 89 ms into the hit. It
built instead of struck. This is a taste-driven replacement, not a request
to preserve the reference-recording fit: that chosen Virtuosity recording
also swells (2.5% in the first 30 ms, peak window starts ~209 ms).

The `bright-metal` preset strikes immediately and uses 202 damped,
nonharmonic, jittered sheet modes in three overlapping banks from 1.45 to
10.35 kHz. Weak phase modulation and varying decay help the high modes
shimmer rather than sound like static. The noise is concentrated in the
first few milliseconds with a much quieter support layer that also fades
from the onset. There is no sustained low pipe mode or delayed broadband
wash. Use this as the first option; audition the shorter preset only if the
main one still trails too far.

| Metric | Prior diffuse | Bright metal | Shorter metal |
|---|---:|---:|---:|
| Start of loudest 20 ms window | 89 ms | 1.5 ms | 1.4 ms |
| Fraction of energy in first 30 ms | 1.5% | 23% | 30% |
| First 55 ms attack vs loudest later body, 100–350 ms | –0.3 dB | +4.9 dB | +6.3 dB |
| E90 (90% accumulated energy) | 1123 ms | 381 ms | 275 ms |

`Crash-metal-audition.wav` plays prior diffuse, bright metal, then shorter
metal, attack-level matched, 3-second spacing between onsets. Native stock
ride and all other instruments are outside this isolated test.

`crash_metal.synthesize(seed=338,velocity=.8,preset="bright-metal")` returns
a dry mono 24 kHz waveform. Seed determinism, finite range, and 5 ms
optional choke were verified. Peak is about 0.12 at the audition settings.
No source WAVs, manual intervention, or Submediant repository edits.
