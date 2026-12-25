# P63a and P64a — Does the bell change the player’s outgoing pressure?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified as a test for a reciprocal path.** Four pitched sine controls failed the pressure-response check. All 16 pressure-responsive combinations resolved the round trip. A positive result is necessary but insufficient evidence of register locking. This short impulse experiment does not establish sustained oscillation, pitch capture, lip closure, playing stability or physical realism.

[Virtual Trumpet at 8695404](https://github.com/t012093/virtual-trumpet/blob/8695404f51371b31fe4d9337cf2ccfd7ab9ecb81/Source/Core/SynthEngine.cpp#L33-L49) motivated the breath-scaled sine control. [Raul Pulsar Ortiz’s synthesizer at f9734fe](https://github.com/RaulPulsarOrtiz/Woodwind-and-Brass-Physical-Modelling-Synthesizer-Plugin/blob/f9734fe18603bf36a300106e13f47312456003a4/src/SynthNote.cpp#L74-L128) motivated independent player and bore choices. Both are conceptual references. No upstream code or assets were copied. All observations are local and synthetic.

## Freeze and decision

The [measurement on base 58ee04c](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_locking_study.py) reuses the [WIND02 detector](luthier2-onset.md) and [WIND04 area profiles](luthier2-vent.md). Hold commanded pitch at 200 Hz. Test 40 ms sine windows at 0.25 and 0.75 Pa peak amplitude. The deliberately naive comparator calls the intended register label sufficient evidence of locking. Its serial driver prescribes outgoing pressure without receiving bore pressure, so changing the bell cannot change the outgoing wave.

At 24 kHz and 344 m/s, divide each bore into five equal delays of six or eight samples. Compare constant radius and a stepped flare with final radius 1.5 times inlet radius, with side holes disconnected. Change the bell pressure reflection from −0.8 to −0.4 between runs launched from rest. Record the difference between the two incoming waves at the mouth and between the two outgoing waves at the same plane.

The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_locking_trial.py) propagates waves in both directions with continuous junction pressure and balanced volume flow. P63a must reject every intended sine as pressure evidence while retaining distinct length and lip responses. The first changed incident sample on a sine must follow the round trip plus its initial zero. The outgoing wave must stay unchanged. P64a must improve the zero-response serial comparator in every pressure-driven cell. Require the exact first changed frame and both eight-sample pressure differences within 1e−10 Pa of the independent target. Stop after one candidate.

## Analytical control

Use a 1 Pa launch impulse. The first incident change equals 0.4 Pa times the product of 4AB/(A+B)² over adjacent section areas A and B. The next seven incident differences vanish because even the shortest extra section round trip takes twelve frames. Feed this change to either a linearized reed with instantaneous pressure gain 0.25 or 0.55, or a damped lip filter with gain 0.45 and frequency 160 or 240 Hz. The lip reference multiplies the incident amplitude by 0.45 exp(−0.12ωn) sin((n+1)ω)/sin(ω) at sample n from arrival, with ω in radians per sample. The candidate advances a second-order recurrence using fresh state. These coefficients define reduced probes only.

## Results

Both sine amplitudes passed the register test. Perturbations returned at frames 61 and 81 with no change in either prescribed sine. With impulse excitation, incoming and re-emitted differences began at frames 60 and 80 for 430 and 573.33 mm respectively. The cylinder returned 0.4 Pa and the flare 0.38372 Pa. Changing reed gain moved the cylinder response from 0.10 to 0.22 Pa. The eighth cylinder response sample was 1.36474 Pa at 160 Hz and 1.31003 Pa at 240 Hz. Maximum absolute error over all measured waves was below 7.11e−14 Pa. The [injected serial driver](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_locking.py) retained incoming changes but lost outgoing changes. Substituting a fixed bell removed both.

## Replay

Use an unused output directory and run both stages on the same host.

```sh
python scripts/instrument_study.py luthier locking-study --output build/luthier2/P64/before.json
python scripts/instrument_study.py luthier locking-study --baseline build/luthier2/P64/before.json --output build/luthier2/P64/after.json
```

Linux SHA-256 values for this run

* Before `0aff177afb24f4a1c66fb95e1f4cb6e7ad8414f3e72ad30175ff827abf77834c`
* After `5fc3004f1e66f14f936f9b791e893587a860ef78dd0c8a686150f69199bd5f5a`
