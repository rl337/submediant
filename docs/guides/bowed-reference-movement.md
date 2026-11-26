# Reference-conditioned bowed comparisons

The isolated-note dynamic-layer fits originally used flat amplitude and a single median pitch correction. Their RMS-matched auditions therefore did not reproduce the recording's within-note movement. The `movement` sidecar applies reference-derived amplitude and pitch controls to the frozen models, following the earlier URMP phrase workflow.

## Use

```sh
python3 scripts/instrument_study.py bowed-dynamic-layers movement build/bowed-dynamic-layers-v1 build/bowed-dynamic-movement-new
python3 scripts/instrument_study.py bowed-dynamic-layers movement-audit build/bowed-dynamic-movement-new
```

For movement-aware listening comparisons, run this after fitting and evaluating. Use a new output directory. The original fit and metrics remain unchanged; this sidecar is same-reference performance reconstruction, not a new optimization or independent instrument validation.

Reference controls are serialized before rendering. Every baseline, pooled and independent model receives the identical authored controls and resolved performance identity for each condition. Conditions are flat, amplitude only, pitch only and both. Low/middle/high pitches and pp/mf/ff recordings come from the parent experiment's preselected audition inventory. No listening example is selected by its error.

## Observations and native controls

The existing `PerformanceObserver` measures 40 ms RMS windows every 10 ms and compresses the interior amplitude contour to the native envelope's 16 points. Native attack/release remain; unsupported edge controls hold the adjacent interior level. Reports retain measured curves, excluded edges, quantization and approximation error. The complete clip receives one listening gain based on sustained RMS over 0.15–0.9 seconds, followed by common track headroom. Its internal envelope is preserved.

TinySOL clips do not provide the frame-level F0 used by the earlier URMP workflow. The new injected tracker estimates F0 using normalized overlapping-sample autocorrelation, DC removal and parabolic lag refinement. Its window is `min(80ms,max(40ms,4/F0))`, with a 10 ms hop. The hop does not establish independent 10 ms resolution. Search is restricted to ±100 cents around the previously qualified median pitch, correlation must reach 0.8, and silent/edge peaks are rejected. No octave correction or range widening occurs.

The existing observer requires at least 80% valid pitch coverage and no unsupported gap exceeding 40 ms, including boundaries. Otherwise the entire note explicitly falls back to its median correction. Accepted pitch curves are compressed to at most 64 native bend points. The offset from nominal tuning is applied exactly once. Pitch provenance records estimation, rather than claiming published frame metadata.

Tags include measured swells/fades and qualified periodic-modulation candidates; continuous contours are retained even when periodic tags are unresolved. Amplitude fluctuations may include beating, body response and recording effects. They do not uniquely identify tremolo technique, pressure or player intention. Applying the native amplitude envelope at fixed velocity reproduces level movement; it does not make instantaneous pressure, bite or spectral parameters follow that movement.

## Completed run

`build/bowed-dynamic-movement-v1` covers 27 clips: nine per family. All have amplitude controls. Nineteen pass the full-note pitch gate; eight retain fixed median pitch because of 50–180 ms gaps, primarily near attacks. Fallbacks are listed in `controls.json`; they must not be described as fully performance-matched.

For the independent models, adding amplitude controls alone reduced median sustained envelope-shape RMSE (after removing constant level offset) from 1.606 to 0.148 dB for violin, 2.011 to 0.203 dB for viola, and 1.145 to 0.219 dB for cello. Each summary covers all nine family clips.

On the pitch-tracked subset only, adding pitch controls to the amplitude-controlled renders reduced median measured pitch-trajectory RMSE from 5.571 to 1.045 cents for violin (seven clips), 6.093 to 0.977 cents for viola (seven), and 7.342 to 0.753 cents for cello (five). Measurements use mutually supported sustained frames. The same estimator measures reference and model; this is not independent ground truth or evidence of improved physical timbre.

Fallbacks are separate: violin G3 pp/ff; viola G3 pp/mf; cello C#2 pp/mf/ff and C#4 ff. They retain amplitude controls but did not receive measured pitch movement. Gaps span 50–180 ms; successful sustained reconstruction must not imply matched attacks.

Amplitude compression maximum errors range approximately 0.014–0.073 in normalized envelope units. Accepted pitch-curve compression errors reach approximately 1.022 cents. These limits remain visible; applying measured controls does not guarantee exact waveform or timbre reproduction.

Each `{family}-{low,middle,high}/matched.wav` plays reference, baseline with movement, pooled with movement, independent layers with movement; each group plays pp, mf, ff. `movement-ab.wav` instead plays reference, baseline flat, baseline with movement, independent flat, independent with movement. The middle violin and viola tracks and high cello track have accepted pitch trajectories for all three dynamics. Other tracks retain their explicitly recorded fallback status.

Raw native renders for all four conditions, listening gains, performance identities, pitch coverage/quality, envelope and pitch errors, shared timbre diagnostics, source snapshots and completion hashes are retained. Original reference clips have one observed second; native clips include another half second of release. Source corpus licensing and unknown physical-measurement limitations are inherited unchanged. No instruments are promoted.

Validation includes simultaneous AM/FM from 65.4 to 3136 Hz, constant pitch, missing fundamentals with harmonics, noise/silence, search-boundary rejection, exact 20-cent offset composition, Config substitution, exact historical flat replay and 137-frame native studio replay with nonconstant controls. See [independent dynamic layers](bowed-dynamic-layers.md) for the frozen model fits.

The full regression suite passed 797 tests with four skips. Artifact audits and exact native movement/block replay checks passed.

For a complete refit and corpus-wide analysis with these controls, use [performance-matched analysis](bowed-performance-matched-analysis.md).
