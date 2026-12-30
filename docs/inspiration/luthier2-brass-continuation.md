# Batch 34 · Starting a brass note from different states

## Registration at 391d71b

Use the [paired RE51 and RE37 observations](luthier2-drive-retries.md)
and all their gates. Reproduce both before trying the changes below.
Reject on any failed required comparison, retain every row and report
inconclusive results if the independent controls fail. No tuning or
playback changes.

### RE54 · Does a lip remember a different starting pitch?

A brass player can approach a note from above or below. If two different
sustained notes coexist on the same fingering, the earlier motion of
the player's lips and the returning air wave may determine which one
sounds. Test a continuous approach before asking whether breath modulation
can cause a switch.

Use the independently qualified stepped bore from [RE51](luthier2-drive-retries.md)
with both openings, all three pressures and all three final lip frequencies
from [XA30](luthier2-branch-map.md). From rest hold 50 or 145 Hz for 250 ms,
ramp linearly to the target over 250 ms, then hold the target for one second.
Keep pressure constant, retain the full lip, bore and radiation history and
make no new attack at the join. Check a third path held at target throughout.
The 48 kHz constant path must match the fixed simulation to 1e−9 absolute.
Verify agreement across the full preparation at the same starting pitch
up to the ramp to 1e−8. Count only notes passing the existing level, drift
and shortest-period tests both on the target second and with the original
attack quarter as reference. Preserve the four synthetic controls and the
two reed pairs. Predict at least one pair separated by 700 cents or more
between the **two approaches at identical final pressure**, tuning and vent.
Retain the within-family supply comparison as a separate diagnostic. A
negative result blocks RE40.

### RE58 · Does the moving diode cutoff explain missing brightness?

A synthesized brass note can sound dull because the filter removes upper
partials or because the exciter never produces them. Check the filter at
its own input and output before changing the oscillator. Use the original
[IR59 host](luthier2-brass-starts.md), drives .2, .8 and .5, the additional
RE37 drives .35 and .65 and new drives .28 and .71. Freeze two independent
host runs, then check sample-aligned horn input, cutoff and Q per 48-frame
block, filtered output and left output gain. Require identical unmodified
and observed left samples. Confirm the five prior attacks byte for byte.

At 48 kHz require the native diode stage with the host's .74 low-pass
plus .52 band-pass mix to recover each filtered tap to relative L2 below
1e−5. Require the fixed 3800 Hz control with the same input and mix to
miss by over .01. Preserve memory across cutoff changes. Independently
predict that the unchanged native hybrid with the RE37 bell, observed
cutoff and this mix passes **all** IR59 gates on the final left outputs.
No host source samples or amplitude envelope may enter this candidate.
Keep a moving low-pass-only comparison and a fixed mixed comparison to
separate effects. Record onset within 10 ms, final high-power fraction
within .05, at least four matching early labels, no consecutive early
octave or twelfth errors and all five late windows intended. Check filter
agreement separately from the native voice hypothesis.

## RE54 refuted on the stepped bore

The injected [GuideBreath](../../src/submediant/register_tracks.py) takes
one tuning value per frame, preserving the causal convolution, displacement,
velocity and output filter through the glide. Constant tuning matched
the fixed path. Starting histories matched until the ramp. The passive load
still had seven and six qualifying peaks with complex transfer error at most
1.58e−13. All four tone controls passed and the unchanged reed still had
18 periodic observations and two qualifying pairs.

Of 36 approaches, 11 passed both period and level checks. Five of 18
pressure-matched settings retained both approaches. In every such pair
the peaks landed on the same 48,000/65,536 Hz FFT bin. The table shows
retained final Hz at 2400 / 4600 / 7800 Pa, with a dash for a failed
reading. The constant 1.5 s paths retained the same eight settings
and peaks as the 1 s baseline.

| Lip Hz | Vent | Fixed baseline | From 50 Hz | From 145 Hz |
|---:|---:|---|---|---|
| 50 | 0 | – / – / – | – / – / – | – / – / – |
| 50 | .5 | – / – / – | – / – / – | – / – / – |
| 95 | 0 | 103.27 / 105.47 / 107.67 | – / 105.47 / 107.67 | – / 105.47 / 107.67 |
| 95 | .5 | 104.74 / 108.40 / 109.86 | – / 108.40 / 109.86 | – / 108.40 / 109.86 |
| 145 | 0 | – / 156.74 / 158.20 | – / – / 158.20 | – / 156.74 / 158.20 |
| 145 | .5 | – / – / – | – / – / – | – / – / – |

Even pooling pressures at fixed vent and tuning gave at most 35.70 cents.
This rejects the proposed separation on this grid. Some approaches were
still growing at the final windows. No conclusion follows about arbitrary
settling times or real player registers. Keep RE40 blocked. Before testing
modulation, qualify two sustained branches against an independently
characterized bore and lip operating range.

[Short-history acceptance](../../tests/fixtures/acceptance/branches/approach_note.json)
checks the new operation on the native cylinder. A substitute that ignores
earlier tuning fails. The stepped geometry remains in the replay.

