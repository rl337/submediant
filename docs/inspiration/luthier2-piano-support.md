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
three cells of the middle column, a bridge over the right column and
no additions on the left.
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

## Audit before comparison

The [MIT source](https://github.com/fan455/fan455_piano_synthesis/tree/ea868d57794b7ab97eb983035c71e227a443a4cc)
by fan455 has three relevant levels of identity.

1. The [geometry](https://github.com/fan455/fan455_piano_synthesis/blob/ea868d57794b7ab97eb983035c71e227a443a4cc/project/mesh/piano_02.geo#L913-L985)
   names plate, bridges, intersections and ribs. The
   [parameter maps](https://github.com/fan455/fan455_piano_synthesis/blob/ea868d57794b7ab97eb983035c71e227a443a4cc/project/piano_params_05.toml#L64-L66)
   assign 1–4 to bridge only, 5–24 to both and 25–72 to rib only.
   Distinguish mapped group indices from raw geometry surface numbers.
2. [Preprocessing](https://github.com/fan455/fan455_piano_synthesis/blob/ea868d57794b7ab97eb983035c71e227a443a4cc/project/fan455_piano_rust/src/fan455_piano_lib/src/piano_preprocess.rs#L127-L207)
   appends layers independently and carries the original group through.
   [Mesh loading](https://github.com/fan455/fan455_piano_synthesis/blob/ea868d57794b7ab97eb983035c71e227a443a4cc/project/fan455_piano_rust/src/fan455_piano_lib/src/piano_fem_3d.rs#L156-L157)
   distinguishes both maps.
3. Both the [rib](https://github.com/fan455/fan455_piano_synthesis/blob/ea868d57794b7ab97eb983035c71e227a443a4cc/project/fan455_piano_rust/src/fan455_piano_lib/src/piano_ribs.rs#L69)
   and [bridge](https://github.com/fan455/fan455_piano_synthesis/blob/ea868d57794b7ab97eb983035c71e227a443a4cc/project/fan455_piano_rust/src/fan455_piano_lib/src/piano_bridges.rs#L73)
   loops select the bridge map. Replaying that selection with the
   disjoint local groups 0, 25 and 1 put the entire 0.45 kg increase
   on the right column instead of the middle one. **Reject this
   dispatch as a material reference.** A passing local study does
   not validate those loops or the original instrument.

## NF35 and P35a verified on the constrained board

Run the [Rust PlateModel entries](https://github.com/fan455/fan455_piano_synthesis/blob/ea868d57794b7ab97eb983035c71e227a443a4cc/project/fan455_piano_rust/src/fan455_piano_lib/src/piano_model.rs#L168-L263)
for the normal coordinate with zero thickness gradient and tension.
The host uses the pinned shear rotation rows from lines 150–151,
scalar multiplication in place of BLAS, three-point area quadrature
and its own explicit material routing, geometry buffers and eigensolve.
It bypasses the full mesh builder and its unavailable external tables.
The local ShearPanel instead integrates constant gradients and the
exact consistent mass, then solves with MechanicalSystem.mobility.

Use (height in mm, kg/m³, two shear moduli in GPa, radians) of
(9, 390, 0.72, 0.039, 2.44346095), (25, 460, 0.99, 0.077, varied)
and (40, 750, 1.06, 0.46, 1.91986621) for board, rib and bridge.
Multiply both moduli by 0.83. Use all four ports as receivers.
The held drives are (0.3, 0.4) and (0.6, 0.4) m. In
[24 drives](../../tests/fixtures/acceptance/support/board_grain.json),
including the twelve held columns, relative velocity error stayed
below 2.80e−15. Reciprocity error stayed below 3.26e−19 m/(N s).
All driving real parts were nonnegative. Shifting drive by one node
cyclically missed by at least 41%. The correctly routed mass change
agreed within 4.45e−16 kg. Rotation left mass identical and changed
the driving response by 2.538 relative L2. These comparisons measure
kernel agreement at one fixed discretization. No real-board
frequency or convergence conclusion follows.

## XK07 verified for authored strokes

The [mechanical analogy](https://github.com/aike/DustyTable/blob/95db756f1563b50ee120641cd7686458130ffbd2/Source/dsp/Mechanics.cpp#L376-L401)
is aike's standalone DustyTable DSP (MIT notice). Its button puts
the dome and two opposing stop forces into the deck. The numerical
contact law and dimensions here are independent. The
[control story](../../tests/fixtures/acceptance/support/control_stops.json)
uses piecewise linear travel and no restitution. Each reversal probe
visits fractions 0, 0.55, 0.45, 1, 0.45, 0.55, 0. The single
threshold generated twelve events across the two devices. Separate
thresholds gave four. All eighteen pairs had opposite signs and
errors below 2.78e−17 in N s and seconds. A complex pole response
agreed with the derivative of the damped sine to 3.90e−16 relative
L2 or better. Reference peaks after return ranged from 0.0413 to
0.9544 Pa in this idealized housing. Doubling distance halved pressure
exactly. The two impulses are retained separately from switch timing
and the housing pressure.

## Replay

The [frozen host](https://github.com/rl337/submediant/tree/cf242a28b12b08d4d980c91959e589dc769b74d7/scripts/support)
follows [preregistration](https://github.com/rl337/submediant/commit/96ff53a).
At that revision place the three Rust files for model, ribs and
bridges and the input TOML under one scratch directory. With rustc
1.85.1 on PATH and Python 3.13, NumPy and SciPy, run
`python scripts/support/plate.py DIRECTORY`. Two runs reproduced
[the pressure-independent mobility fixture](../../tests/fixtures/support/mobility.json)
byte for byte. Array planes are real and imaginary for 0 then 60
degrees, with frequency, receiver and drive axes. Use numerical
tolerances across platforms. `PYTHONPATH=src:tests python scripts/support/stops.py`
regenerates targets with press and return times, events, impulses
and peak pressure. Use one OpenBLAS thread for both commands.

| File | SHA-256 |
|---|---|
| piano_model.rs | 05a9b6b331d9b71ca3818a7b2911a738f37b664193b93cdbc2b6bf80fe3a1b47 |
| piano_ribs.rs | 0bbed583380fc85c8ba939a707fbc1df44e9c05316c530f7e4e1873c42a426fa |
| piano_bridges.rs | b1865acee611c92fb9f2964f43fd66b197a4d696d358dad8093b64f434e9d6e4 |
| piano_fem_3d.rs | 96d371eb2b0584ff8b1c46e9e9ed4270a16185718ac32eddea27fe24ac5fb3d4 |
| piano_preprocess.rs | 100b1a190cab505bb1159c691c30f78c06c747d7432d6c692cd13cb1b0314278 |
| piano_02.geo | 7a28d07e531ba7dc37dc6f490c4717107403b4d590db1324d8ad4346c1ffb3d6 |
| piano_params_05.toml | a74a17821b2911a36a6f8850eaa959cad2a22cda3135418cd4c5e8e524c97152 |
| Mechanics.cpp | 47b6bfcf9f1c4ba28ade55a5a2a90d55e9bb24cc7865f2e0c483d2f1c1cdc5dd |
| mobility.json | bf70606c55b61c0ee7b8c458fbbf7dfb02049ba26862f302884fdcd53f69f7e0 |
