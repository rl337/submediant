# Separate foot-chick articulation

`pedal_chick.synthesize(seed=338, velocity=.8)` returns an independently
parameterized, mono 24 kHz source-free foot-actuated hat. Two timed layers:
filtered low body and diffuse upper contact onset, without sustained low modes.
Use at explicitly authored pedal-close hits. Keep open-hat choke behavior as
a separate control, and don't assume every silent choke should sound.

Fits three Virtuosity CC0 pedal-hat medium layers (`hhp_vl2_rr1–3`) and
validates on three different higher-level hits (`hhp_vl3_rr1–3`). Same
composite dB-feature metric as the original kit study. Replacing a balanced
closed-stick stand-in with the new chick changes mean fit distance 4.08 →
3.64 and held-out distance 5.98 → 4.34. The new hit's E90 is 83 ms, versus
64–90 ms in the medium references and 47–50 ms in the stronger hits; the stronger
hits were also darker. Velocity currently changes gain only, not damping or
color, and remains an integration/voicing opportunity.

`Pedal-close-audition.wav`: recorded medium pedal close, synthesized pedal
close, closed stick for contrast. The standalone generated wave is
`pedal-chick-fit.wav`. The runtime does not require any WAV sources.
`fit_pedal.py` and `pedal-chick-fit.json` reproduce the experiment.
