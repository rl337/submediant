# XA31 · Distinguishing slit opening and swept blade area

## Registration at 367c907

[5aola's clarinet](https://github.com/5aola/ClarinetModelling/blob/77c634017adbe9672aa712fada831639f0147c2c/clarinet_reed_models/Chatziioannou/calc_chatziioannou.m#L40-L54)
sets area to 146 mm² and gap to 0.5 mm, with conflicting alternative
values in comments. Its [flow law](luthier2-reed-motion.md#p71a-refuted-on-effect-size)
motivates an independent calibration. The file does not establish
measured blade geometry or synchronized flow. Leave empirical XA31 open
unless independent physical pairs, units, uncertainty and rights can
be verified. No retest of release or pressure effects.

### Numerical identification control

With positive tip velocity opening the slit, net volume flow is the sum
of a pressure-driven term and negative swept volume rate. Can we recover
both rest gap and swept area without forcing one from the other? Use
ideal air at 1.2 kg/m³ and constant pressure drop 300 or 900 Pa. Fix
a rectangular 10 mm wide cantilever at length 16 or held 21 mm. A tip
load gives normalized deflection x²(3−x)/2 at fractional coordinate x.
Vary tip displacement sinusoidally by ±0.12 mm at 200 Hz about 0.35
or 0.55 mm rest. Take 64 synchronous samples over one cycle.

Freeze independent synthetic observations by integrating blade velocity
over the face with Gauss quadrature and solving the Bernoulli pressure
balance by bisection for the slit alone. No leakage or discharge loss.
For each case predict that normalized least squares will recover both
rest gap and effective area within 1e−8 relative of the imposed gap
and the integrated shape area (3/8 of the face), with RMS flow residual
below 1e−12 m³/s. A rigid piston must miss by over 1e−6 m³/s RMS.
Require rank rejection for missing tip motion. This validates the
observer only. Stop before assigning any physical parameter to a model.

## Numerical result and empirical boundary

**Numerical control verified. XA31 remains open.** The
[frozen observations](https://github.com/rl337/submediant/blob/581e025/tests/fixtures/bladeflow/flows.json)
give flows in length, gap and pressure order. [BladeFlow](../../src/submediant/reed_motion.py)
subtracts the known displacement times width times jet speed. It fits
the remainder against width times jet speed and negative tip velocity.
These coefficients are rest gap and swept area. Normalize both columns
before checking numerical rank. A clamped or constant-velocity trial
at fixed pressure cannot identify both quantities.

| Eight synthetic cases | Result |
|---|---:|
| Maximum relative gap error | 7.78e−16 |
| Maximum relative swept area error | 1.34e−15 |
| Maximum RMS residual | 6.91e−20 m³/s |
| Minimum rigid piston RMS residual | 1.066e−5 m³/s |

The two ideal swept areas were 60 and 78.75 mm². The [pinned source](https://github.com/5aola/ClarinetModelling/tree/77c634017adbe9672aa712fada831639f0147c2c)
still contains 33 recursive entries, with no synchronized physical
motion and flow series identified. The [additional data review](luthier2-double-probes.md)
located no substitute with traceable geometry. Require synchronized tip
displacement, velocity, pressure and calibrated net flow for the same
blade, with known slit width, discharge losses and uncertainty. A
discharge coefficient below unity would bias this ideal calibration.
Do not use the synthetic area for RE41.

Replay `PYTHONPATH=src:tests python -m acceptance run taloneth_blade_area`
and the [rank and substitution tests](../../tests/test_blade_area.py).
