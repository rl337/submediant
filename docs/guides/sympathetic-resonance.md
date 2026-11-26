# Shared sympathetic receiver experiments

The physical modeler now accepts optional `resonance` descriptions on supported
standalone candidates. Guitar handling remains an independent shared service in
`string_handling.py`; sympathy is implemented in `sympathetic_resonance.py` and
connected through explicit instrument drive adapters. Neither feature changes
accepted equipment defaults automatically.

## What the current physics means

The first method is a **finite observation-domain weak-coupling approximation**.
Each receiver mode applies

`h[k] = (1-r) r^k cos(2π f k / 24000)`, for `0 ≤ k < ceil(T60 × 24000)`,
with `r = exp(-ln(1000)/(T60 × 24000))`.

Modal weights and each receiver's incoming route weights sum to at most one; total
receiver gains sum to at most 0.5. These provide conservative amplitude bounds.
They do not prove mechanical energy conservation. The played source is unchanged:
there is no energy fed back into its motion, no identified bridge impedance and
no coupling-induced shortening of the source decay. A future bidirectional solver
must be a separately identified method, not a silent change to this one.

The implementation uses a short complex-pole recurrence with an explicit delayed
input subtraction, rather than a large mostly-zero filter. Modes share bounded
input history but clear their recurrence independently at finite support, preventing
floating residue from reappearing on later excitation. Muting stops new drive,
fades stored output for 240 frames by default, and clears both state and history.
Reopening within that fade is rejected. No global randomness is involved.

## Availability is performance data

A receiver's initial availability belongs in its profile. Subsequent
`ResonanceControl(frame, voice, open)` events belong in the performance and its
identity. A string may be plucked open while receiving other strings' excitation;
self-drive is excluded. A fretted note conflicts with an available open receiver,
including an unfinished closing fade. Muting must therefore be explicitly authored
before fretting. Note-off does not establish finger release or reopen the receiver.
Bars have no such automatic fret or busy rule.

The guitar audition's declared schedule opens a receiver on an authored open-note
attack and keeps it available until explicitly muted before later fretting. This
is a score-level playing assumption, not a recovered hand-motion measurement.
The engine also supports initially available strings that are never plucked.

## Reuse and observation stages

- Physical guitar: each actual string observation, including optional handling,
  before the electrical response. The wet branch receives that response once.
- Ukulele: actual per-string endpoint-drive proxy, then the existing body response
  once. Guitar pickup voltage is not substituted for this drive.
- Concrete bar candidates, including marimba: per-bar output observations with
  explicit sparse routes. These are not force or bridge-impedance measurements.
- Native xylophone: a controlled probe uses its exact pinned procedural source
  with the same receiver engine. This does not yet add resonance to native
  xylophone equipment or replace its recipe/profile.

The zero/absent path retains native execution and identities. Coupled candidates
remain unparented; converting them to existing equipment would discard coupling
and is explicitly rejected. The source fitting objectives do not yet support
interaction corpora; enabling resonance with an isolated-note fit is rejected.
This avoids fitting a dry surrogate and claiming the coupled model was optimized.

## Wood and metal percussion bars

Both can participate in acoustic or structural interactions, but neither material
nor neighboring pitch establishes a numerical coupling coefficient. Bar-to-bar,
bar-to-support and bar-to-air-resonator paths are different hypotheses.

[Ulveczki and Rucz (2020)](https://pub.dega-akustik.de/DAGA_2020/data/articles/000101.pdf)
model two-way xylophone bar/resonator interaction and compare with measurements.
[Soares, Debut and Antunes (2022)](https://novaresearch.unl.pt/en/publications/the-vibroacoustic-interaction-in-mallet-percussion-instruments-mo/)
model multiple bar and acoustic-resonator modes for mallet instruments and report
experimental validation. [Bork and Meyer (1985)](https://pas.org/wp-content/uploads/2024/03/ressept85.48-57.pdf)
discuss how resonators alter radiation and extract energy from bars, changing decay.
These support investigating coupling; they do not justify a universal adjacent-bar
weight or treating wooden bar partials as guitar-string harmonics.

## Commands and current evidence

`python3 scripts/instrument_study.py resonance-study guitar OUTPUT` builds an
immutable derived candidate and renders the existing 30.5-second phrase plus the
full sympathetic tail. It writes dry, combined and isolated wet WAVs, controls,
render identity, shared eleven-band/temporal and timbre diagnostics, and a receiver
excitation report. A separate wet-only file uses a clearly labelled ×50 inspection
gain (+33.98 dB); the combined audition retains the frozen training-derived gain.

`resonance-study probes OUTPUT` runs controlled uke and marimba candidate probes,
plus the exact native xylophone source probe. These use the same engine and shared
diagnostics. They do not open new reference recordings or alter packaged profiles.
For general candidates, `modeler audition CANDIDATE OUTPUT --resonance-controls
CONTROLS.json` accepts a strict array of availability controls.

Reviewed results live under `build/physics-resonance/`. Guitar wet self-energy is
about 66.7 dB below dry over the full phrase, so no audible improvement is claimed.
Receiver reports distinguish available excitation from transfer gain; the exact
finite kernel gain at its own frequency is approximately 0.4995 before modal,
route and receiver weights. All-muted output exactly equals dry. The phrase has
limited available resonant excitation at these conservative settings.

The current uke, marimba and xylophone sensitivity probes produce different,
small wet components. These are deliberately declared topologies, not a fair
cross-instrument ranking or recovered coupling. The reports include dry energy,
wet self-energy, the coherent cross term and combined energy; wet self-energy
alone does not describe how the sum changes.

## Re-evaluation needs

Collect controlled pairs with other strings/bars damped versus free, known tuning,
muting, fretting, excitation and recording position. For bars, separately document
resonators, support mounting and geometry. Existing fitted responses may already
contain coupling, so adding another layer could double-count it. Refit source
losses and coupling jointly only after suitable interaction evidence exists.
Unknown measurements, recording conditions and any new corpus rights must remain
explicit. Handling roughness/contact parameters likewise remain authored until
appropriate gesture-labelled recordings are available.
