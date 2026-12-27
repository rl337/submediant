# XS24 · Stiffness and linear loss after bow release

## Frozen comparison

Start at `df806c6`. The [FastBowedString study](luthier2-bow-update.md)
at [9b7c9ffbd52a](https://github.com/SilvinWillemsen/FastBowedString/tree/9b7c9ffbd52a6ecc36b50869a1e8d7a78d89a9e4/Source)
found that the processor left stiffness and linear loss inactive. Test
them here as independent synthetic parameters. No upstream retest, fitted
material constants, change in playing position or playback promotion.

Use the existing tension string, length .69 m, mass density 3757.5 kg/m³,
radius .375 mm and tension 153 N. Retain the eight modes below 1900 Hz.
Hold the existing air drag at its tension-only value to isolate the effects.
Cross Young's modulus 0 and 180 GPa with added velocity loss 0 and 8/s.
Bow at fractional position .13 for 8 ms from rest, normalized load 2,
speed .085 m/s, friction shape 100 s²/m². Then release without resetting
the state. Sample the first 10 ms of free displacement separately per
mode at 192 and 384 kHz. The high clocks limit numerical pitch bias.

Hypothesis: bending should raise the eighth partial by over 15 Hz and
the first by less than .1 Hz. Added loss should raise amplitude decay
by 4/s within .01/s and alter pitch by under .06 Hz. Changing only
stiffness should move decay by less than .01/s. Recover both poles
from a two-lag least squares fit to displacement. Require each pitch
within .6 Hz at 192 kHz and .15 Hz at 384 kHz of the independent
continuous solution, each decay within .01/s. Require at least threefold
reduction in worst pitch error under refinement. Unresolved or silent
modes fail. For the unchanged comparator use the old tension spectrum and
the same bowed launch with an independent matrix exponential for release.

At both rates the unchanged comparator measured 219.99405 and
1759.95238 Hz for modes one and eight, amplitude decay .221458 and
.557751/s. Against the tension control errors stayed under 3e-9 Hz and
6e-10/s. Against the stiff, lossy target it missed by 21.20494 Hz and
4/s. For replay take the last modal displacement and velocity after
the stated bowed interval, multiply each column state by the exponential
of [[0, 1], [−ω², −drag]] divided by the rate inside the exponential at
each tick, and fit the resulting free displacement.

## Result

**Verified** · `taloneth_bow_material`. [BowMaterial and ModalBow](../../src/submediant/bow_update.py)
now support explicit material inputs and an optional initial state. Release
uses the previous displacement and velocity with load set to zero. Inputs
are copied so continuing one voice cannot alter its previous trace.

The candidate adds EI k⁴/μ to squared angular frequency, with second moment
I = πr⁴/4, mass per length μ and wavenumber k = nπ/L. The [independent
target and observer](https://github.com/rl337/submediant/blob/952cb38/tests/acceptance/bowmaterial.py)
use harmonic ratios and the damped continuous solution. For each mode the
amplitude decay rate is half the velocity coefficient. The phase angle and
log modulus of the recovered complex pole give frequency and decay. The
clock comparison includes numerical dispersion and explicit damping bias.

| Observation across both clocks | Result |
|---|---:|
| Worst pitch error at 192 and 384 kHz | .501452 and .124764 Hz or less |
| Reduction factor | 4.019 |
| Worst amplitude decay error | .003760/s |
| Stiffness shift of first and eighth partials | ≤ .04167 and ≥ 21.187 Hz |
| Maximum decay change from stiffness | .000092/s |
| Error in the expected 4/s added decay | ≤ .00329/s |
| Maximum pitch shift from added loss | .01840 Hz |

The result applies to a released wire with pinned ends and fixed air drag.
It does not calibrate real materials, sustained pitch during slip, or an
audible mixed signal. Use `PYTHONPATH=src:tests python -m unittest test_bow_material test_bow_update`
to check both parameter substitutions, exact split-block continuity,
cutoff behavior and the original tension-only cases.
