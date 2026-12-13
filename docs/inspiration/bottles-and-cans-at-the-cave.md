# Bottles and cans at the cave entrance

First Luthier computational study, 2026-12-11. The scene is wind leaving a cave
across open bottles and cans, with stalactite drops and morning dew striking
nearby objects. This is a synthesized prior study and listening sketch, not a
measurement-based recreation of particular products.

It develops the [shared Foley/instrument research direction](procedural-game-sound-design.md).
The follow-up [bottle/liquid/fill matrix](../guides/luthier-bottle-liquids.md)
parameterizes liquid properties and fill states for future studies; its current
previews resolve displaced air only.
The new study adapter uses Luthier's registration/run/audit pattern and injected
rendering. Its local vessel definitions are not yet native musical equipment or
an implementation of general vessel mechanics in the instrument hierarchy.

## Six concrete forms, based on real packaging

The selection spans familiar commercial formats; no sales-ranking claim is made.
Dimensions refer to the cited products, not every container sold in that size.
All containers are empty, open and upright for the first scene. Closure/support
effects and structural parameters remain explicit hypotheses.

| Study instance | Published dimensions and capacity | Air-mode estimate in this prior |
|---|---|---:|
| [330 mL longneck, Berlin BPD-874](https://berlinpackagingapac.com/product/330ml-beer-bottle-bpd-874-2/) | 225 mm high, 58 mm diameter; 346 mL brimful | 176.5 Hz |
| [500 mL broad swing-top, Berlin 412235](https://www.berlinpackaging.com/content/files/Beer-Brocuhure_Digital.pdf) | 236 mm high, 80 mm diameter; 500 mL nominal | 200.0 Hz |
| [750 mL Bordeaux, Berlin BP2752](https://berlinpackagingapac.com/product/750ml-bordeaux-bottle-bp2752/) | 300 mm high, 76 mm diameter; 770 mL brimful | 122.9 Hz |
| [250 mL slim aluminum can, Ardagh](https://help.nomoq.com/hubfs/Product%20Specifications/04_5_1_53_250_1_01_en.pdf?hsLang=en) | 134 mm high; 53.4 mm maximum body diameter | 395.3 Hz |
| [330 mL standard aluminum can, A-Glass](https://a-glass.co/products/aluminum/beverage-cans/330-ml-standard-beverage-can-ag-16-m700-0330-66) | Nominal 115.2 mm high, 66 mm diameter | 347.2 Hz |
| [Open food tin, Siddiqsons 400 g format](https://www.siddiqsonstinplate.com/tinplate/packedfoodcans.php) | 70/73 mm neck/body diameter, 110 mm high; tinplate steel | 680.6 Hz |

The food tin adds an open-top construction and a different metal. Its 400 g food
designation is not converted to an internal air volume. The wide opening is not
treated as a bottle neck. The slim can's published maximum diameter is retained
as an envelope, not misreported as a measured specimen diameter.

Nominal capacity, brimful capacity and cavity volume are different quantities.
The empty longneck and Bordeaux use brimful volume as an approximate cavity
volume, including uncertainty from the neck. The swing-top uses an assumed
520 mL air volume; the cans assume 270/350 mL. Bottle bore, effective neck length,
pull-tab aperture area, end corrections and loss are unmeasured priors. A closure
finish diameter is never substituted for the internal bore.

Published external shape/size informs the concrete identities, but this first
pass does not derive their glass or metal shell modes from a wall profile.
Distinct structural sounds come from documented authored modal priors. Fitting
those to controlled recordings or solving suitable shell mechanics is future work.

## Three mechanisms to keep audible and separate

**Air cavity.** The bottle and pull-tab-can approximation uses

\[
f_H=\frac{c}{2\pi}\sqrt{\frac{\pi r^2}{V(L+\Delta L)}}.
\]

`L` excludes the separately declared effective end correction. See
[UNSW's Helmholtz explanation](https://www.phys.unsw.edu.au/jw/Helmholtz.html).
The bottle approximation assumes a compact, nearly rigid cavity and short neck;
the can opening is reduced to an assumed equivalent circular aperture. The
open food tin instead uses a provisional closed-bottom/open-top air-column
estimate, `c / (4 * (depth + end correction))`. Its squat geometry makes this a
particularly uncertain approximation, not a validated tin resonance.

**Solid body.** Glass/metal wall and rim contacts drive finite modal responses.
The family definition composes this structural response with the air response.
The modes have independently authored frequency, signed dimensionless amplitude
and amplitude T60. Neither force nor radiated pressure is calibrated.
[Daniel Russell's bottle investigation](https://www.acs.psu.edu/drussell/demos/beerbottle/beerbottle.html)
illustrates why impact-excited glass modes must be distinguished from the low
air-cavity resonance. The study does not reuse its recordings, images or measured
profile as a fitted model.

**Water contact.** Stalactite and dew sources have independently frozen times and
strengths. In this first pass, drops strike vessel rims/walls and rock. The pulse
duration and contact transfer are authored approximations, not a droplet solve.
Smaller dew contacts have different strength/duration from the higher cave drops.
There are no liquid-surface impacts in this render. A future liquid-contact study
should distinguish impact from entrained-bubble sound; see the
[Cambridge dripping-tap investigation](https://www.cam.ac.uk/research/news/what-causes-the-sound-of-a-dripping-tap-and-how-do-you-stop-it).
Do not add the same pitched plink to every drop or treat an underwater bubble
model as an already calibrated airborne sound.

Wind uses a shared slow gust with independent local turbulence and exposure at
each vessel. Passive cavity filtering produces breathy resonance. It does not
predict the air-jet feedback, onset or saturation of bottle blowing. Wind blowing
out of the cave does not guarantee that every mouth will whistle. An eventual
tonal/feedback experiment should have an explicitly distinct excitation model.

## Reproduce and listen

From the repository root, with the normal project environment:

```sh
PYTHONPATH=src .venv/bin/python -B scripts/instrument_study.py luthier vessels --help
PYTHONPATH=src .venv/bin/python -B scripts/instrument_study.py luthier vessels register build/luthier-vessels/new-run --seconds 30 --seed 337
PYTHONPATH=src .venv/bin/python -B scripts/instrument_study.py luthier vessels run build/luthier-vessels/new-run
PYTHONPATH=src .venv/bin/python -B scripts/instrument_study.py luthier vessels audit build/luthier-vessels/new-run
```

Registration freezes the complete bodies, source and event controls, seed,
numerical environment, source snapshots, budgets and limitations before rendering.
There is no corpus, optimizer or model selection. Register a new run after source
changes; an existing or failed run is retained rather than overwritten.

Open the run's `index.html` to hear the full scene, dry scene, wind through the
vessels, stalactite contacts, entrance dew and the cave response alone. Each object
also has isolated air and structural ringdowns; volume-sweep clips are in `audio/`.
These are mono/stereo 24 kHz PCM16 WAV listening derivatives. The raw float scene,
components and authored IR are in `scene-float.npz`. One recorded common gain
applies to all listening clips, preserving comparisons rather than independently
maximizing the objects. The diagnostic unit impulses can consequently be louder
than their scene counterparts.

The cave response is a separate authored stereo impulse response with early
reflections and a finite late tail. It is not a measured cave or a solution for
the open cave boundary. First judge objects dry; then ask whether the spatial
processing helps the scene or hides their differences.

## First results and limits

The first run is `build/luthier-vessels/cave-entrance-v1/`. It contains 40 listening
files and a 34.2-second scene: 30 seconds of source activity, bounded vessel tails,
and the complete authored cave convolution support. Fifteen bottle/small-opening
can checks vary air volume through 100%, 75% and 50% while holding neck and loss
fixed. Measured synthetic oscillation and amplitude decay agree with the
registered formula/recurrence within the declared tolerances. These tests validate
the implementation against its model, not real-world accuracy.

The current listening bundle is `build/luthier-vessels/cave-entrance-v2/`.
It strengthens registration/archive and completion checks while preserving every
one of the first run's 40 listening WAVs byte-for-byte. Both inventories audit
successfully; the original run remains retained evidence.

The recurrence uses `h[n] = gain * rho**n * sin(theta*n)`, with
`rho = 10**(-3/(sample_rate*T60))`. T60 is an amplitude-envelope decay time, not an
energy-decay constant or bandwidth. Responses retain two T60 after the end of
the drive: a finite cutoff at a nominal minus-120 dB exponential envelope, not
mathematically infinite decay. PCM16 does not preserve that entire dynamic range.

Deterministic scene replay and artifact checks pass. A separate check over the
first run's decoded listening WAVs found a maximum reconstructed peak of about
0.866 full scale, below clipping. Listening acceptance remains pending.
No claim is made that these are acoustic replicas of the cited commercial products.

## What this can teach instrument work

### Listening rejection and can-contact comparison

The first listening review rejected much of the palette as wooden or marimba-like,
especially the aluminum cans. The original three-mode can responses are sparse,
with most energy in low/middle modes. The half-sine contact also suppresses upper
modes: the 0.65 ms pulse attenuates 4.35 kHz by about 32 dB and has a near-null
at 5.6 kHz at this sample rate. This is evidence of a modeling limitation, not a
reason to call an arbitrary brighter sound an aluminum model.

`build/luthier-vessels/can-contact-v1/` preserves a four-arm experiment:

| Arm | Interaction | Can structural response |
|---|---|---|
| Original | Original half-sine force | Original three modes |
| Contact only | Shorter pulse and a weak bandpassed noise force | Original three modes |
| Shell only | Original half-sine force | Eight authored inharmonic modes, including a split pair |
| Combined | Shorter pulse and bandpassed force | Eight-mode candidate |

Both force components pass through the same structural response; no independent
bright click is added to disguise the body. The mode frequencies, amplitudes and
losses are exploratory priors, not a solved thin shell. The contact-only arm
changes two interaction features together; separately exported pulse/burst
responses retain the evidence for a later narrower comparison.

The [thin-shell sound research](https://www.cs.cornell.edu/projects/HarmonicShells/)
motivates investigating mechanisms beyond a few independent linear modes. It does
not validate this candidate or imply that gentle droplet contacts need the same
nonlinear behavior as a large sheet-metal impact.

All arms retain the registered scene, wind, bottle/tin definitions, source strengths,
positions and cave response. The original arm must reproduce the archived v2
float scene exactly before completion. Raw files use one gain across all arms.
Additional isolated two-second copies match integrated signal energy, with gains
recorded explicitly; that is not a perceptual loudness calibration. Three common
seeds and both stalactite/dew contacts are exported for each can.

The shared Luthier timbre analyzer reports reference-percentile differences and
onset brightness, with no invented fundamental. The reference is the original
synthetic candidate, not a recording of aluminum. For the standard can and first
stalactite seed, the 0–40 ms centroid is approximately 713 Hz original, 729 Hz
contact-only, 1,375 Hz shell-only and 1,455 Hz combined. This points to the body
response as the larger spectral change in this comparison; it does not establish
that the candidate sounds more like an aluminum can.

```sh
PYTHONPATH=src .venv/bin/python -B scripts/instrument_study.py luthier can-contact register build/luthier-vessels/cave-entrance-v2 build/luthier-vessels/new-can-contact
PYTHONPATH=src .venv/bin/python -B scripts/instrument_study.py luthier can-contact run build/luthier-vessels/new-can-contact
PYTHONPATH=src .venv/bin/python -B scripts/instrument_study.py luthier can-contact audit build/luthier-vessels/new-can-contact
```

Listen to energy-matched isolated impacts first, then the fixed-gain scene. Judge
can recognition, thin-wall resonance, comfort and whether the candidate merely
becomes a generic metallic chime. No arm is automatically selected or promoted.

### More structural character with the interaction held fixed

The user found the contact/body comparison better and requested further structural
development. `build/luthier-vessels/can-structure-v2/` uses the previous combined
arm as a declared working baseline. This does not imply that the user selected
that exact arm or accepted its physical accuracy.

| Arm | Upper-mode amplitude | Selected amplitude T60 |
|---|---|---|
| Previous combined | Previous values | Previous values |
| Upper resonances | `gain * max(1, frequency/1800)**0.5` | Previous values |
| Body ring | Previous values | Multiply modes 1–4, indexed from zero, by 1.6 |
| Both | Upper-mode boost | Selected longer ringing |

All eight frequencies remain fixed. The upper intervention boosts higher modes
without compensating lower ones; it is not an energy-conserving redistribution.
The decay intervention changes four body modes, not the entire response or cave
reverb. For example, the standard can's 0.24 s mode becomes 0.384 s. The registered
protocol includes every resolved frequency, gain and T60, rather than relying on
relative controls or current defaults during replay.

The interaction, contact seeds, cavities, glass/tin responses, wind, event timing,
placement and cave response are inherited. The baseline scene must reproduce
the previous combined float scene exactly. One common gain applies across raw
comparison exports; additional complete-window energy-matched impacts retain
their explicitly recorded gain corrections. No candidate is automatically selected.

Listen for thin-wall ringing, metallic texture and impact clarity as well as
brightness. Longer persistence may make the existing close pair's beating easier
to hear; it may also drift toward a chime rather than a convincing can. These
remain authored response hypotheses, not fitted or geometrically solved shells.

```sh
PYTHONPATH=src .venv/bin/python -B scripts/instrument_study.py luthier can-contact register-structure build/luthier-vessels/can-contact-v1 build/luthier-vessels/new-can-structure
PYTHONPATH=src .venv/bin/python -B scripts/instrument_study.py luthier can-contact run build/luthier-vessels/new-can-structure
PYTHONPATH=src .venv/bin/python -B scripts/instrument_study.py luthier can-contact audit build/luthier-vessels/new-can-structure
```

### Measured bodies and instrument transfer

Next compare measured air/structural ringdowns on selected real specimens, keeping
microphone position, support and excitation explicit. Vary fill volume separately
from wall loading; changes to liquid level need not affect blown air pitch and
impact-excited structural modes in the same way. Keep measured geometry separate
from fitted effective coefficients.

Then test the same body under repeated and sustained excitation. Candidate
transfers include air-cavity/opening behavior for vessel flutes and hollow bodies,
glass response for struck idiophones, and attachment/damping behavior for thin
metal percussion. Compare a named instrument's baseline under fixed controls;
the cave mix and a successful Foley fit are not instrument-validation evidence.

Implementation: [`luthier_vessels.py`](../../src/submediant/luthier_vessels.py),
[`study orchestration`](../../scripts/luthier_vessel_study.py), and
[`behavioral checks`](../../tests/test_luthier_vessels.py).
