# Carrier or moving sideband?

P53a draws on [Bing Bong](luthier2-sources.md#bing-bong) at `59fe2a46a1b4`.
No firmware, recordings or tunings are imported. This synthetic challenge asks
whether a descending peak alone identifies a change in the underlying pitch.

## Registered comparison

Freeze the existing RingingModes propagation at 0a53a02. At 24 and 48 kHz,
use 120 and 160 Hz bases, sine start, 100 ms steady observations either
side of a 100 ms linear transition. Compare the largest Hann-windowed
magnitude bin with the known increment. First glide from twice base to base
without modulation. Then hold both oscillators at base and lower phase depth
from 2 radians to zero. Keep a dry constant control.

Hypothesis: both drops will exceed 90 Hz and match within one bin (10 Hz),
yet removing the known phase offset from the complex motion before reading
the increment will recover each carrier trajectory within 1e-6 Hz. Require
waveform agreement to 1e-8 with the closed form and zero dry drop within
one bin. A matching drop disqualifies magnitude alone as a tension diagnostic.

## Result

Before adding PhaseReadout the unmodulated glide dropped 120 and 160 Hz
at both clocks (maximum absolute waveform error 2.55e-13 or less). The
analytic fixed-pitch challenge gave exactly the same drops. With the injected
readout, paired differences and dry drift stayed at 0 Hz. Maximum waveform
error was 3.07e-13 and carrier error below 2.4e-12 Hz. Ignoring modulation
fails the story. **Verified** for these logged simulations. The largest peak
alone cannot diagnose tension. Recovery requires the complex trajectory
and known offset. It does not solve pitch tracking from a microphone.

Replay with `python -m unittest test_phase_readout` on the source test path.
