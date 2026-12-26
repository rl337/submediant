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

## Results

**NF89 verified for nine synthetic impulse responses.** The external
host used a first-order impulse recurrence. The test adapter independently
filtered a unit impulse with SciPy. Analytical phase used the complex
allpass or delay multiplied by the actual echo response, including the
slight imbalance. The group-delay control approximated that echo by
its balanced eight-sample delay on retained bins.

| Check | Largest absolute difference | Limit |
|---|---:|---:|
| External vs analytical phase | 7.83e−15 rad | 1e−9 rad |
| External vs continuous delay | 0.174 µs | 1 µs |
| Native vs external phase | 1.78e−15 rad | 1e−10 rad |
| Native vs external delay | 2.28e−18 s | 1e−12 s |
| Matched magnitudes | 8.89e−16 | 1e−10 |

**P89a verified.** Across clean and echoed pairs the pure delay
varied by at most 5.66 ps. Both allpasses varied by at least 112.21 µs.
For each echo, unmasked differencing produced a worst error of at
least 5.33 ms. Removing the near-null mask by provider substitution
failed the story. Both implementations left the two cancellation bins
undefined and omitted centered delay estimates on their neighbors.
The phase offset across each gap is undetermined. The method assumes
that adjacent resolved bins differ by less than π in true phase.
This is a numerical control and does not establish audibility.

## Replay

The [archived host](https://github.com/rl337/submediant/blob/18988b5ee63ad2e449a4d71ae26b125c0b4f2662/scripts/dispersion/probe.py)
uses the pinned MIT losses.py (Anders Bargum, 2024), SHA-256
`ce0ab6b32aed5159ad6653855be34abe15962b8c0208dac44787c89f30d31f68`.
The host obtains direct unmasked phase from PhaseLoss.stft. It calls
PhaseLoss.unwrap on the separate resolved runs and takes the centered
differences itself. No scalar loss, training material or pretrained
weights enter the experiment. Set APF to the pinned checkout and run
from the repository root in a separate Python 3.12.14 environment
with NumPy 2.2.6 and CPU torch and torchaudio 2.6.0.

```sh
mkdir -p build/dispersion
git show 18988b5ee63ad2e449a4d71ae26b125c0b4f2662:scripts/dispersion/probe.py >build/dispersion/probe.py
for run in one two
do
  PYTHONPATH="$APF" python build/dispersion/probe.py >"build/dispersion/$run.json"
  cmp "build/dispersion/$run.json" tests/fixtures/filters/dispersion.json
done
```

Both processes reproduced the [fixture](../../tests/fixtures/filters/dispersion.json)
with SHA-256 `5b100c5e48777e50d562f09108935f359dc66406c5bb8f59926c34326b4f8acf`.
Each row holds coefficient (null for pure delay), echo gain, raw phase
in radians, masked phase in radians and masked group delay in seconds.
Null observations are undefined. In the integrated checkout use the
regular Submediant environment to run the [story](../../tests/fixtures/acceptance/dispersion/impulse.json)
with `PYTHONPATH=src:tests python -m acceptance run taloneth_impulse_dispersion`.
