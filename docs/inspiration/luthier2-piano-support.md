# Soundboard materials and control stops

## Protocol on c4a743f

This is an external agreement design. Reserve the following reference
solves and negative controls before implementing the injected paths.
Refute if a numerical gate misses. Incomplete reference coverage leaves
the affected claim open. No tuning, playback or perceptual claim.

### NF35 and P35a

Audit [fan455](luthier2-sources.md#fan455-piano-synthesis) input sets
against preprocessing and dispatch. Reject routing that places any
rib-density perturbation on bridge-only cells. This is a qualification
step before testing material effects. Use the upstream PlateModel
kernel in isolation with independent, explicit routing for each layer.
The whole executable and its default mesh are outside scope.

Use a 0.9 × 0.6 m board on a 3 × 3 regular grid, each cell split
along the rising diagonal. Keep only normal displacement, constant
through thickness and linear on each triangle, zero on the perimeter.
This isolates transverse shear, not flexural waves. Number inner
vertices in row order from the low y side. Route a rib over the
three cells of the middle
column, a bridge over the right column and no additions on the left.
Use the example thickness, density, shear moduli and correction for
board and bridge zero and the middle height for the rib. Measure
integrated mass before eliminating constrained nodes. Raise only rib
density by 100 kg/m³. Require a 0.45 kg increase within 1e−12 kg
and zero perturbation outside the rib. The erroneous map must change
a bridge-only element. At unchanged density rotate rib grain from
0 to 60 degrees. Require identical mass matrices and >1% relative
L2 change in driving mobility over all probes.

For NF35 use exp(+iωt), 1 N peak at each interior vertex, reserve
the upper two. Compare the four complex velocities in m/s for each
drive at 120, 480 and 1050 Hz. Damping is 16 per second times mass.
The external element integrals use three symmetric points. Solve
by modes and compare with direct dynamic stiffness. Require every
column within 1e−9 relative L2, symmetry within 1e−12 m/(N s),
nonnegative real driving mobility and a wrong-port error above 1%.
P35a applies the same mobility limits at both angles.

### XK07

[DustyTable](luthier2-sources.md#dustytable) motivates separating
the mechanical load from the housing path. Use authored travel,
not the turntable's button geometry. Key and pedal travel 10 and
20 mm respectively, effective mass 0.05 and 0.25 kg. Sweep both
press and return independently at 0.2, 0.4 and 0.8 m/s. Use perfectly
inelastic arrival at each stop. Hold 40 ms between strokes. Switch
at 65% downward and 35% upward. Add a mid-travel reversal crossing
50% twice in each latched state as a negative control for chatter.

Require two opposite impulse signs, momentum within 1e−12 N s
and switch and stop times within 1e−12 s of distance/speed over 18
cases. A single 50% switch must produce extra transitions. Use
a 220 Hz housing mode with 0.6 kg effective mass, 20/s amplitude
decay and 0.01 m² radiating area. Compare the finite acceleration
after each impulse in the far field at 1 m with an independent
closed form, 1.2 kg/m³ air, baffled half-space, retarded clock.
Use 48 kHz over 20 ms after the last stop, including the tail from
the first one. Require relative L2 below 1e−8 and doubling distance
to halve the pressure within 1e−12 Pa at unchanged impulses. No
impulsive feedthrough term, coupling back to the hand or inference
of acoustic loudness.
