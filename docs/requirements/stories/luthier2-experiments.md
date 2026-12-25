# Luthier2 experiment stories

Each story describes a decision a player, builder or researcher needs to make. The linked record owns its hypothesis, fixture, tolerances, paired observations, verdict and limitations. A failed hypothesis is a valid outcome. A missing reference leaves the question open. The [investigation plan](../../inspiration/luthier2-plan.md) tracks dependencies and retests.

See [executable acceptance stories](../../guides/luthier2-acceptance.md) for current behavior, independent checks and remaining migration work.

## Replay a historical experiment

The implementation links below open immutable source files in Git. Use the linked revision in a separate checkout. The last [integrated research tree](https://github.com/rl337/submediant/tree/dec7828bb17822aa3d16089fbd4f3302c4fe4e70) contains all the retired commands, adapters, test fixtures and original scripts. Where the initial implementation changed, consult the linked record for its generating revision and environment. Original private audio, generated tables and external checkouts are still required where specified. A Git checkout alone cannot reproduce machine timings or recover private samples.

```sh
git worktree add --detach ../submediant-replay dec7828bb17822aa3d16089fbd4f3302c4fe4e70
cd ../submediant-replay
# Use the dependencies and numerical constraints at this revision.
PYTHONPATH=src python scripts/instrument_study.py luthier list --json
```

Run the record’s commands there with fresh destinations. For the early studies from H01 through A01, the [archived guide](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/docs/guides/luthier2.md) gives the baseline and comparison commands. For an earlier implementation use the commit in its source link instead. Never pair a saved baseline with different source or controls. Keep hashes, source credits, rights and negative results. For new work follow [LUT-10](../luthier.md#lut-10--luthier2-experiments) and use [the current component guide](../../guides/luthier2.md). Design the measurement first, freeze the comparison, implement one intervention and score every case. The stories describe research scope and do not enable equipment by default.

**Correction to CORE10.** The archived kit run requested a smaller plate block but the resolved component used the default block. The reported timing and PCM match cannot validate that reduction. See the [corrected record](../../inspiration/luthier2-playback-fidelity.md) and RE24.

## H01 — Keep a short hammer impact stable

As a piano builder, I want to improve the hammer force estimate at 96 kHz while preserving impulse.

**Acceptance** — Across all eight impacts, require midpoint integration to halve relative L2 error in binned force and keep relative impulse error at or below 0.0001 against the refined reference. [Protocol and evidence](../../inspiration/luthier2-experiments.md)

**Story** `luthier2_hammer` · [Implementation at efa5716](https://github.com/rl337/submediant/blob/efa57165f5cc068562324bd8be572eebd25aa479/src/submediant/luthier_commands/hammer_study.py) · [Replay `hammer-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/hammer_study.py)

## F01 — Trace a construction change through the instrument

As an instrument designer, I want to distinguish coupling, pickup placement and damping.

**Acceptance** — Check reciprocal bridge response, signed pickup nulls and decay separately across all cases. [Protocol and evidence](../../inspiration/luthier2-experiments.md)

**Story** `luthier2_family` · [Implementation at efa5716](https://github.com/rl337/submediant/blob/efa57165f5cc068562324bd8be572eebd25aa479/src/submediant/luthier_commands/family_study.py) · [Replay `family-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/family_study.py)

## B01 — Reduce bridge attachment cost

As a piano builder, I want to use fewer support points without losing local response.

**Acceptance** — Compare complex mobility against dense pins at the same total mass and retain phase errors. [Protocol and evidence](../../inspiration/luthier2-experiments.md)

**Story** `luthier2_pin` · [Implementation at dfa08d9](https://github.com/rl337/submediant/blob/dfa08d975f306c1d8c44d6edb721310508997870/src/submediant/luthier_commands/pin_study.py) · [Replay `pin-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/pin_study.py)

## C01 — Reject contact aliasing

As a piano builder, I want to reduce folded high-frequency energy without shifting contact time.

**Acceptance** — Match delay and compare passband ripple and stopband attenuation at each rate. [Protocol and evidence](../../inspiration/luthier2-experiments.md)

**Story** `luthier2_contact` · [Implementation at dfa08d9](https://github.com/rl337/submediant/blob/dfa08d975f306c1d8c44d6edb721310508997870/src/submediant/luthier_commands/contact_study.py) · [Replay `contact-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/contact_study.py)

## S01/S02 — Repeat a stroke after lifting the bow

As a string player, I want to hear how slip and cooling change the next attack.

**Acceptance** — Measure slip onset and residual heat separately. Preserve unresolved timing differences. [Protocol and evidence](../../inspiration/luthier2-experiments.md)

**Story** `luthier2_rosin` · [Implementation at ea0cbb1](https://github.com/rl337/submediant/blob/ea0cbb108c4b770be8a7b2f93217563a2ce15e73/src/submediant/luthier_commands/rosin_study.py) · [Replay `rosin-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/rosin_study.py)

## RB01 — Share bow load during a double stop

As a string player, I want to vary string clearance without applying the full hand force twice.

**Acceptance** — Check equilibrium, lifted contacts and the single-string limit against an independent spring balance. [Protocol and evidence](../../inspiration/luthier2-experiments.md)

**Story** `luthier2_ribbon` · [Implementation at 24f46aa](https://github.com/rl337/submediant/blob/24f46aa1913632eaa11bcd166f326e8e36f0c3b6/src/submediant/luthier_commands/ribbon_study.py) · [Replay `ribbon-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/ribbon_study.py)

## P01 — Model the full width of a rib

As a piano builder, I want to separate the effects of rib stiffness and added mass.

**Acceptance** — Compare centerline and finite-width bridge mobility with numerical quadrature. Check the bare panel and measure the strongest peak shift at fixed mass. [Protocol and evidence](../../inspiration/luthier2-experiments.md)

**Story** `luthier2_panel` · [Implementation at a9cdff5](https://github.com/rl337/submediant/blob/a9cdff5b8e33958966430265b0407291528d6e94/src/submediant/luthier_commands/panel_study.py) · [Replay `panel-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/panel_study.py)

## W01 — Change a component mid-note

As an instrument designer, I want to switch condition without an artificial click.

**Acceptance** — Measure the worst step over the transition and retain ringing tails and the abrupt control. [Protocol and evidence](../../inspiration/luthier2-experiments.md)

**Story** `luthier2_fault` · [Implementation at 407e335](https://github.com/rl337/submediant/blob/407e33583517643908b31b0ef413464823bc4116/src/submediant/luthier_commands/fault_study.py) · [Replay `fault-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/fault_study.py)

## A01 — Choose a room for a spread chord

As a recording engineer, I want to keep a rolled chord from counting as many separate attacks.

**Acceptance** — Compare grouped and simultaneous attacks, preserve dry samples and check microphone arrivals. [Protocol and evidence](../../inspiration/luthier2-experiments.md)

**Story** `luthier2_room` · [Implementation at d2b5503](https://github.com/rl337/submediant/blob/d2b5503d10b7cd541a337999b67d1365d28841e6/src/submediant/luthier_commands/room_study.py) · [Replay `room-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/room_study.py)

## G01 — Distinguish strings playing the same pitch

As a guitar builder, I want to hear the effect of wire stiffness and fret position.

**Acceptance** — Verify open tuning, partial stretch, aperture and export replay for every course. [Protocol and evidence](../../inspiration/luthier2-modeler.md)

**Story** `luthier2_scale` · [Implementation at 30d8696](https://github.com/rl337/submediant/blob/30d869624ca1e484594899a261093285f651d492/src/submediant/luthier_commands/scale_study.py) · [Replay `scale-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/scale_study.py)

## G02 — Hear saddle losses near a resonance

As a guitar builder, I want to change decay without accidentally retuning a string.

**Acceptance** — Compare partial lifetimes with zero coupling and check nonnegative loss and frequency invariance. [Protocol and evidence](../../inspiration/luthier2-modeler.md)

**Story** `luthier2_loading` · [Implementation at 30d8696](https://github.com/rl337/submediant/blob/30d869624ca1e484594899a261093285f651d492/src/submediant/luthier_commands/loading_study.py) · [Replay `loading-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/loading_study.py)

## STR01 — Keep the picking hand near the saddle

As a guitarist, I want to hold physical pluck distance fixed while fretting.

**Acceptance** — Check the signed harmonic nulls on six courses and four frets before pickup weighting. [Protocol and evidence](../../inspiration/luthier2-hand.md)

**Story** `luthier2_hand` · [Implementation at 3b7a251](https://github.com/rl337/submediant/blob/3b7a2512771b52bef8c6e315a76e00870a589e01/src/submediant/luthier_commands/hand_study.py) · [Replay `hand-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/hand_study.py)

## STR03 — Trace vibration into a silent string

As a guitar builder, I want to tell a returning force from one-way coloration.

**Acceptance** — Measure signed transfer, donor loading and reversal with disconnected and isolated controls. [Protocol and evidence](../../inspiration/luthier2-transfer.md)

**Story** `luthier2_transfer` · [Implementation at 3b7a251](https://github.com/rl337/submediant/blob/3b7a2512771b52bef8c6e315a76e00870a589e01/src/submediant/luthier_commands/transfer_study.py) · [Replay `transfer-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/transfer_study.py)

## HIT01 — Strike a moving wire again

As a pianist, I want to know when a returning hammer changes the next attack.

**Acceptance** — Compare motion and impulse through first separation for opposite wire velocities. [Protocol and evidence](../../inspiration/luthier2-contact-results.md#hit01--second-hammer-impulse)

**Story** `luthier2_restrike` · [Implementation at 3b7a251](https://github.com/rl337/submediant/blob/3b7a2512771b52bef8c6e315a76e00870a589e01/src/submediant/luthier_commands/restrike_study.py) · [Replay `restrike-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/restrike_study.py)

## HIT03 — Vary the footprint of a strike

As a drummer, I want to distinguish a broad tom strike from a point impact.

**Acceptance** — Compare circular patch averages with an independent membrane integral and the point limit. [Protocol and evidence](../../inspiration/luthier2-contact-results.md#hit03--finite-tom-strike)

**Story** `luthier2_head` · [Implementation at 3b7a251](https://github.com/rl337/submediant/blob/3b7a2512771b52bef8c6e315a76e00870a589e01/src/submediant/luthier_commands/head_study.py) · [Replay `head-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/head_study.py)

## MOVE01 — Assign four limbs to simultaneous hits

As a drummer, I want to identify passages requiring an occupied hand or foot.

**Acceptance** — Compare assignments to exhaustive feasible layouts, including impossible combinations. [Protocol and evidence](../../inspiration/luthier2-limb.md)

**Story** `luthier2_limb` · [Implementation at 3b7a251](https://github.com/rl337/submediant/blob/3b7a2512771b52bef8c6e315a76e00870a589e01/src/submediant/luthier_commands/limb_study.py) · [Replay `limb-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/limb_study.py)

## MOVE02 — Allow time to reach the next drum

As a drummer, I want to recognize transitions that exceed travel and recovery time.

**Acceptance** — Sweep distances and frame gaps for both hands. Check the earliest same-hand strike and all feasible assignments with and without a prepared alternate. [Protocol and evidence](../../inspiration/luthier2-reach.md)

**Story** `luthier2_reach` · [Implementation at 3b7a251](https://github.com/rl337/submediant/blob/3b7a2512771b52bef8c6e315a76e00870a589e01/src/submediant/luthier_commands/reach_study.py) · [Replay `reach-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/reach_study.py)

## WIND01 — Validate a passive tube

As a wind instrument maker, I want to trust the units and phase of a measured impedance.

**Acceptance** — Compare real and imaginary components, area scaling, peaks and rejection of unknown units. [Protocol and evidence](../../inspiration/luthier2-bore.md)

**Story** `luthier2_bore` · [Implementation at 3b7a251](https://github.com/rl337/submediant/blob/3b7a2512771b52bef8c6e315a76e00870a589e01/src/submediant/luthier_commands/bore_study.py) · [Replay `bore-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/bore_study.py)

## AIR01 — Change fingering without rescaling the tube

As a woodwind maker, I want to predict the shift caused by an open side hole.

**Acceptance** — Withhold resonances and compare closed and open branches against independent networks. [Protocol and evidence](../../inspiration/luthier2-holes.md)

**Story** `luthier2_holes` · [Implementation at 3b7a251](https://github.com/rl337/submediant/blob/3b7a2512771b52bef8c6e315a76e00870a589e01/src/submediant/luthier_commands/holes_study.py) · [Replay `holes-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/holes_study.py)

## STR02 — Land a finger on a ringing string

As a guitarist, I want to separate muting from the energy of a new pull.

**Acceptance** — Measure removed motion, contact work and release against a string starting at rest. [Protocol and evidence](../../inspiration/luthier2-landing.md)

**Story** `luthier2_landing` · [Implementation at 1cc8650](https://github.com/rl337/submediant/blob/1cc86501a13a4071a5187a5c1988e7c981b0150f/src/submediant/luthier_commands/landing_study.py) · [Replay `landing-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/landing_study.py)

## STR04 — Feel the string return under the bow

As a string player, I want to distinguish sticking from sliding after a reflection.

**Acceptance** — Check differential velocity, direction and contact force on a lossless string. [Protocol and evidence](../../inspiration/luthier2-slip.md)

**Story** `luthier2_slip` · [Implementation at 1cc8650](https://github.com/rl337/submediant/blob/1cc86501a13a4071a5187a5c1988e7c981b0150f/src/submediant/luthier_commands/slip_study.py) · [Replay `slip-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/slip_study.py)

## HIT02 — Change the hardness of a mallet

As a percussionist, I want to hear an impact with finite contact time.

**Acceptance** — Score separation, impulse and modal work against a refined four-mode bar. [Protocol and evidence](../../inspiration/luthier2-mallet.md)

**Story** `luthier2_mallet` · [Implementation at 1cc8650](https://github.com/rl337/submediant/blob/1cc86501a13a4071a5187a5c1988e7c981b0150f/src/submediant/luthier_commands/mallet_study.py) · [Replay `mallet-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/mallet_study.py)

## AIR02 — Predict the first sound after a breath

As a flutist, I want to know whether jet travel alone explains delay.

**Acceptance** — Retain both edge lengths, pressure ramps and failed starts when comparing timing. [Protocol and evidence](../../inspiration/luthier2-jet.md)

**Story** `luthier2_jet` · [Implementation at 1cc8650](https://github.com/rl337/submediant/blob/1cc86501a13a4071a5187a5c1988e7c981b0150f/src/submediant/luthier_commands/jet_study.py) · [Replay `jet-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/jet_study.py)

## AIR03 — Separate reed closure from leakage

As a woodwind maker, I want to tell when a smoother closure materially improves the fit.

**Acceptance** — Compare contact activity and harmonic error against the predeclared improvement threshold. [Protocol and evidence](../../inspiration/luthier2-reed.md)

**Story** `luthier2_reed` · [Implementation at fff5e98](https://github.com/rl337/submediant/blob/fff5e989e01d655fbd3f7a0178a896b6f2f94cec/src/submediant/luthier_commands/reed_study.py) · [Replay `reed-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/reed_study.py)

## WIND02 — Recognize a failed attack

As a wind player, I want to distinguish late speech from silence and a wrong register.

**Acceptance** — Check the stability boundary and classify all starts, including wrong-register locks. [Protocol and evidence](../../inspiration/luthier2-onset.md)

**Story** `luthier2_onset` · [Implementation at fff5e98](https://github.com/rl337/submediant/blob/fff5e989e01d655fbd3f7a0178a896b6f2f94cec/src/submediant/luthier_commands/onset_study.py) · [Replay `onset-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/onset_study.py)

## AIR04 — Follow a valve through a transition

As a brass player, I want to avoid unexplained energy gain when a path splits.

**Acceptance** — Check signed power at junctions and preserve peak ties at both endpoints. [Protocol and evidence](../../inspiration/luthier2-valve.md)

**Story** `luthier2_valve` · [Implementation at fff5e98](https://github.com/rl337/submediant/blob/fff5e989e01d655fbd3f7a0178a896b6f2f94cec/src/submediant/luthier_commands/valve_study.py) · [Replay `valve-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/valve_study.py)

## STR07 — Retune one ringing string

As a harpist, I want to hear a pitch change without restarting nearby strings.

**Acceptance** — Measure phase, beating and energy for changed and untouched strings. [Protocol and evidence](../../inspiration/luthier2-harp.md)

**Story** `luthier2_harp` · [Implementation at fff5e98](https://github.com/rl337/submediant/blob/fff5e989e01d655fbd3f7a0178a896b6f2f94cec/src/submediant/luthier_commands/harp_study.py) · [Replay `harp-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/harp_study.py)

## CORE07 — Know which model reached playback

As an instrument designer, I want to detect stale equipment after a candidate changes.

**Acceptance** — Trace request, selected parameters and rendered identity through three ukulele assemblies. [Protocol and evidence](../../inspiration/luthier2-lineage.md)

**Story** `luthier2_lineage` · [Implementation at 0292081](https://github.com/rl337/submediant/blob/0292081c40d14ac826b824c84ea8f67ff2611b82/src/submediant/luthier_commands/lineage_study.py) · [Replay `lineage-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/lineage_study.py)

## AIR07 — Separate duct coupling from a pitch change

As a wind player, I want to locate the notch caused by a nasal branch.

**Acceptance** — Compare notch frequency and depth across three ideal ducts and disconnected controls. [Protocol and evidence](../../inspiration/luthier2-tract.md)

**Story** `luthier2_tract` · [Implementation at 0292081](https://github.com/rl337/submediant/blob/0292081c40d14ac826b824c84ea8f67ff2611b82/src/submediant/luthier_commands/tract_study.py) · [Replay `tract-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/tract_study.py)

## AIR08 — Share rotating tone sources

As an organist, I want to keep phase continuous as keys enter and leave.

**Acceptance** — Check staggered gates, foldback, leakage and release against a common wheel clock. With leakage off, compare phase-error correlation for shaft-wide and wheel-local speed variations. [Protocol and evidence](../../inspiration/luthier2-wheel.md)

**Story** `luthier2_wheel` · [Implementation at 0292081](https://github.com/rl337/submediant/blob/0292081c40d14ac826b824c84ea8f67ff2611b82/src/submediant/luthier_commands/wheel_study.py) · [Replay `wheel-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/wheel_study.py)

## MOVE10 — Control hi-hat closure and release

As a drummer, I want to control how much the hats ring after release and avoid chatter as my grip changes.

**Acceptance** — Vary closure speed, grip and reopening time. Check impulse, wash and ping decay, residual energy and silent motion. Verify one switch each way on noisy grip ramps with separate closing and opening thresholds. [Protocol and evidence](../../inspiration/luthier2-pedal.md)

**Story** `luthier2_pedal` · [Implementation at 57cdd04](https://github.com/rl337/submediant/blob/57cdd04e48e3acc86dd2b78bfa878d8c18c5d854/src/submediant/luthier_commands/pedal_study.py) · [Replay `pedal-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/pedal_study.py)

## HIT08 — Let two cymbal rims collide

As a drummer, I want to distinguish a closing impact from motion without contact.

**Acceptance** — Check five impact events and two silent controls for timing and impulse. [Protocol and evidence](../../inspiration/luthier2-hats.md)

**Story** `luthier2_hats` · [Implementation at 57cdd04](https://github.com/rl337/submediant/blob/57cdd04e48e3acc86dd2b78bfa878d8c18c5d854/src/submediant/luthier_commands/hats_study.py) · [Replay `hats-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/hats_study.py)

## AIR06 — Account for flow around a reed

As a free-reed maker, I want to see how side gaps affect starting and bending.

**Acceptance** — Vary clearance in both directions and measure threshold and bend limits. [Protocol and evidence](../../inspiration/luthier2-clearance.md)

**Story** `luthier2_clearance` · [Implementation at 57cdd04](https://github.com/rl337/submediant/blob/57cdd04e48e3acc86dd2b78bfa878d8c18c5d854/src/submediant/luthier_commands/clearance_study.py) · [Replay `clearance-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/clearance_study.py)

## AIR09 — Keep feedback stable across audio blocks

As a keyboard player, I want to hear the same attack regardless of buffer size.

**Acceptance** — Compare two-operator feedback histories and output across block partitions. Isolate gain interpolation and check free-running and reset phases after unequal silent intervals. [Protocol and evidence](../../inspiration/luthier2-feedback.md)

**Story** `luthier2_feedback` · [Implementation at 57cdd04](https://github.com/rl337/submediant/blob/57cdd04e48e3acc86dd2b78bfa878d8c18c5d854/src/submediant/luthier_commands/feedback_study.py) · [Replay `feedback-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/feedback_study.py)

## BODY01 — Follow the same vibration mode after an edit

As an instrument designer, I want to avoid confusing a mode crossing with a sudden timbre change.

**Acceptance** — Track mass-weighted shapes through two rib sweeps and report ambiguous matches. [Protocol and evidence](../../inspiration/luthier2-tracking.md)

**Story** `luthier2_tracking` · [Implementation at b4f5332](https://github.com/rl337/submediant/blob/b4f533217e9d13444a2e38293abd039ddb8ff728/src/submediant/luthier_commands/tracking_study.py) · [Replay `tracking-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/tracking_study.py)

## BODY02 — Tune a cavity by changing neck length

As an instrument maker, I want to predict both resonances at a fixed opening.

**Acceptance** — Hold area and volume fixed and compare both poles against an independent solution. [Protocol and evidence](../../inspiration/luthier2-aperture.md)

**Story** `luthier2_aperture` · [Implementation at b4f5332](https://github.com/rl337/submediant/blob/b4f533217e9d13444a2e38293abd039ddb8ff728/src/submediant/luthier_commands/aperture_study.py) · [Replay `aperture-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/aperture_study.py)

## BODY03 — Tie surface defects to distance

As a turntable designer, I want to make a defect stop and reverse with the surface.

**Acceptance** — Compare event positions during motion, rest and direction reversal. [Protocol and evidence](../../inspiration/luthier2-defect.md)

**Story** `luthier2_defect` · [Implementation at b4f5332](https://github.com/rl337/submediant/blob/b4f533217e9d13444a2e38293abd039ddb8ff728/src/submediant/luthier_commands/defect_study.py) · [Replay `defect-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/defect_study.py)

## BODY04 — Identify directional cancellation

As a recording engineer, I want to predict how signed radiating patches combine at a microphone.

**Acceptance** — Compare phase and arrival delays against co-located and opposite-sign controls. [Protocol and evidence](../../inspiration/luthier2-direction.md)

**Story** `luthier2_direction` · [Implementation at b4f5332](https://github.com/rl337/submediant/blob/b4f533217e9d13444a2e38293abd039ddb8ff728/src/submediant/luthier_commands/direction_study.py) · [Replay `direction-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/direction_study.py)

## AIR05 — Share a finite air supply

As a wind instrument maker, I want to predict pressure sag when more voices start.

**Acceptance** — Compare loading and recovery for chest, bag and bellows against fixed pressure. [Protocol and evidence](../../inspiration/luthier2-supply.md)

**Story** `luthier2_supply` · [Implementation at b4f5332](https://github.com/rl337/submediant/blob/b4f533217e9d13444a2e38293abd039ddb8ff728/src/submediant/luthier_commands/supply_study.py) · [Replay `supply-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/supply_study.py)

## RE03 — Resolve equal-height peaks

As a brass maker, I want to avoid arbitrary endpoint failures in a valve sweep.

**Acceptance** — Apply a plateau-aware estimate to endpoint frequencies and retain an injected bias control. [Protocol and evidence](../../inspiration/luthier2-peak.md)

**Story** `luthier2_peak` · [Implementation at bddc2e6](https://github.com/rl337/submediant/blob/bddc2e609cbe7a02046f1841b517a7b75f2a015d/src/submediant/luthier_commands/peak_study.py) · [Replay `peak-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/peak_study.py)

## STR05 — Control fretboard contact

As a bass player, I want to separate clearance from finger withdrawal.

**Acceptance** — Measure first contact and decay while varying each factor independently. [Protocol and evidence](../../inspiration/luthier2-collision.md)

**Story** `luthier2_collision` · [Implementation at b65432c](https://github.com/rl337/submediant/blob/b65432cda4a4f8f42b0327d58b47cad7609506e5/src/submediant/luthier_commands/collision_study.py) · [Replay `collision-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/collision_study.py)

## STR06 — Distinguish slip along the bow ribbon

As a string player, I want to see whether edge hairs move before the center.

**Acceptance** — Hold total load fixed and compare distributed and point contact. [Protocol and evidence](../../inspiration/luthier2-shear.md)

**Story** `luthier2_shear` · [Implementation at b65432c](https://github.com/rl337/submediant/blob/b65432cda4a4f8f42b0327d58b47cad7609506e5/src/submediant/luthier_commands/shear_study.py) · [Replay `shear-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/shear_study.py)

## HIT06 — Hear a tube feed energy back into the bar

As a marimba builder, I want to distinguish two-way coupling from a filtered output.

**Acceptance** — Measure peak splitting around tuning and repeat without returning force. [Protocol and evidence](../../inspiration/luthier2-resonator.md)

**Story** `luthier2_resonator` · [Implementation at b65432c](https://github.com/rl337/submediant/blob/b65432cda4a4f8f42b0327d58b47cad7609506e5/src/submediant/luthier_commands/resonator_study.py) · [Replay `resonator-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/resonator_study.py)

## CORE01 — Preview overlapping bridge responses

As an instrument designer, I want to keep two active ports in a common reduced model.

**Acceptance** — Compare overlap transfer and port error at the same retained mode count. [Protocol and evidence](../../inspiration/luthier2-preview.md)

**Story** `luthier2_preview` · [Implementation at b65432c](https://github.com/rl337/submediant/blob/b65432cda4a4f8f42b0327d58b47cad7609506e5/src/submediant/luthier_commands/preview_study.py) · [Replay `preview-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/preview_study.py)

## MOVE03 — Prepare for an accent

As a drummer, I want to choose sticking that leaves time for the accented hit.

**Acceptance** — Compare preparation conflicts with a local assignment at identical tempo. [Protocol and evidence](../../inspiration/luthier2-sticking.md)

**Story** `luthier2_sticking` · [Implementation at b65432c](https://github.com/rl337/submediant/blob/b65432cda4a4f8f42b0327d58b47cad7609506e5/src/submediant/luthier_commands/sticking_study.py) · [Replay `sticking-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/sticking_study.py)

## HIT04 — Trace energy between paired wires

As a piano builder, I want to separate sympathetic motion from simple beating.

**Acceptance** — Measure transfer through a shared loss port with matched and detuned wires. [Protocol and evidence](../../inspiration/luthier2-unison.md)

**Story** `luthier2_unison` · [Implementation at b65432c](https://github.com/rl337/submediant/blob/b65432cda4a4f8f42b0327d58b47cad7609506e5/src/submediant/luthier_commands/unison_study.py) · [Replay `unison-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/unison_study.py)

## HIT05 — Control which partials survive damping

As a pianist, I want to distinguish damper position from partial pedal depth.

**Acceptance** — Cross pad position and pressure and measure each partial’s remaining energy. [Protocol and evidence](../../inspiration/luthier2-damper.md)

**Story** `luthier2_damper` · [Implementation at b65432c](https://github.com/rl337/submediant/blob/b65432cda4a4f8f42b0327d58b47cad7609506e5/src/submediant/luthier_commands/damper_study.py) · [Replay `damper-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/damper_study.py)

## MOVE05 — Check the stick after the first hit

As a drummer, I want to control a second strike through rebound.

**Acceptance** — Measure return time and second impulse against free rebound. [Protocol and evidence](../../inspiration/luthier2-rebound.md)

**Story** `luthier2_rebound` · [Implementation at b65432c](https://github.com/rl337/submediant/blob/b65432cda4a4f8f42b0327d58b47cad7609506e5/src/submediant/luthier_commands/rebound_study.py) · [Replay `rebound-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/rebound_study.py)

## HIT09 — Distinguish delayed modal transfer from numerical drift

As a cymbal maker, I want to trust the timing of a crash response.

**Acceptance** — Refine the integration step and compare energy exchange among three modes. [Protocol and evidence](../../inspiration/luthier2-crash.md)

**Story** `luthier2_crash` · [Implementation at 90984fc](https://github.com/rl337/submediant/blob/90984fcb239674c2ee8976169c214e500c15ffe4/src/submediant/luthier_commands/crash_study.py) · [Replay `crash-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/crash_study.py)

## HIT07 — Hear a snare respond to a nearby tom

As a drummer, I want to verify that sympathetic buzz requires a physical path.

**Acceptance** — Compare wire response with the transfer path connected and disconnected. [Protocol and evidence](../../inspiration/luthier2-snare.md)

**Story** `luthier2_snare` · [Implementation at 90984fc](https://github.com/rl337/submediant/blob/90984fcb239674c2ee8976169c214e500c15ffe4/src/submediant/luthier_commands/snare_study.py) · [Replay `snare-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/snare_study.py)

## MOVE15 — Spot unplayable fingerings

As a guitarist, I want to tell whether fingers can reach an otherwise valid chord sequence.

**Acceptance** — Check span, occupancy and travel across all eleven schedules. [Protocol and evidence](../../inspiration/luthier2-fretting.md)

**Story** `luthier2_fretting` · [Implementation at 90984fc](https://github.com/rl337/submediant/blob/90984fcb239674c2ee8976169c214e500c15ffe4/src/submediant/luthier_commands/fretting_study.py) · [Replay `fretting-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/fretting_study.py)

## CORE04 — Separate frictional heating from torsion

As a string player, I want to measure a small slip delay after a cold start.

**Acceptance** — Resolve subframe onset at matched thermal state and vary torsion independently. [Protocol and evidence](../../inspiration/luthier2-cold.md)

**Story** `luthier2_cold` · [Implementation at 90984fc](https://github.com/rl337/submediant/blob/90984fcb239674c2ee8976169c214e500c15ffe4/src/submediant/luthier_commands/cold_study.py) · [Replay `cold-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/cold_study.py)

## CORE05 — Identify clicks hidden by a single switch time

As an instrument designer, I want to know whether a fade works at different waveform phases.

**Acceptance** — Measure absolute and relative discontinuity across the full phase grid. [Protocol and evidence](../../inspiration/luthier2-fade.md)

**Story** `luthier2_fade` · [Implementation at 90984fc](https://github.com/rl337/submediant/blob/90984fcb239674c2ee8976169c214e500c15ffe4/src/submediant/luthier_commands/fade_study.py) · [Replay `fade-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/fade_study.py)

## WIND04, P14a, P66a/b — Separate register vents from reed and taper effects

As a woodwind maker, I want to trace a suppressed resonance to the correct mechanism.

**Acceptance** — Hold path length fixed and vary vent, taper and compliance separately. [Protocol and evidence](../../inspiration/luthier2-vent.md)

**Story** `luthier2_vent` · [Implementation at 58ee04c](https://github.com/rl337/submediant/blob/58ee04c1739410725c9dede4a9901c536406e87e/src/submediant/luthier_commands/vent_study.py) · [Replay `vent-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/vent_study.py)

## WIND05, P67a/b, RE01 — Estimate the growth time of an attack

As a flutist, I want to test whether feedback explains delays beyond jet travel.

**Acceptance** — Compare fresh ramps on both edges, including silence and incorrect registers. [Protocol and evidence](../../inspiration/luthier2-jet-growth.md)

**Story** `luthier2_jet_growth` · [Implementation at 58ee04c](https://github.com/rl337/submediant/blob/58ee04c1739410725c9dede4a9901c536406e87e/src/submediant/luthier_commands/jet_growth_study.py) · [Replay `jet-growth-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/jet_growth_study.py)

## P71b, P74b, RE02 — Resolve progressive reed contact

As a woodwind maker, I want to distinguish closure shape from solver resolution.

**Acceptance** — Check contact and harmonics under refinement at two leakage levels and grazing closure. [Protocol and evidence](../../inspiration/luthier2-reed-resolution.md)

**Story** `luthier2_reed_resolution` · [Implementation at 58ee04c](https://github.com/rl337/submediant/blob/58ee04c1739410725c9dede4a9901c536406e87e/src/submediant/luthier_commands/reed_resolution_study.py) · [Replay `reed-resolution-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/reed_resolution_study.py)

## P30a/b — Hear each crossed fret once

As a guitarist, I want to preserve a continuous slide across phrase boundaries.

**Acceptance** — Compare split and unsplit travel and exclude pitch bends from fret events. [Protocol and evidence](../../inspiration/luthier2-slide.md)

**Story** `luthier2_slide` · [Implementation at 58ee04c](https://github.com/rl337/submediant/blob/58ee04c1739410725c9dede4a9901c536406e87e/src/submediant/luthier_commands/slide_study.py) · [Replay `slide-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/slide_study.py)

## P68a/b — Identify what selects the sounding pitch

As a flutist, I want to separate an imposed drive from pipe resonance.

**Acceptance** — Cross fixed noise and forced frequency with independent bore changes. [Protocol and evidence](../../inspiration/luthier2-excitation.md)

**Story** `luthier2_excitation` · [Implementation at e5f0fa7](https://github.com/rl337/submediant/blob/e5f0fa72366b534ab72f497da3f9fb2f131f18bd/src/submediant/luthier_commands/excitation_study.py) · [Replay `excitation-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/excitation_study.py)

## P69a/b — Measure jet aim independently

As a flutist, I want to separate aim from nonlinear symmetry and filter history.

**Acceptance** — Recover signed offset at known scale and vary the delay and blocker independently. [Protocol and evidence](../../inspiration/luthier2-offset.md)

**Story** `luthier2_offset` · [Implementation at e5f0fa7](https://github.com/rl337/submediant/blob/e5f0fa72366b534ab72f497da3f9fb2f131f18bd/src/submediant/luthier_commands/offset_study.py) · [Replay `offset-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/offset_study.py)

## RE04 — Use early pressure to forecast onset

As a flutist, I want to know if the improvement holds at the short edge.

**Acceptance** — Compare both edge lengths and retain per-edge regressions alongside pooled medians. [Protocol and evidence](../../inspiration/luthier2-envelope.md)

**Story** `luthier2_envelope` · [Implementation at e5f0fa7](https://github.com/rl337/submediant/blob/e5f0fa72366b534ab72f497da3f9fb2f131f18bd/src/submediant/luthier_commands/envelope_study.py) · [Replay `envelope-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/envelope_study.py)

## WIND03, P13a, P54b, XA08 — Move a slide through a pressure transient

As a brass player, I want to account for stored air and work during a reversal.

**Acceptance** — Check flow, signed power and storage at area steps and moving boundaries. [Protocol and evidence](../../inspiration/luthier2-trombone.md)

**Story** `luthier2_trombone` · [Implementation at e5f0fa7](https://github.com/rl337/submediant/blob/e5f0fa72366b534ab72f497da3f9fb2f131f18bd/src/submediant/luthier_commands/trombone_study.py) · [Replay `trombone-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/trombone_study.py)

## P63a, P64a — Find the source of pitch locking

As a brass player, I want to distinguish lip feedback from a prescribed frequency.

**Acceptance** — Compare pressure return enabled and disabled at the same imposed drive. [Protocol and evidence](../../inspiration/luthier2-locking.md)

**Story** `luthier2_locking` · [Implementation at e5f0fa7](https://github.com/rl337/submediant/blob/e5f0fa72366b534ab72f497da3f9fb2f131f18bd/src/submediant/luthier_commands/locking_study.py) · [Replay `locking-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/locking_study.py)

## MOVE09 — Control a second bass drum hit

As a drummer, I want to separate beater restraint from pedal return.

**Acceptance** — Measure second contact timing and impulse with each constraint varied independently. [Protocol and evidence](../../inspiration/luthier2-kick.md)

**Story** `luthier2_kick` · [Implementation at e5f0fa7](https://github.com/rl337/submediant/blob/e5f0fa72366b534ab72f497da3f9fb2f131f18bd/src/submediant/luthier_commands/kick_study.py) · [Replay `kick-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/kick_study.py)

## MOVE08 MOVE11 MOVE25 P45a — Damp one drum while playing another

As a drummer, I want to reserve a hand and keep pedal actions feasible.

**Acceptance** — Compare four-limb schedules with damping, pedal transfers and fixed offsets. [Protocol and evidence](../../inspiration/luthier2-coordination.md)

**Story** `luthier2_coordination` · [Implementation at 0a35645](https://github.com/rl337/submediant/blob/0a356450f95f4b936354548728c5c5dae3daf69a/src/submediant/luthier_commands/coordination_study.py) · [Replay `coordination-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/coordination_study.py)

## MOVE17 MOVE18 MOVE19 — Plan a bow change before plucking

As a string player, I want to leave enough bow length and time for both hands.

**Acceptance** — Track contact position, remaining hair and release before each pluck. [Protocol and evidence](../../inspiration/luthier2-bow-travel.md)

**Story** `luthier2_bow_travel` · [Implementation at 0a35645](https://github.com/rl337/submediant/blob/0a356450f95f4b936354548728c5c5dae3daf69a/src/submediant/luthier_commands/bow_travel_study.py) · [Replay `bow-travel-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/bow_travel_study.py)

## MOVE13 MOVE14 — Separate pick position from pick recovery

As a guitarist, I want to hear how my hand position shapes a pluck and how pick bend carries into the next string.

**Acceptance** — Check harmonic nulls at four hand positions with equal work. Separately, change the first course’s tension and compare the second impulse with pick bend retained or reset. [Protocol and evidence](../../inspiration/luthier2-strum.md)

**Story** `luthier2_strum` · [Implementation at 0a35645](https://github.com/rl337/submediant/blob/0a356450f95f4b936354548728c5c5dae3daf69a/src/submediant/luthier_commands/strum_study.py) · [Replay `strum-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/strum_study.py)

## RE05 — Predict onset on an unseen breath ramp

As a flutist, I want to avoid improvements that only fit one edge length.

**Acceptance** — Test fresh seeds and ramps against matched output timing at each edge. [Protocol and evidence](../../inspiration/luthier2-curvature.md)

**Story** `luthier2_curvature` · [Implementation at 0a35645](https://github.com/rl337/submediant/blob/0a356450f95f4b936354548728c5c5dae3daf69a/src/submediant/luthier_commands/curvature_study.py) · [Replay `curvature-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/curvature_study.py)

## RE06 — Bound the largest switch artifact offline

As an instrument designer, I want to know how much lookahead a smoother transition needs.

**Acceptance** — Retain every switch phase and report latency and the relative step bound. [Protocol and evidence](../../inspiration/luthier2-minimax.md)

**Story** `luthier2_minimax` · [Implementation at 0a35645](https://github.com/rl337/submediant/blob/0a356450f95f4b936354548728c5c5dae3daf69a/src/submediant/luthier_commands/minimax_study.py) · [Replay `minimax-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/minimax_study.py)

## MOVE04 MOVE06 MOVE07 — Check clearance along an entire stroke

As a drummer, I want to detect unintended rim or shaft contact.

**Acceptance** — Track the full path and retain repeated contacts as separate events. [Protocol and evidence](../../inspiration/luthier2-stroke.md)

**Story** `luthier2_stroke` · [Implementation at 494185c](https://github.com/rl337/submediant/blob/494185c96089573cddbd60ebe5f62a9f8ea47e1e/src/submediant/luthier_commands/stroke_study.py) · [Replay `stroke-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/stroke_study.py)

## MOVE20 MOVE21 XK06 — Coordinate hand movement with pedal release

As a pianist, I want to hear undamped strings respond without unexplained energy.

**Acceptance** — Check hand schedules, pad work and board energy before and after step refinement. [Protocol and evidence](../../inspiration/luthier2-keyboard.md)

**Story** `luthier2_keyboard` · [Implementation at 494185c](https://github.com/rl337/submediant/blob/494185c96089573cddbd60ebe5f62a9f8ea47e1e/src/submediant/luthier_commands/keyboard_study.py) · [Replay `keyboard-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/keyboard_study.py)

## MOVE23 MOVE24 P43a P43b — Coordinate fingers and breath

As a wind player, I want to distinguish a transient fingering from an interrupted attack.

**Acceptance** — Vary finger order, slide timing and pipe re-entry at fixed destination pitch. [Protocol and evidence](../../inspiration/luthier2-wind-gesture.md)

**Story** `luthier2_wind_gesture` · [Implementation at 494185c](https://github.com/rl337/submediant/blob/494185c96089573cddbd60ebe5f62a9f8ea47e1e/src/submediant/luthier_commands/wind_gesture_study.py) · [Replay `wind-gesture-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/wind_gesture_study.py)

## XA20 — Measure the lag between pressure and output crossings

As a flutist, I want to distinguish direct air noise from internal pressure.

**Acceptance** — Compare pressure and output crossing brackets at three RMS thresholds across all window phases, with and without direct hiss. [Protocol and evidence](../../inspiration/luthier2-lag.md)

**Story** `luthier2_lag` · [Implementation at 494185c](https://github.com/rl337/submediant/blob/494185c96089573cddbd60ebe5f62a9f8ea47e1e/src/submediant/luthier_commands/lag_study.py) · [Replay `lag-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/lag_study.py)

## RE07 — Allow the pressure-to-sound lag to vary

As a flutist, I want to know which short attacks remain inaccurate.

**Acceptance** — Compare new matched pairs at each edge and keep sign and size of misses. [Protocol and evidence](../../inspiration/luthier2-lag-curve.md)

**Story** `luthier2_lag_curve` · [Implementation at 494185c](https://github.com/rl337/submediant/blob/494185c96089573cddbd60ebe5f62a9f8ea47e1e/src/submediant/luthier_commands/lag_curve_study.py) · [Replay `lag-curve-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/lag_curve_study.py)

## MOVE12 MOVE26 — Recover between repeated strokes

As a drummer, I want to separate pedal contact timing from accumulating hand effort.

**Acceptance** — Check that physical contact sets the hi-hat choke time and leaves the other hat unchanged. Compare reach, lateness, rebound and impulse before and after rests with separate effort histories for each hand. [Protocol and evidence](../../inspiration/luthier2-recovery.md)

**Story** `luthier2_recovery` · [Implementation at 134cd57](https://github.com/rl337/submediant/blob/134cd57ce78d27d5b33420424c002944a0abe897/src/submediant/luthier_commands/recovery_study.py) · [Replay `recovery-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/recovery_study.py)

## MOVE16 XS05 — Join notes without repicking

As a guitarist, I want to distinguish finger release, muting and string stretch.

**Acceptance** — Compare fret events and remaining energy across finger actions and mute locations. Separately, test whether doubling displacement nearly quadruples the initial pitch shift. [Protocol and evidence](../../inspiration/luthier2-legato.md)

**Story** `luthier2_legato` · [Implementation at 134cd57](https://github.com/rl337/submediant/blob/134cd57ce78d27d5b33420424c002944a0abe897/src/submediant/luthier_commands/legato_study.py) · [Replay `legato-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/legato_study.py)

## WIND08 P58a P62a P75a — Separate a bell load from microphone placement

As a wind instrument maker, I want to tell which change affects the bore.

**Acceptance** — Compare three terminations, move the receiver separately and retain the analytic zero-reactance check. [Protocol and evidence](../../inspiration/luthier2-bell-load.md)

**Story** `luthier2_bell_load` · [Implementation at 134cd57](https://github.com/rl337/submediant/blob/134cd57ce78d27d5b33420424c002944a0abe897/src/submediant/luthier_commands/bell_load_study.py) · [Replay `bell-load-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/bell_load_study.py)

## XA21 — Explain a noisy onset

As a flutist, I want to measure how dry output and direct air noise interfere.

**Acceptance** — Recombine signed contributions and report windows misclassified by separate powers. [Protocol and evidence](../../inspiration/luthier2-residual.md)

**Story** `luthier2_residual` · [Implementation at 134cd57](https://github.com/rl337/submediant/blob/134cd57ce78d27d5b33420424c002944a0abe897/src/submediant/luthier_commands/residual_study.py) · [Replay `residual-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/residual_study.py)

## RE09 — Forecast hiss on new attacks

As a flutist, I want to know whether interference improves onset prediction.

**Acceptance** — Keep matched thresholds, the separate-power control and all fresh short-edge misses. [Protocol and evidence](../../inspiration/luthier2-hiss.md)

**Story** `luthier2_hiss` · [Implementation at 134cd57](https://github.com/rl337/submediant/blob/134cd57ce78d27d5b33420424c002944a0abe897/src/submediant/luthier_commands/hiss_study.py) · [Replay `hiss-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/hiss_study.py)

## REF09 XK04 XK05 P02c — Explain a change in piano decay

As a piano builder, I want to separate stiffness, axial motion and damper placement.

**Acceptance** — Check the five source leads and vary core diameter, longitudinal work and pad location separately. [Protocol and evidence](../../inspiration/luthier2-piano-evidence.md)

**Story** `luthier2_piano_scale` · [Implementation at af8e8c6](https://github.com/rl337/submediant/blob/af8e8c60dec8a060c51c12b66af1a7397b12ba1a/src/submediant/luthier_commands/piano_scale_study.py) · [Replay `piano-scale-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/piano_scale_study.py)

## MOVE22 XK12 P38a — Play several mallets without impossible hand motion

As a percussionist, I want to separate grip limits from the bar’s response.

**Acceptance** — Check span and travel, then vary lateral impact and sensor position at known nodes. [Protocol and evidence](../../inspiration/luthier2-grip.md)

**Story** `luthier2_grip` · [Implementation at af8e8c6](https://github.com/rl337/submediant/blob/af8e8c60dec8a060c51c12b66af1a7397b12ba1a/src/submediant/luthier_commands/grip_study.py) · [Replay `grip-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/grip_study.py)

## XS06 XS07 XS10 — Explain why a partial disappears

As a string player, I want to distinguish pickup cancellation from lost energy.

**Acceptance** — Hold launch work fixed and compare mechanical motion with signed receiver output. [Protocol and evidence](../../inspiration/luthier2-polarization.md)

**Story** `luthier2_polarization` · [Implementation at af8e8c6](https://github.com/rl337/submediant/blob/af8e8c60dec8a060c51c12b66af1a7397b12ba1a/src/submediant/luthier_commands/polarization_study.py) · [Replay `polarization-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/polarization_study.py)

## XA22 — Forecast a clean onset before adding hiss

As a flutist, I want to check both jet aims independently.

**Acceptance** — Compare pressure and lag predictions against direct output and retain the displaced-aim failure. [Protocol and evidence](../../inspiration/luthier2-dry-onset.md)

**Story** `luthier2_dry_onset` · [Implementation at af8e8c6](https://github.com/rl337/submediant/blob/af8e8c60dec8a060c51c12b66af1a7397b12ba1a/src/submediant/luthier_commands/dry_onset_study.py) · [Replay `dry-onset-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/dry_onset_study.py)

## RE12 — Avoid fitting the noise seed

As a flutist, I want to see whether balanced offsets improve timing.

**Acceptance** — Fit offsets on training seeds and compare both aims on disjoint attacks. [Protocol and evidence](../../inspiration/luthier2-dry-onset.md)

**Story** `luthier2_seed_clock` · [Implementation at af8e8c6](https://github.com/rl337/submediant/blob/af8e8c60dec8a060c51c12b66af1a7397b12ba1a/src/submediant/luthier_commands/seed_clock_study.py) · [Replay `seed-clock-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/seed_clock_study.py)

## RE13 — Check whether an onset result repeats

As a flutist, I want to avoid relying on one set of attacks.

**Acceptance** — Repeat with new seeds and ramps and report fresh and pooled gates separately. [Protocol and evidence](../../inspiration/luthier2-dry-onset.md)

**Story** `luthier2_dry_replication` · [Implementation at af8e8c6](https://github.com/rl337/submediant/blob/af8e8c60dec8a060c51c12b66af1a7397b12ba1a/src/submediant/luthier_commands/dry_replication_study.py) · [Replay `dry-replication-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/dry_replication_study.py)

## REF13 and REF15 — Establish the identity of a reference

As a researcher, I want to tell an exact recapture from a replacement.

**Acceptance** — Verify archive members, preparation and hashes. Record generated piano table differences separately. [Protocol and evidence](../../inspiration/luthier2-archive.md)

**Story** `luthier2_reference_audit` · [Implementation at 97972f5](https://github.com/rl337/submediant/blob/97972f5d18e5a7bf96182a05f21022011de1e838/src/submediant/luthier_commands/reference_audit.py) · [Replay `reference-audit` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/reference_audit.py)

## XA23 — Observe turbulence before onset

As a flutist, I want to avoid leaking the answer into a timing forecast.

**Acceptance** — Check a fixed six-millisecond prefix against direct integration and shuffled seeds. [Protocol and evidence](../../inspiration/luthier2-turbulence.md)

**Story** `luthier2_turbulence` · [Implementation at 97972f5](https://github.com/rl337/submediant/blob/97972f5d18e5a7bf96182a05f21022011de1e838/src/submediant/luthier_commands/turbulence_study.py) · [Replay `turbulence-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/turbulence_study.py)

## XS01 XK30 CORE12 RE16 RE17 — Trust an exported instrument

As an instrument designer, I want to hear the intended physical edit after loading it again.

**Acceptance** — Check fresh state, two block sizes, completion, numerical error and exact PCM separately. [Protocol and evidence](../../inspiration/luthier2-playback-coverage.md)

**Story** `luthier2_playback_coverage` · [Implementation at 97972f5](https://github.com/rl337/submediant/blob/97972f5d18e5a7bf96182a05f21022011de1e838/src/submediant/luthier_commands/playback_coverage_study.py) · [Replay `playback-coverage-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/playback_coverage_study.py)

## REF14 REF16 — Test a correction away from its calibration note

As an instrument designer, I want to know whether a close match survives a different playing control.

**Acceptance** — Reproduce four anchors first. Score all fourteen unseen pitch, velocity, course and speed controls separately. [Protocol and evidence](../../inspiration/luthier2-holdouts.md)

**Story** `luthier2_reference_holdout` · [Implementation at f83f0a8](https://github.com/rl337/submediant/blob/f83f0a84bfe3eb5dda21a3049aeca7760b359f90/src/submediant/luthier_commands/reference_holdout.py) · [Replay `reference-holdout` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/reference_holdout.py)

## RE14 RE15 — Predict onset from early air motion

As a flutist, I want to tell whether the actual noise history adds useful information.

**Acceptance** — Compare strength and contour against unchanged, interpolated and shuffled predictions at both aims. [Protocol and evidence](../../inspiration/luthier2-jet-forecast.md)

**Story** `luthier2_jet_forecast` · [Implementation at f83f0a8](https://github.com/rl337/submediant/blob/f83f0a84bfe3eb5dda21a3049aeca7760b359f90/src/submediant/luthier_commands/jet_forecast_study.py) · [Replay `jet-forecast-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/jet_forecast_study.py)

## CORE08 CORE09 — Preview a construction edit quickly

As an instrument designer, I want to hear the difference a detailed render predicts.

**Acceptance** — Time fresh guitar and cello sessions and score both the full signal and the edit vector. [Protocol and evidence](../../inspiration/luthier2-playback-budget.md)

**Story** `luthier2_playback_budget` · [Implementation at f83f0a8](https://github.com/rl337/submediant/blob/f83f0a84bfe3eb5dda21a3049aeca7760b359f90/src/submediant/luthier_commands/playback_budget_study.py) · [Replay `playback-budget-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/playback_budget_study.py)

## P74a P75b P84a — Separate reed motion from bore geometry

As a double-reed maker, I want to tell blade compliance from missing volume and static pressure recovery.

**Acceptance** — Check upper resonances, signed flow and total pressure across tap locations with independent synthetic controls. [Protocol and evidence](../../inspiration/luthier2-reed-geometry.md)

**Story** `luthier2_reed_geometry` · [Implementation at f83f0a8](https://github.com/rl337/submediant/blob/f83f0a84bfe3eb5dda21a3049aeca7760b359f90/src/submediant/luthier_commands/reed_geometry_study.py) · [Replay `reed-geometry-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/reed_geometry_study.py)

## REF20 IR06 NF56 NF62 — Check each reference at its physical observation point

As an acoustics researcher, I want to separate observation error from instrument mechanics.

**Acceptance** — Check three bridge traces, doublet residues, nine reflections and stationary gain against their independent limits. [Protocol and evidence](../../inspiration/luthier2-reference-controls.md)

**Story** `luthier2_reference_control` · [Implementation at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/reference_control_study.py) · [Replay `reference-control-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/reference_control_study.py)

## RE21 RE22 — Remove note-specific peaks from a correction

As an instrument designer, I want to know whether smoothing helps on fresh keys and courses.

**Acceptance** — Require at least 15% less shape error than dry and no regression against the original filter on every control. [Protocol and evidence](../../inspiration/luthier2-smooth-transfer.md)

**Story** `luthier2_smooth_transfer` · [Implementation at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/smooth_transfer_study.py) · [Replay `smooth-transfer-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/smooth_transfer_study.py)

## RE20 CORE10 CORE11 — See edits hidden by sample rounding

As an instrument designer, I want to distinguish a mechanical error from quantization and slow playback.

**Acceptance** — Trace floating bridge and output changes, sweep bit depth, time each family and replay decoded equipment. [Protocol and evidence](../../inspiration/luthier2-playback-fidelity.md)

**Story** `luthier2_playback_fidelity` · [Implementation at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/playback_fidelity_study.py) · [Replay `playback-fidelity-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/playback_fidelity_study.py)

## P78a P79a P82a — Validate a wound string design

As a piano builder, I want to spot inconsistent units and account for winding placement.

**Acceptance** — Check mass and tension, withhold scale-break keys and measure both joins and bridge force at fixed pitch. [Protocol and evidence](../../inspiration/luthier2-piano-wire.md)

**Story** `luthier2_piano_wire` · [Implementation at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/piano_wire_study.py) · [Replay `piano-wire-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/piano_wire_study.py)

## XA24 XA02 XA03 — Separate flute tuning from articulation

As a flutist, I want to tell aperture changes from jet offset and cavity loading.

**Acceptance** — Verify prefix phase, recover the foot correction, detect duplicate correction and compare signed even harmonics. [Protocol and evidence](../../inspiration/luthier2-flute-boundary.md)

**Story** `luthier2_flute_boundary` · [Implementation at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/flute_boundary_study.py) · [Replay `flute-boundary-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/flute_boundary_study.py)

## RE18 RE19 — Use jet phase to forecast an attack

As a flutist, I want to know whether early motion beats a simpler timing estimate.

**Acceptance** — Preserve fresh and pooled thresholds at both aims, shuffled controls and the incumbent forecast. [Protocol and evidence](../../inspiration/luthier2-jet-phase.md)

**Story** `luthier2_jet_phase` · [Implementation at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/jet_phase_study.py) · [Replay `jet-phase-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/jet_phase_study.py)

## RE08 — Check energy at a finer clock

As a pianist, I want to tell a time-step artifact from a pedal effect.

**Acceptance** — Start from the original paired report. Keep pedal timing and every energy limit fixed while subdividing each step. [Protocol and evidence](../../inspiration/luthier2-keyboard.md#replay)

**Story** `luthier2_keyboard_study_refine` · [Implementation at 494185c](https://github.com/rl337/submediant/blob/494185c96089573cddbd60ebe5f62a9f8ea47e1e/src/submediant/luthier_commands/keyboard_study.py) · [Replay `keyboard-study --refine` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/keyboard_study.py)

## RE10 — Resolve a near-zero load

As a brass maker, I want to avoid a verdict decided by roundoff.

**Acceptance** — Carry the original paired report forward. Check the analytical zero-reactance limit against the numerical floor. [Protocol and evidence](../../inspiration/luthier2-bell-load.md#replay)

**Story** `luthier2_bell_load_study_refine` · [Implementation at 134cd57](https://github.com/rl337/submediant/blob/134cd57ce78d27d5b33420424c002944a0abe897/src/submediant/luthier_commands/bell_load_study.py) · [Replay `bell-load-study --refine` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/bell_load_study.py)

## REF12 — Qualify an older comparison

As a researcher, I want to know when an apparent holdout has been seen before.

**Acceptance** — Verify source hashes and original splits. Rescore cello windows, pair drum microphones, check violin errata and trace bar reuse. [Protocol and evidence](../../inspiration/luthier2-legacy-evidence.md)

**Story** `luthier2_legacy_evidence` · [Implementation at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/scripts/luthier2_legacy_evidence.py) · [Replay `scripts/luthier2_legacy_evidence.py` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/scripts/luthier2_legacy_evidence.py)

## Exploratory mechanics — Find mechanical effects worth testing

As an instrument designer, I want to trace a physical change before declaring a decision rule.

**Acceptance** — Check reciprocity, preview error, pickup location, hammer rate, seeded loss and time-domain energy. Label these six checks exploratory. [Protocol and evidence](../../inspiration/luthier2-experiments.md#reproduction-and-observed-results)

**Story** `luthier2_probe` · [Implementation at efa5716](https://github.com/rl337/submediant/blob/efa57165f5cc068562324bd8be572eebd25aa479/scripts/luthier2_probe.py) · [Replay `scripts/luthier2_probe.py` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/scripts/luthier2_probe.py)
