# See the mastering signal path

Story ID: `see_mastering_signal_path`

Persona: [Bob](../../personas.md#bob--listener-and-remixer) — composer learning to master a stereo performance.

Scope: the existing full-detail technical mastering projection. New selected-stage
standard presentations are covered by
[standard recording presentations](standard-recording-presentations.md).

I am learning to finish a stereo mix and hear a loud passage lose its punch.
Several processors can change the level, so a single meter at the end cannot
tell me which adjustment to undo.
I can choose a documented compression strength and see the console's left and
right outputs pass through a mastering row below the instruments. I can inspect
both channels at each stage, see actual dynamics reduction and identify the final
conversion and delivery measurements. The view helps me understand the processing
that produced the audio I hear.

Acceptance: presets retain numeric recipe compatibility, custom finite ratios
remain supported and limiting directs me to the separate limiter. The row has
six ordered panels and distinct L/R cables from the console. Live meters use real
stage observations at their own clocks; fixed whole-track readings are labeled.
One performance and one mastering execution produce the view and audio. The
movie's decoded audio equals the actual delivered24-bit master, including tails.

Touchpoints: `mastering_model`, `mastering_dsp`, `mastering_view`,
`mastering_performance`; [MST-07](../mastering-station.md#mst-07-documented-compression-vocabulary-and-live-mastering-projection).

Validation: ratio/identity and cross-clock envelope fixtures in
`tests/test_mastering_view.py`; DSP parity fixtures in `test_mastering_station.py`;
`scripts/check_mastering_view.py` for single-execution counters, real layout PNG,
full stage clocks and decoded movie audio equality. Human listening remains separate.

Stage-readout acceptance: EQ shows tonal settings/status; dynamics show actual
shared gain reduction; loudness gain shows its constant dB adjustment and fixed
whole-track change; conversion shows clocks and quantization policy. Only final
output shows general stereo levels and delivery statistics. Generic repeated
waveforms do not replace these operation-specific observations.
