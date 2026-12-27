# XA37 · Can alternative searches recover usable flute timing?

## Registration at 367c907

[XA36](luthier2-jet-quality.md) returned no usable development pairs.
Test three separate interventions on its exact 288-frame causal history.
Retain the first 256 jet samples and all 33 lag choices. No new data
from forecast attacks. Preserve .70 correlation, .05 lag separation at
four frames, .20 energy separation at 200 Hz and all edge exclusions.

1. Widen the frequency grid to 510–2110 Hz in 10 Hz steps. A fit
   outside the original open interval (910,1710) is still ineligible.
2. Extend the leading and trailing pitch fits from 128 to 192 samples,
   sharing 128 samples in the middle. Use the original lag search.
3. Pre-emphasize broadband changes for lag only by subtracting .6
   times the previous sample in both signals, using zero history.
   Keep the original pitch fit on raw samples at the new delay.

Predict that at least one method passes all controls and admits at
least one of the two development pairs in each aim × ramp cell. Reuse
the independent [control generator](../../tests/acceptance/jetquality.py)
with new seeds 41 and 53. Require 12/12 clear, exact delays, pitch
error below 20 Hz against analytic midpoints (±64 samples, ±32 for
long fits), 0/60 adverse reports and the corresponding named warnings.
Test all methods, even if a control fails. Freeze the full current
comparison before adding alternatives. No forecast or physical delay
claims follow from coverage alone.
