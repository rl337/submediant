# Persistent low-ring (“metal tube”) check

Analyzed the exact isolated source hits in the delivered audition manifest.
At 85–285 ms, the stock/fitted open hat has a steady ~610/~225 Hz resonance.
The fitted native crash holds a ~355 Hz line that makes up 26.43% of all
spectral energy within ±23 Hz (55.84 dB above its local median). The reference
crash has 5.11% around its strongest peak at 3.145 kHz (14.38 dB local
prominence). The stock ride also has a low/steady ~305 Hz tone, unlike the
recorded ride's strongest line near 3.46 kHz. These signals are audible
candidates for the “metal tube” impression, not attribution of which clip
the listener heard.

The first multiband prototype reduces those resonances markedly, but keeps a
weak early low mode around 640 Hz (open) or 435 Hz (crash). Three controlled,
same-seed tests:

- `no-knock`: remove the short 240–1200 Hz strike body. Stable low line
  remains; this is not the principal contributor to the ring.
- `no-ring`: remove the inherited sparse modal layer. Stable low line goes
  away while the wash remains.
- `diffuse`: remove short knock and replace those low steady modes, for
  open hat and crash only, with a weak cluster of higher damped modes
  (1.8–9 kHz; lightly detuned, amplitude decay ≥12 per second before the
  existing envelope). Ride is unchanged. All use the same starting noise
  seed 338 and the same multiband wash settings.

Open hat diffuse: E90 646 → 659 ms; same-kit held-out distance 3.33 → 3.38;
two-take independent 5.59 → 5.52. Crash diffuse: E90 1113 → 1125 ms; same-kit
held-out distance 3.17 → 3.27; three-take independent 5.58 → 5.83. The small
score trade-off is a reason to audition, not a claim that diffusion beats all
targets. The synthetic model uses no acoustic WAV at runtime.

`analysis.json` records all peak calculations. Reproduce by running
`python tube_check/check_tube.py` from the calibration tree, with its
existing relative reference and render folders. No Submediant change.
