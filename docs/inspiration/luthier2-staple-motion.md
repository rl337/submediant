# IR74 · Oboe staple losses

## Registration

At `c033115` compare native radiated output to the [Oscilla physical
oboe](luthier2-sources.md#oscilla-physical-oboe) at revision
`10a1536a099b9601a8738211aa1c56ee79a46e5b`. A dynamic reed connected
to a conical bore should reproduce the starter transient when staple
head loss reduces the effective opening. Hold reed stiffness and apex
volume fixed. Apply the factor 1/√(1 + ψA²) to opening A, not to
radiated sound. Oscilla's default ψ is zero. Use ψ = 0 and .5 in
development and reserve ψ = 2. No fitting, retiming or peak matching.

Use a single synthetic lowest key, MIDI 58, 48 kHz, dynamic .5, nominal
200 ms, ordinary attack, fixed pitch, no tuning correction or turbulence.
No open holes. Inspect the first six consecutive 1024-frame windows,
before release. Require maximum relative Euclidean error under 1e−4
per window. Include RMS and complex mean projections at one, two and
five times the nominal frequency, resetting projection phase per window.
Reusing the lossless response must miss the reserved target by over 5%
in at least one window. Two independent host runs must be byte identical
and all samples finite. These test engine agreement, not a measured
staple coefficient or real instrument fidelity.

## Result

**Verified** · `taloneth_staple_attack`. The reduced implementation
[StapleMotion](../../src/submediant/staple_motion.py) solves the static
pipe in frequency space. Each stepped junction combines the downstream
reflection and transmission with the local area ratio. The inverse
transform gives the response to a single incident wave at the inlet.
The dynamic reed uses that pressure history, second-order blade motion,
progressive closure and the missing tip compliance. A separate convolution
recovers bell flow. Loss acts on the blade aperture before solving for flow.
The external host instead propagates samples along individual delay lines.

| ψ | First window RMS | Last window RMS | Maximum relative window error |
|---|---:|---:|---:|
| 0 | .001304 | 2.849e-5 | 2.355e-9 |
| .5 | .000778 | 6.393e-7 | 3.298e-9 |
| 2 reserved | .000599 | 5.044e-7 | 3.404e-9 |

The lossless substitution missed the reserve by up to 658.71 times the
reference vector norm. Small late amplitudes make relative errors large.
During development, retaining an initial 2.11-frame pipe section instead
of merging it at the upstream 2.5-frame spacing limit caused up to 6.24%
error on the default setting. Correcting this geometry before opening
the reserve brought all windows within tolerance. No gain was adjusted.
The finite 32768-point transform assumes the remaining impulse tail has
decayed. This is an offline static-bore attack comparison only. It does
not establish stability under arbitrary loss, an audible sustained tone,
noise behavior or moving fingering.

## Reproduction

Replay with `PYTHONPATH=src:tests python -m unittest test_staple_motion`.
The adverse injected voice discards the loss setting. The frozen
[host](https://github.com/rl337/submediant/blob/7cb72be98a870ad6e843db68e4e6cf6747486b53/scripts/staples/capture.mjs)
and [observer](https://github.com/rl337/submediant/blob/7cb72be98a870ad6e843db68e4e6cf6747486b53/tests/acceptance/staples.py)
precede implementation. In an isolated directory, place these four
[Apache 2.0 Oscilla sources](https://github.com/Oscilla-Sound/Oscilla/tree/10a1536a099b9601a8738211aa1c56ee79a46e5b/src/model)
under their basenames. Use Node 24.22.3 with a local package.json
containing `{"type":"module"}`. Run `node capture.mjs` twice in fresh
processes. The host transpiles unchanged TypeScript. Each run produced
identical little-endian float32 samples. Convert to float64 before
applying the observer. Only the numerical summaries are committed.

| File | SHA-256 |
|---|---|
| physical/doublereed.ts | `e675cbd6efae5ac58978a4f727297b51e83ab08b639a3a583f9aac2bee54b740` |
| physical/dsp.ts | `04aea3c35a40edf5bc5414e5bc929065958ebd7a9761904a9398609e4e297f97` |
| instruments/oboe_phys.ts | `3a1155471452df66bf4ab347ac1cba6ae65850dbcf795c8682d6e6eef6b8aa64` |
| types.ts | `19bef9a392525cae875e8fbbecc26f9547d4d3d7a556f3f040a45ceee5f354be` |
| bell-0.raw | `2ea91086145290563a5b4aba82f6d591a8090972f7dbb70645d2c9c2200c0e19` |
| bell-0.5.raw | `3c8217747f031490fea5058107e303ef12da32dca30e8241a7b55ba5915c4a20` |
| bell-2.raw | `3d53105c668da5622fae1e736d4d18b95bed1734ddb94c2b6b5cc3507e0b948c` |
| bell.json | `2fdc47b712a0c90cf7cdcfaaa9097ef3dc93cc1e8201b2201b06cb39751bc607` |
