# Player technique and movement

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

A drummer can reach a ride and a floor tom separately but have too little time to move one stick between them. An alternate sticking may meet both deadlines. Even when both stickings work, their rebound and available preparation height can change the second impact. Luthier should investigate **which contacts are possible, when they happen and what they do to the instrument** as separate questions.

This is a research proposal at `1aeb242`. Track work in the [investigation plan](luthier2-plan.md#player-technique). The [limb assignment](luthier2-limb.md) and [reach](luthier2-reach.md) studies passed under declared synthetic limits. Human performance claims need synchronized observations and held-out players.

## Current boundaries

| Path | What the code already knows | What remains unknown |
|---|---|---|
| [Percussion events](../../src/submediant/percussion_events.py#L23-L61) and [profiles](../../src/submediant/percussion_models.py#L117-L182) | Frame, piece, strength, articulation, cymbal zone, persistent hat position and finite choke. | Limb, stick motion, pedal trajectory, grip and the time occupied by recovery. A ringing instrument can outlast the hand contact. |
| [Strum expansion](../../src/submediant/performance_model.py#L87-L109) and [Cedar](../../src/submediant/cedar_native.py#L95-L116) | String order, spread, common strength and some continuous slide state. | The pick can bend on the first string and reach the next one still deflected. Finger identity and travel cannot be recovered uniquely from pitch. |
| [Bowed performer](../../src/submediant/bowed_performance.py#L158-L250) and [ribbon playback](../../src/submediant/luthier_equipment.py#L155-L183) | Stroke direction, gesture membership, string constraints and load distribution. | Adjacent strings can share a stroke while the left hand cannot reach the stops. Different note strengths need a common bow trajectory. |
| [Piano action](../../src/submediant/piano_action.py#L18-L30) and [mallet score](../../src/submediant/mallet_performance.py#L60-L71) | Binary pedal events and a limit of two simultaneous mallet attacks on distinct bars. | Key return, finger substitution, pedal transfer, mallet span and actual hand paths. Preserve the [current mallet limits](../requirements/mallet-performance.md#mal-03-strike-clock-and-scopes). |
| [Proposed winds](luthier2-review-air.md#first-comparisons-for-brass-and-woodwinds) | The research plan separates player and bore. | A final fingering leaves out intermediate holes, key linkage, valve overlap and timing relative to breath. |

## Trace a player through a phrase

1. **Preserve the score.** Keep event IDs, authored frames, voice, duration, expression and explicit assignments immutable. Report the requested gesture separately from the predicted contact. Respect [performance interpretation](../requirements/performance-interpretation.md#pfi-02-musical-preservation). The first study only reports diagnostics. No automatic retiming, dropped hits, revoicing or random jitter.
2. **Describe the player and layout.** Use a player-local frame in metres with explicit origin and axes. Store target surfaces, normals, pedal pivots and lever travel separately from display coordinates and microphone positions. Declare handedness, available limbs, seated posture, reach, implement dimensions and grip. Compare mirrored, open-handed and adapted setups without assuming one standard body or technique. Label each parameter measured, authored or unknown.
3. **Plan over time.** Record preparation, motion, contact, hold, release and recovery intervals. Track the hand, tip and fingertip separately, and the footboard, linkage and beater separately. A bounced double can have one command and two impacts. A rimshot can touch two surfaces with one stick. A single bow can drive two strings. Count occupied effectors and constrained contacts independently.
4. **Drive the contact.** Supply location, orientation, relative normal and tangential velocity, force or compliant deflection and release to the instrument. Keep the resulting sound and the reaction on the player as separate observations. A technique label can select a policy, but identical contact trajectories and instrument state should yield identical dry motion. Check that adding a trajectory does not apply strike velocity twice.
5. **Measure the result.** Log authored and realized times in frames, signed error in milliseconds, travel in metres, angles in radians, impulse in N·s and work in joules. Report conflicts, alternative allocations and unknowns with their limiting assumptions. Compare onset, modal energy and decay before room effects. Measure systematic hand–foot offsets and their covariance over repetitions rather than assigning independent timing noise.

Use native immutable descriptions and inject the assignment policy, trajectory solver, contact model and observer through owning configuration and constructors. Give each player independent state across a phrase and reset it between trials. Match absolute frames across render block sizes. Existing [percussion ordering](../requirements/equipment-performance.md#eqp-18-articulated-procedural-percussion) and explicit source performances remain unchanged when the study is disabled.

## First drum experiment

**MOVE01 hypothesis.** A planner that considers occupied limbs and recovery intervals can identify otherwise valid event sequences that cannot be performed under a declared kit setup. It should preserve feasible alternatives that a greedy sticking rule misses.

**Measurement first.** In Luthier record the event-only verdict, explicit limb constraints, all proposed assignments, occupied intervals and first conflict. Build an independent exhaustive enumerator for small fixtures. Freeze the current event validation and ordering before adding the planner. Existing playback has no limb verdict. Record that as unavailable. Use the enumerator for absolute agreement, and a separately frozen greedy choice for a comparison of assignment quality.

| Synthetic fixture | Expected under the stated setup |
|---|---|
| Two hands with one stick each, right foot on kick, left foot on hat. Snare, ride, kick and hat closure coincide. | Feasible from prepared positions. No extra hand is required for pedal closure. |
| Add a simultaneous independent tom strike with no shared contact or second player. | Infeasible for two sticks. Permit a second prepared player and the conflict disappears. |
| Left hand holds a crash choke while ride and snare need separate sticks simultaneously. | Infeasible during the hold. After release and transfer the left hand can take the snare. Unrelated rings continue. |
| Left hand can strike only the snare. Right can strike either snare or ride. Snare precedes ride by less than one hand’s required transfer time. | Assign left then right. A greedy right-first choice fails. |
| Left foot holds the hat shut while a second kick pedal requires that foot elsewhere. | Conflict with independent pedals. Recheck with an explicit locking clutch and the declared transfer interval. |

**MOVE02 boundary control.** For an idealized tip moving at most 3 m/s over 0.30 m after 20 ms of recovery, the earliest arrival is 120 ms or 2,880 frames at 24 kHz. Use a straight path, no acceleration bound and no obstacles. At 2,879 frames the same hand fails. At 2,880 and 2,881 it passes. A prepared alternate hand can arrive earlier. These numbers test arithmetic and units only. Add acceleration, obstacles and rebound in separate trials.

**Decision.** Require exact agreement with the enumerator on every declared small case, no missed explicit assignments, no event mutation and identical answers under equivalent block partitions. An incomplete layout yields unknown. Reject a planner that silently repairs a conflict. Validate prediction on independently labeled performances before generalizing beyond the fixture.

## Foot technique and calibration

The [archived foot-chick study](drum-synthesis-study/cymbal_v2/PEDAL-CHICK.md) reports a held-out distance change from 5.98 to 4.34 against a closed-stick surrogate. Its E90, the time to accumulate 90% of event energy, remained 83 ms against 47–50 ms for the stronger examples. This motivates MOVE10. Those examples do not identify pedal force.

First compare gain-only and speed-dependent attacks at fixed closing displacement. Then vary post-contact pressure at matched impact speed. Measure collision impulse, gap, E90 and high-band decay. Freeze the current comparator and reserve fresh held-out cases before fitting. A rapid reopening can produce a splash. An explicitly silent position change stays silent. Keep foot-only impacts distinct from a stick strike landing on a moving hat.

For empirical work synchronize authorized motion or sensor traces with identified impacts. Record calibration, clock offsets, sampling uncertainty, player, layout, implement and trial IDs. Fit on some players and layouts, hold out entire others, and report per-limb timing and missed events alongside sound metrics. Audio alone does not identify which limb played. Retain competing explanations when observations cannot disambiguate them.

## Repeated performance

For a repeated passage, compare an independently reset player with a player carrying grip, posture and recovery between events. Keep IDs and seeds fixed across treatments because [percussion preparation](../../src/submediant/percussion_acoustics.py#L101-L123) depends on event identity. Preserve authored ghost and accent directions. Measure whether the previous movement predicts the next timing error or strike strength after controlling for the written accent. Test on unseen repetitions. A trend over time could reflect intentional phrasing, practice or fatigue. Include rests and counterbalance trial order before attributing a cause.

## Technique comparisons

Each row defines a question for [LUT-10](../requirements/luthier.md#lut-10--luthier2-experiments). Freeze individual thresholds and controls before measuring. Split multi-factor rows into separate paired tests and keep failed cases.

| Rank | Technique | Controlled change | Observation |
|---|---|---|---|
| 1 | Four-limb assignment | Assign simultaneous hand and foot actions on a declared kit. | Compare event-only and explicit assignments against exhaustive short cases. Count false conflicts, missed conflicts and unassigned events. |
| 2 | Reach and recovery | Move a tom while keeping the strike sequence fixed. | Compare repeated and alternating hands. Measure travel margin, missed deadlines and required tip speed. Mirroring kit and player together should mirror results. |
| 3 | Sticking and preparation | Compare greedy sticking with planning through the next accent. | Freeze the first feasible contact. Measure later conflicts and available preparation height for singles, doubles and paradiddles. Compare against exhaustive assignments. |
| 4 | Stick path and posture | Compare crossed and open-handed approaches to the same hat and snare. | Track shaft clearance, wrist travel and torso rotation. Sweep stand height. Crossing in a top view alone cannot establish collision. |
| 5 | Grip and rebound | Repeat a stroke with a free or checked rebound. | Match first tip velocity, angle and location. Measure rebound height, returned impulse, earliest second contact and second-hit strength. |
| 6 | Impact geometry | Move the tip from center toward rim and then change stick angle separately. | Hold normal speed fixed. Track modal weights and timing between head and rim contact. Distinguish a rimshot from two independent sticks. |
| 7 | Rolls and flams | Separate independent grace strokes from rebounds and buzz rolls. | Compare hand commands with actual contacts. Recover inter-impact spacing, impulse decay and overlap without adding new authored attacks. |
| 8 | Hand damping | Reserve a hand for a choke or a held finger on a drum head. | Vary touch location and dwell. Measure partial decay and time until that hand can play again. Compare to a timed choke with no physical occupancy. |
| 9 | Kick technique | Compare heel-up and heel-down trajectories, then buried and released beaters. | Hold first beater speed fixed. Measure pedal return, second-strike latency, residual head motion and contact duration. Change one factor per run. |
| 10 | Hat foot | Separate silent closure, foot chick and rapid-release splash. | Cross closing speed with hold pressure, then vary reopening delay. Measure gap, collision impulse, decay and residual ringing. Preserve silent position commands. |
| 11 | Shared feet | Check double kick, hat pressure and pedal transfers. | Compare separate pedals with a declared linked or heel-toe mechanism. Measure overlap and transfer time. A foot holding the hat cannot instantly operate a distant pedal. |
| 12 | Hand and foot timing | Sweep the stick strike through pedal closure and reopening. | Compare one frame before, at and after contact. Track state selected, ringing cut short and onset order. Preserve events on the other hat. |
| 13 | Picking hand | Move the pick along the string between attacks. | Compare a saddle-fixed hand, a neck-following hand and a measured trajectory at equal work. Track moving harmonic nulls before the pickup. Extend STR01. |
| 14 | Strum motion | Carry one compliant pick across multiple courses. | Compare independent plucks at the same onsets. Perturb first-course tension and measure the next impulse. Include skipped strings, upstrokes and reentrant tuning. |
| 15 | Fretting hand | Compare held fingers, substitution, shifts and barre reach. | Hold pitches and gates fixed. Measure occupied fingers, span, pressure and release overlap. Preserve explicit string choices and test alternate positions. |
| 16 | Legato and muting | Separate slide, bend, hammer-on, pull-off and palm mute. | At matched pitch endpoints compare longitudinal travel, fret contacts, fresh attack count and remaining string energy. Vary mute position independently. |
| 17 | Bow travel | Budget finite hair length through slurs and reversals. | Integrate signed speed from the stated starting point. Compare frog, middle and tip at matched pressure. Flag an exhausted bow and distinguish a reversal from an amplitude dip. |
| 18 | Bow coordination | Coordinate both hands during string crossings and double stops. | Use one bow trajectory with unequal note strengths. Check crossing angle, shared load, available left-hand fingering and time between finger landing and bow contact. |
| 19 | Bouncing and plucking | Compare off-string bounce and a switch from arco to pizzicato. | Vary lift height and hand transfer delay independently. Measure contact duty and surviving string state against a reset at four phases. |
| 20 | Keyboard hand | Plan finger substitution, span, key travel and repeated notes. | Compare pressed and struck approaches at matched hammer speed. Measure key-bottom time, action reset and attainable restrike under partial return. |
| 21 | Keyboard feet | Track sustain, sostenuto and soft-pedal travel against key release. | Vary pedal depth and speed separately. Sweep capture boundaries by one frame, then measure damper work and repedaling. Track which foot remains available. |
| 22 | Mallet grip | Test two-mallet travel and four-mallet span changes in a separate study. | Compare alternating hands, same-hand leaps and changing inner intervals. Measure reachable bar positions, shaft collisions, stroke recovery and damping by a free mallet. |
| 23 | Wind fingers | Stagger hole or valve movements at constant breath. | Hold final fingering fixed. Measure intermediate leaks, pitch transients and register errors. Compare pad travel with an instantaneous change and vary finger order. |
| 24 | Brass and breath | Coordinate slide or valve travel with tongue and lip timing. | At matched destination pitch measure arrival, unintended intermediate locks and onset delay. Compare continuous breath with interrupted breath during travel. |
| 25 | Coordination | Change the sticking while both pedal tasks stay fixed. | Compare timing differences between limbs, missed strokes and joint error distributions on held-out repetitions. Preserve intentional offsets in the score. |
| 26 | Effort and recovery | Repeat matched movement patterns before and after a rest. | Compare movement range, rebound height, timing and strength drift by limb against a reset control. Hold tempo and dynamics fixed and vary rest duration independently. |
| 27 | [Jamaican Jonkonnu](luthier2-sources.md#jamaican-jonkonnu) | Document support, instrument orientation and hand occupancy before modeling travel. | Compare matched strikes at rest and in motion with the same mounting. Hold out a performance and quantify damping separately from force. |
| 28 | [Jamaican Jonkonnu](luthier2-sources.md#jamaican-jonkonnu) | Follow musicians and dancers in one documented group. | Time visible cues against attacks. Compare pulse alone with pulse plus cues, then shuffle cues within the same walking tempo. Report by community. |
