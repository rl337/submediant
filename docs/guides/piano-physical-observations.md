# Piano hammer, bridge, and soundboard observations

The research path follows one strike through four observable quantities.
Keeping their units separate makes it possible to locate a weak register
before tuning the acoustic output.

| Quantity | Model observation | Unit |
| --- | --- | --- |
| Hammer contact | Integrate nonlinear felt compression against outgoing string waves. Keep the force amplitude and integrate it over time for the impulse. | N, N·s |
| String load at bridge | Drive the stiff-string modes with the contact force and observe the tension times the signed slope at the fixed endpoint. | N |
| Bridge motion | Apply the rectangular panel's modal mobility to the endpoint force. | m/s |
| Radiated pressure | Integrate panel velocity over its area and take its time derivative for a compact, on-axis pressure proxy. | Pa |

The isolated-note probe treats one string per key. It omits the bending
contribution to endpoint shear and feeds the panel in one direction, without
loading the string back through the bridge. The plate is uniformly thick
with an effective rib frequency scale. The compact radiation expression is
a diagnostic and has limited validity once the board dimensions are comparable
to acoustic wavelengths. In particular, the treble pressure estimate lacks
rib-scale propagation, wave interference and microphone response.

## Literature behind the stages

- **A. Chaigne and A. Askenfelt, “Numerical simulations of piano strings. I. A
  physical model for a struck string using finite difference methods”**,
  *Journal of the Acoustical Society of America* **95**, 1112–1118 (1994).
  Establishes a time-domain hammer–string modeling approach with a stiff
  string. Submediant uses a reduced contact and modal model. [Paper](https://doi.org/10.1121/1.408459)
- **A. Chaigne and A. Askenfelt, “Numerical simulations of piano strings. II.
  Comparisons with measurements and systematic exploration of some
  hammer-string parameters”**, *Journal of the Acoustical Society of
  America* **95**, 1631–1640 (1994). Gives a route for checking hammer
  contact and the effects of physical parameters against measurements.
  The current Yamaha library supplies acoustic recordings without measured
  hammer force. [Paper](https://doi.org/10.1121/1.408549)
- **G. Weinreich, “Coupled piano strings”**, *Journal of the Acoustical
  Society of America* **62**, 1474–1484 (1977). Relates bridge coupling
  to energy exchange among unison strings and their decay. Such decay
  needs a coupled model for quantitative comparison. [Paper](https://doi.org/10.1121/1.381677)
- **X. Boutillon and K. Ege, “Vibroacoustics of the piano soundboard:
  Reduced models, mobility synthesis, and acoustical radiation regime”**,
  *Journal of Sound and Vibration* (2013). Distinguishes the board's
  low-frequency plate-like behavior from higher-frequency propagation
  between ribs. This supports measuring bridge mobility separately and
  bounds the interpretation of the compact pressure proxy. [Paper](https://doi.org/10.1016/j.jsv.2013.03.015)
- **N. H. Fletcher and T. D. Rossing, *The Physics of Musical Instruments*.**
  Covers stiff strings, piano excitation, soundboards, and radiation.
  [Book](https://doi.org/10.1007/978-0-387-21603-4)

## First fixed-gain comparison

On 26 previously examined Salamander Yamaha C5 recordings, the modeled
treble-to-bass contrast over the first 75 ms was −6.2 dB in contact impulse,
−13.5 dB in bridge force, −22.7 dB in local bridge velocity, and −24.3 dB
in the compact pressure proxy. The corresponding ratio in the recorded
audio was −8.0 dB. These are ratios of geometric means within the observed
pitch groups. They expose how much register dependence each stage adds.
The recording has an unknown microphone calibration. Model pressure and
recorded PCM therefore have no common absolute scale.

The run keeps modeled forces and pressures in their original units.
The Luthier analyzer uses normalized-float input, so a pressure crop with a
peak above 1 Pa is divided by its peak only for spectral analysis. This
scalar cancels from the reported percentile shares. The output retains each
divisor, reference-only band schema, and unscaled physical RMS value.
This diagnostic gives evidence about the limits of the isolated-string
and uniform-panel models. It should not be treated as a fitted replacement
for the piano renderer.

To reproduce from a checkout with the earlier piano corpus artifacts and
research dependencies available:

```sh
OPENBLAS_NUM_THREADS=1 PYTHONPATH=.:src python scripts/piano_physical_observation.py \
  build/piano-impact-verified/panel.candidate.json \
  build/piano-deep/study-v2.py \
  build/piano-physical-observation-replay
```

Recording excerpts are from Alexander Holm's Salamander Grand Piano V3,
released under CC BY 3.0. [Original recordings and attribution](https://archive.org/details/SalamanderGrandPianoV3)

## Bridge position and treble radiation

Run the fixed-force comparison with a fresh output directory:

```sh
OPENBLAS_NUM_THREADS=1 PYTHONPATH=.:src python scripts/piano_bridge_radiation.py build/piano-bridge-radiation-new
```

The probe moves the drive point and the far-field receiver separately. A
complex, phase-aware integral over a single baffled soundboard keeps
radiation cancellations separate from dips in bridge mobility. The
instantaneous compact volume-velocity expression is the normal-direction
limit for the flat board. The air-gap probe gives conditional interference
bounds based on the strength of direct string radiation. The probe does
not calibrate that strength.

The model produced a pressure notch near 3.65 kHz that became much
shallower off-axis while bridge motion stayed fixed. A direct signal 20 dB
weaker than the board could cancel at most 0.92 dB, at any phase. The
uniform plate provides a control for testing the higher-frequency rib
channels described by Boutillon and Ege. [Soundboard mobility and radiation](https://doi.org/10.1016/j.jsv.2013.03.015)

### Gradient fit of bridge and radiation

The bounded fit compares a structure-only arm with a joint fit that includes
listening direction. Both use fixed hammer force and a coherent far-field
panel transfer. Each fit freezes its parameters before scoring the withheld
pitch groups. The objective uses 0–6 kHz spectral shape and relative
note-level contrast. It applies no gain or EQ to the rendered model.

```sh
OPENBLAS_NUM_THREADS=1 PYTHONPATH=.:src python scripts/piano_bridge_fit.py \
  build/piano-impact-verified/panel.candidate.json \
  build/piano-deep/study-v2.py \
  build/piano-bridge-fit-new
```

The joint fit improved shape on both withheld groups in the initial study,
while only one group improved with the structure-only fit. Damping reached
its bound in both arms. Treat these effective parameters as a test of the
assumed structural and directional model. Experimental bridge mobility at
multiple points and radiation from multiple angles would help separate
the parameters. [Soundboard mobility and radiation](https://doi.org/10.1016/j.jsv.2013.03.015)

### Playing the fitted panel

An action-enabled candidate may store a `radiation` profile alongside its
physical hammer. Its bridge coordinates, modal property scales, and receiver
direction use the same complex transfer as the fit. Playback realizes that
transfer as a finite impulse response with a common propagation delay and a
taper at the end of the tail. The fixed-end string force drives this
soundboard. The earlier direct-string/board blend continues to serve
historical candidates.

Use the ordinary Luthier `model build`, `model audit`, and `model piano-score`
commands with the frozen candidate. Fit parameters and propagation direction
are carried in candidate JSON. The time-domain signal inherits the previous
global output coefficients. The fit covers 0–6 kHz; full-band playback uses
the equivalent panel's extrapolation above that range.

### Wire scale and unison strikes

The fitted radiation model can accept an optional `string_scale` in the
piano action. Each knot supplies a speaking length, tension and steel-core
diameter. The wire stiffness follows the core geometry. The effective
linear mass is inferred from the tuned fundamental, which includes the
mass contributed by bass winding. The knot values are assumptions and do
not identify the Yamaha's wire gauges.

The optional unison model treats the wires as parallel mechanical loads
during hammer contact. A single felt-force pulse is apportioned by their
impedance. Small tension differences produce the tuned spread. The
single-, double- and triple-wire boundaries and the una corda wire count
are approximations. After contact, the modeled wire forces add at the
bridge. This supplies the combined drive to the existing fitted
soundboard. Mutual post-contact energy exchange remains a separate
mechanism. [Coupled piano strings](https://doi.org/10.1121/1.381677)

A separate control derives additional modal decay from the magnitude of
the bridge reflection coefficient. It leaves the reactive frequency
shift out. The first comparison overdamped the tails, plausibly because
the retained effective string decay already includes some board loss.
Geometry and bridge losses can therefore be tested independently.
[Struck-string measurements](https://doi.org/10.1121/1.408549)

The optional `reflected_contact` wire-scale control admits returning
waves during felt compression. A reduced fixed-end image-source model
supplies signed, damped travel delays from the strike position. The
unison strings retain their existing post-contact modes. This is a
contact-stage approximation, with shared nondispersive reflection times
and no measured bridge termination. It targets the interval in which a
returning wave can still influence the hammer force.
[Struck-string modeling](https://doi.org/10.1121/1.408459)

### Hammer calibration across velocity layers

A physical hammer may specify an optional `registers` list. Each knot
multiplies the model's effective hammer mass and felt stiffness at
that pitch. The multipliers interpolate between knots and hold their
endpoint values outside. They affect felt compression and momentum
transfer before the signal reaches the soundboard.

The initial Salamander calibration compared five dynamic layers per pitch,
with pitches withheld as groups. A register fit improved average
attack shape on separate MAESTRO chords and regressed on its withheld
Yamaha pitches. A shared fit improved its separately withheld five-layer
sweep and regressed on the MAESTRO chords. These are experimental
coefficients. The fitted tradeoff remains evidence that measured dynamic
response and chord transfer need separate checks.
[Hammer–string measurement comparisons](https://doi.org/10.1121/1.408549)

### Soundboard crown and downbearing

The exploratory Model B crown term adds positive stiffness to fixed plate
modes. It omits the residual stress from assembly and the change in
equilibrium under string downbearing. Its nearly tied flat and crowned
fits therefore describe the sensitivity of that approximation under the
strike-spectrum objective.

- Mamou-Mani, Frelat and Besnainou model initial crown, ribs, bridges and
  downbearing together. They compare linear and geometrically nonlinear
  prestress calculations and examine natural frequencies and bridge
  mobility. The initial crown and applied load are separate inputs.
  [Numerical simulation of a piano soundboard under downbearing](https://doi.org/10.1121/1.2836787)
- Corradi, Miccoli, Squicciarini and Fazioli model rib and bridge assembly,
  including the residual stress and crown it creates. They measure one
  grand soundboard before bridge attachment, after bridge attachment and
  after mounting it in the rim. For their instrument, variation in rim
  restraint was most apparent below about 200 Hz. That is an observation
  about assembly and boundary conditions, not a universal crown cutoff.
  [Modal analysis at successive manufacturing stages](https://doi.org/10.1016/j.apacoust.2017.04.010) ·
  [Open manuscript](https://hdl.handle.net/11311/1022091)
- Boutillon and Ege distinguish lower-frequency whole-board behavior from
  higher-frequency waves guided between ribs. The latter gives a separate
  physical mechanism to check for the treble response.
  [Reduced models, mobility synthesis and radiation](https://doi.org/10.1016/j.jsv.2013.03.015)

A loaded-board fit should specify the unloaded crown and assembly stress,
apply the vertical components of string tension at the bridge seats, and
solve for the installed equilibrium. Linearize small vibrations around
that equilibrium and score low-order modal frequencies, mode shapes and
bridge driving-point mobility. Reserve strike recordings for validating
the string–bridge–board system and its microphone observation.
