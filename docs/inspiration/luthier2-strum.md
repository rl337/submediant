# MOVE13 and MOVE14 — Pick position and recovery

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified in two separate numerical fixtures.** [STR01](luthier2-hand.md) supplies the signed displacement meter, G01 course geometry and two fixed picking policies. [Pajupilli’s guitar](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/guitar.cc#L1096-L1127) motivated finite pick compliance and [STR02](luthier2-landing.md) the spring scale. All trajectories, material hypotheses and targets here are local. There are no upstream samples, human observations or playback changes.

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_strum_study.py) freezes both comparators on base `e5f0fa7` before the [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_strum_trial.py). Stop after one candidate per question. Keep position and impulse experiments separate because tension changes the work needed for a specified displacement.

## MOVE13 — Equal work at four hand positions

On the first 648 mm course, sample the hand at frets 0, 5, 12 and 24. Use distances from the saddle of 81, 80.909, 64.8 and 40.5 mm, calculated as speaking length divided by 8, 6, 5 and 4 respectively. This synthetic path predicts a null at each corresponding harmonic. The two existing controls keep a fixed 81 mm or follow the neck at one eighth of speaking length. The candidate uses the sampled distance at each attack. This tests discrete changes between plucks. It does not infer continuous hand motion.

Integrate both sides of the triangular displacement with 32 and 64 Gauss points. Require unit-height coefficient agreement within 1e−12. Recover the first eight signed amplitudes through STR01's inversion of the known pickup response. Set initial velocity to zero. Rescale each displacement vector to 100 µJ using half the speaking mass per mode, stiffness equal to modal mass times the sum of squared angular frequency and squared decay rate, and half the sum of stiffness times squared displacement. This is equal work over the eight retained modes only.

Require lower summed absolute error against the quadrature target than both controls, summed error within 1e−10 m per attack, the nominated null within 1e−10 m and work within 1e−12 J. All four nulls passed. The maximum individual error was below 1.8e−18 m. Summed error fell by 0.304 mm against saddle-fixed and 0.429 mm against neck-following. An injected fixed fraction failed only MOVE13.

## MOVE14 — Carry one bend across the chord

Expand [StrummedChord](../../src/submediant/performance_model.py) in both directions with 360 frames of spread at 24 kHz. Cross ordinary tuning with a reentrant control raising course two by an octave. Repeat omitting courses two and five. Expanded onsets are 72 frames apart on six courses or 120 on four. The physical order stays independent of pitch. Skipping the altered course makes the two tunings identical in that subset.

Hold those score windows fixed for both models. Double each case with a 50% tension increase on the first encountered course alone, keeping score pitches untouched. This is an isolated load perturbation. Resolve open tension with G01 and use small-slope stiffness T/(L x (1−x)) at x = 0.2. The hand advances at 1 m/s locally for 1 ms per course. Positive compression is hand travel minus pick bend, clipped at zero. String force is stiffness times compression. A 300 N/m pick in parallel with 0.9 N s/m drag opposes that force. Between windows let the bend decay freely.

The unchanged event path carries no pick state. Use the same adaptive DOP853 contact model with bend reset for the independent comparison and retained for the target. Limit steps to 1/12 ms, with relative and absolute tolerances of 1e−11 and 1e−15. The candidate finds first touch against the relaxing bend and integrates the ensuing linear ramp analytically. Force can begin later than the score onset. This fixture prescribes release at the end of each window and omits tip inertia, slip, body response and ringing-string feedback.

Require every impulse within 1e−10 N s of the retained-state reference, first impulse within that bound of reset and absolute change in second impulse above 1e−8 N s in all eight pairs. The largest impulse error was 2.23e−14 N s or less. The extra first-course tension reduced the next impulse by 9.63–39.05 µN s. Independent resets produced zero change. Injecting reset recovery failed only MOVE14.

## Replay

Use fresh paths for each run. The [tests](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_strum.py) exercise the CLI, altered evidence and both injected controls.

```sh
python scripts/instrument_study.py luthier strum-study --output build/luthier2/MOVE14/before.json
python scripts/instrument_study.py luthier strum-study --baseline build/luthier2/MOVE14/before.json --output build/luthier2/MOVE14/after.json
```

Linux SHA-256 values

* Before `8bbcb09408d0e73468c070bea2ea139d90bc83fc018768b0c3c3fc20f8d75f69`
* After `8a62ddb3fffca7d814ede094758c182c4205336eabddf3fcc81803aca405778e`
