# NF89 and P89a · Distinguish delay from dispersion

## Frozen protocol

Use external agreement only. At 24 kHz compare two independent synthetic
unit impulses. Delay one by seven samples. Run the other through the
first-order allpass (a + z⁻¹)/(1 + a z⁻¹), with a = −0.75 for equal
DC delay and an unseen −0.6. Leave each clean or add its 16-sample
echo at gain 1 or 1−1e−9. All pairs have matching magnitudes.
Require two byte-identical external captures before implementation.

[Anders Bargum's diff-apf](https://github.com/abargum/diff-apf/blob/3c3eb98dc75879f414832ad638a586b6557bd851/losses.py#L145-L191)
(MIT) flags the phase loss as experimental. Use its 512-point PhaseLoss
with hop 256 and a rectangular window to avoid tapering impulses.
Observe frame one, covering [0,512), first 64 bins. Retain its direct
unmasked result for the adverse control. In the host exclude bins
at or below 1e−7 of each peak and call its unwrap independently on
each surviving run. Record seconds as negative centered differences
over angular frequency within runs. Endpoints have no delay estimate.

NF89 requires agreement within 1e−10 rad and 1e−12 s, with identical
support. Verify references against complex transfer phase within
1e−9 rad modulo 2π and continuous group delay within 1e−6 s.
The expected delay in frames is seven or (1−a²)/(1+a²+2a cos ω)
plus eight for the echo. The tiny echo imbalance is within the same
tolerances away from masked bins. P89a requires magnitude discrepancy
below 1e−10, a delay range below 1e−8 s for pure delay and above
80 µs for each allpass. Mask bins 16 and 48 for both echoes. The raw
unmasked control must err by over 100 µs near a null in each echoed
case. Any failed comparison refutes that claim. Unqualified external
evidence stops scoring. No audio or production playback change.
