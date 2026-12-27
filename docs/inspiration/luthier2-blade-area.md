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
