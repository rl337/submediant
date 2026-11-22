# Marimba shared-law and musical diagnostics

This bounded follow-up tests whether acoustic calibration can be shared across
pitches, checks an unfitted resonance prediction, and exercises the resulting
models on a piano-derived arrangement. It is conditional exploratory evidence:
all recordings and the selected geometry had already informed earlier work.

## Acoustic prediction

The registered protocol is `marimba-validation-v1.protocol.json`. Twelve even
MIDI pitches from 48 through 70 train two models; twelve odd pitches from 49
through 71 are then scored without retuning. Both use the same previously selected
shared undercut and measured reference fundamentals. Consequently this tests
acoustic coefficient transfer conditional on known pitch, not independent geometry
or pitch prediction. The 17 notes lacking geometry triplets are still not geometric
measurements: their acoustic responses are evaluated under the shared hypothesis.

The constant model has shared gains, contact, level and three decay times: seven
parameters. The register model keeps gains/contact/level shared and gives each
decay low/high endpoints: ten parameters. Logarithmic interpolation across MIDI
48–71 stays within the endpoint bounds. Equal endpoints embed the constant model.
Two explicit authored starts are used. Only converged training improvements replace
the fallback; the register model can retain the fitted constant solution. Register
was declared the primary candidate before prediction scoring; no test-driven
winner selection or geometry change occurred.

Training loss was 0.400870 for constant and 0.356838 for register. Prediction loss
was 0.396170 and 0.355998 respectively: a 10.14% reduction. This is a combined
log-band/temporal/level objective, not a percentage improvement in perceived timbre.
On prediction pitches, mean absolute-band L1 error moved from 0.984 to 0.967
percentage points, while relative-band error worsened slightly from 1.215 to 1.233.
Mean absolute level error was 1.87 versus 1.85 dB; mean absolute late-energy error
remained approximately 6.2 dB for both models.

The constant solution's upper-mode decays reach the 0.06-second lower bound.
The register solution has upper-mode decays near 3 seconds at the low endpoint
and near 0.06 seconds at the high endpoint. Those bound contacts and large late
residuals remain evidence of limitations or confounding, not measured damping.
One constant-model start did not converge; it is retained in the report and was
not selected. The run consumed 9,540 training renders across 795 residual calls,
including numerical-Jacobian work; the cap was 32,000. Evaluation used another
48 diagnostic renders. Source hashes, conversion/crop information, environment,
all trials and the exact training source archive are preserved in
`build/marimba-validation-v1`.

## Unfitted fourth mode

For each of the seven previously qualified notes, all three successful flat-bottom
geometry families predict their fourth flexural mode. Predictions are verified at
64/128 elements and compared against the unchanged persistent-peak inventory.
The heuristic search uses a symmetric frequency halfwidth of
`max(2 Hz, predictedHz * (2^(50/1200) - 1))`; it is not a confidence interval.
Competing peaks, unresolved neighbors and shared matches across families are
recorded rather than counted as independent confirmations.

All 21 predictions have no qualifying nearby observed peak. This supplies no
additional confirmation of the shape. It also does not falsify those shapes:
excitation, modal observability, decay and detection thresholds are not known well
enough to require an observable fourth peak. No extra oscillator or new geometry
was selected from this inconclusive check.

## Musical result

[The Bach arrangement](../../examples/performance/bach-marimba/README.md) adapts
the harmonic material of BWV 846 measures 1–16 into alternating two-note broken
chords, followed by four explicitly authored ending bars. It lasts approximately
58 seconds including the complete final ring. Its bass/inner voices are folded
into C3–B3 and upper patterns into C4–B4. The source pitch arrays, octave collisions,
and source-bar/arrangement-bar mapping remain explicit. The altered register and
rhythm are not presented as a literal transcription.

Both models emit explicit equal-temperament banks for every pitch C3–B4. This
musical retuning is separate from the measured-frequency diagnostic. It does not
change the previous seven-note model or permit runtime extrapolation.

Both versions use identical score JSON, velocities, tempo 84 and master gain 0.55,
without normalization. The arrangement prepares 18 distinct pitches. The register
version reaches 17 overlapping natural rings despite at most two attacks per
frame; its floating peak is 0.10015. No rings are stolen or truncated. The separate
26-second diagnostic includes repeated same-pitch strikes, a single-note alternating
roll, simultaneous two-note strikes and a verified exactly silent 6–8 second interval.
It is a rendering/behavior probe, not a matched recording of a real performance.

Every performance is rendered twice, including model serialization/reload, with
exact array equality. The register arrangement WAV SHA-256 is
`1db66ba9eb6f2086545a24db19a31ec4b1787e19bdaaf9fd95352a3b59ec7153`.
The constant comparison is
`648e08272e87c6a341cbf84aa9e7302e66d8dea657f076d6eb3696f7a26f5acc`.

## Reproduction and boundaries

The subcommands refuse to overwrite their respective evidence files:

```sh
python3 scripts/instrument_study.py marimba-validation fetch-score
python3 scripts/instrument_study.py marimba-validation fit
python3 scripts/instrument_study.py marimba-validation evaluate
python3 scripts/instrument_study.py marimba-validation resonances
python3 scripts/instrument_study.py marimba-validation arrange
python3 scripts/instrument_study.py marimba-validation render
python3 scripts/report_marimba_validation.py build/marimba-validation-v1
```

The original fitting/evaluation source is archived in `source.zip`. Performance
generation uses `performance-source.zip`: an arrangement-only scalar conversion
fix was made after the acoustic experiment froze. The live-source gate correctly
rejects reopening the old fit with changed source; the standalone report verifier
checks archived hashes without reopening it. This preserves the original acoustic
experiment while separately binding the final arrangement and rendering code.

The reusable `SonicScoreRenderer` accepts a bounded, one-part `MusicalSong` with
plain percussion notes. It rejects bends, slides, phrase directions and unsupported
pitches before DSP, prepares each used response once, checks aggregate allocation
and placement work, preserves full tails, and rejects clipping. It remains an
opt-in component-graph adapter, not native equipment or VM promotion.

The shared-law result is sufficient to continue family-model exploration, but
not to declare physically identified marimba synthesis. Independent recordings,
longer decay observations or observable unfitted modes would be more informative
than further tuning these same targets. Dataset licensing and dimensional/material
gaps remain as documented in the earlier transfer study. No references are packaged.

Validation completed: 484 tests ran successfully with four FFmpeg-dependent skips;
both existing native xylophone WAV/render fingerprints remained exact. Independent
architectural review found no blocking issue within the stated diagnostic scope.
Archive verification is an integrity check; the separate repeated/reloaded score
renders provide the execution evidence for deterministic playback.