## RE58 verified with the host cutoff schedule

In [Brazz](https://github.com/GreasyCratez/Brazz/blob/5c122f1f166f64498f68c04e12d691ee62b506aa/src/br_engine.h#L560-L564)
the default 3800 Hz is a base value. The 500 control blocks actually
spanned 5141.68–17248.88 Hz at Q 1.42739987. The default
[filter selection](https://github.com/GreasyCratez/Brazz/blob/5c122f1f166f64498f68c04e12d691ee62b506aa/src/br_engine.h#L822-L833)
also includes a band-pass component. The native
[diode](../../src/submediant/brass_color.py) now accepts one cutoff per
block and carries both integrators forward. The waveform through the
filter alone agreed with the host within 9.10e−8 relative L2 across
seven fresh voices. Holding 3800 Hz with the correct mix missed by
at least .2625. Using only the moving low-pass missed by at least .3619.
Applying the host gain to the recovered tap reproduced the final onset
and high-power fraction to 0 ms and 3.7e−9. This check uses the tapped
source only for isolating the filter.

The table pairs signed errors in the fraction above 2 kHz on **native**
excitation against the host left output. The final column is the change
in signed error from RE37. All four native variants at every drive matched
all five early labels and passed both register checks. Onset was 1 ms early
at .2, .5, .35 and .28, exact elsewhere.

| Drive | Target | RE37 fixed LP | Fixed mix | Moving LP | Moving mix | Δ |
|---:|---:|---:|---:|---:|---:|---:|
| .20 | .08289 | −.05467 | −.04610 | −.04509 | −.04081 | +.01386 |
| .80 | .08273 | −.06108 | −.05435 | −.05303 | −.04948 | +.01161 |
| .50 | .07990 | −.05644 | −.04922 | −.04801 | −.04430 | +.01214 |
| .35 | .08015 | −.05503 | −.04735 | −.04615 | −.04224 | +.01279 |
| .65 | .08105 | −.05865 | −.05172 | −.05046 | −.04685 | +.01180 |
| .28 | .08104 | −.05473 | −.04671 | −.04556 | −.04150 | +.01323 |
| .71 | .08170 | −.05963 | −.05279 | −.05150 | −.04792 | +.01171 |

The worst row clears .05 by only .00052. All seven candidates remain
darker. This verifies the gates under observed control schedules. It leaves
autonomous prediction of control motion and performance on other keys open.
The unchanged fixed path reproduced the old result exactly using the
original double precision Q. Using the tapped float Q in that exact
identity check initially gave a maximum sample difference of 3.99e−8.
The intervention and its mix controls retain the tapped Q.

[Electronic-stage acceptance](../../tests/fixtures/acceptance/brasscolor/move_cutoff.json)
compares the retuned integrators against a simultaneous linear solve.
Constant-cutoff and state-reset controls must both fail agreement.

## Replay

Use [the replay driver](https://github.com/rl337/submediant/blob/d72ebf9/scripts/b34_brass.py) at `d72ebf9`. The
[initial protocol and comparator](https://github.com/rl337/submediant/tree/fbe66cb)
precede intervention. Follow the [batch 33 host recipe](luthier2-drive-retries.md#replay)
through preparation of `build/luthier2/drive33/a` and `host.cpp` with
the pinned Brazz headers ([MIT notice](brazz-license.txt)). SHA-256 for
`br_engine.h` and the 17-byte `br_params.h` stub appear in the driver.
The driver adds diagnostic output in a private copy before
the final voice gain. All left outputs matched the unmodified host. No
upstream header, captured audio or per-frame trace enters the repository.
Use Linux x86-64, GCC 14.2 with contraction off, Python 3.13 and one BLAS
thread. These are numerical thresholds and local checksums.

```sh
d=build/luthier2/brass34
mkdir -p "$d"
git show 4a078b7:scripts/b33_drive.py > "$d/prev.py"
export PYTHONPATH="src:tests:$d" OPENBLAS_NUM_THREADS=1
python scripts/b34_brass.py capture
python scripts/b34_brass.py baseline > "$d/base"
python scripts/b34_brass.py continuation > "$d/lips"
python scripts/b34_brass.py attack > "$d/diode"
python -m unittest test_brass_color test_register_tracks test_branch_map test_brass_attack
```

| Artifact | SHA-256 |
|---|---|
| Left output, both host versions | `065da72118cea6d2385631b8a3eddf75f89259808f8f25415479f0dad4e9a4ac` |
| Five-channel numerical taps | `70750ec618bfe8dbe57b66e7018e2f71aee07cbcc198509002e6f15052008bbc` |
| Baseline before and after implementation | `bfd3951dc365e0d88515928e490bab6a57075be3a094eb639656b7e9e73d159f` |
| Continuation | `5fdec87294f82abfd54ff9f6578eb0a3d67f38e2eb49c4077641b72e9c7e6f62` |
| Filter and attack | `50c8243173143597dae885f87fb070d561466f31dbfa8eedf8375ce6ff4b0d84` |
