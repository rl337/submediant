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
