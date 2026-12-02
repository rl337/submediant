# Six production-video briefs and scratch/release presentation

Date: 2026-11-30. Status: reviewed-design input to V2/V3, not implemented video
composition. Normative decisions live in [RPF-03/04/11/12](../requirements/rendering-profiles.md).
The [eight concrete stories](../requirements/stories/production-video-purposes.md)
cover six production types plus promotion and output-size behavior.

## Independent choices

Use six named presets built from objective, authored musical participant inventory,
scratch/release render mode and injected output configuration. Keep those concerns
separate: a four-player environment study can reuse the same comparison policy as
a trio. Do not build six separate audio pipelines or infer rendering behavior from
DSP-node counts. One drum kit remains one musical participant despite several
emitters, internal components and microphones. Solo does not imply a padded booth.
The earlier four-purpose grouping is superseded as the preset vocabulary.

The term **production mode** means **release render mode** here. It is separate
from the six-or-more large-production preset. A solo may be rendered for release,
and a large production may receive a fast scratch preview. Mode selection does not
select a new audio quality, master, room, reference gain or soundtrack branch.

## What each video should help the viewer do

1. **Single-instrument experiment:** judge whether the instrument behaves and sounds
   as expected. Give the studied technique/settings, internals and selected waveform,
   envelope, decay or spectrum the main space. A supplied reference gets a clearly
   identified comparison view and audition schedule; no reference is required.
2. **Solo performance:** listen to and assess the playing. Give the instrument and
   musical activity priority, with capture/output context and useful level evidence.
   Record whether the result is a publishable solo or a contribution for a later
   mix; the latter does not require mastering into a finished single.
3. **Duet/trio performance:** understand interaction and balance. Keep the small
   ensemble identifiable together, show shared musical timing and use focused
   instrument/capture/mix views where informative.
4. **Duet/trio environment/mastering experiment:** hear and understand the changed
   conditions. Use an unchanged retained emission for room comparisons or unchanged
   pre-master mix for mastering comparisons. Highlight the actual room/material/
   capture or processing changes, A/B branch and appropriate measured differences.
5. **Quartet/quintet release:** follow the arrangement and each participant's role.
   Prefer a performance-led principal view and authored focus changes, with readable
   instrument/room/engineering detail scheduled around that presentation.
6. **Six-or-more release:** understand the larger production without losing musical
   coherence. Use stable groups/regions and a focus schedule. Expanded instruments,
   physical capture and engineering may receive dedicated intervals or spherical
   regions; their density does not authorize shrinking below readable minimums.

Scratch emphasizes diagnostics that answer each brief's question. Release retains
that purpose while covering every applicable production-view mode: instrument
internals, musical performance, physical environment, recording/capture, used mixing,
used mastering, final listening/analysis and editorial context. These modes have
small coverage predicates in RPF-11. An honest overview or declared abstraction
may communicate a mode; a heading with the mode's name cannot.

Unused mastering/mixing is inapplicable with a reason. A relevant room with missing
geometry, missing samples or an unimplemented painter is unavailable, not
inapplicable. Coverage records separate applicability, visual abstraction, data
capability and actual scheduled exposure. Every participant and processing lineage
remains accounted for; every widget or internal trace need not be shown.

## Scratch is a rendering-cost policy

Use simple vector equipment, selected numeric/meter diagnostics, cached analysis,
lower visual update cadence and declared excerpts. Measure actual intervals for
peak/RMS; do not substitute sparse snapshots for interval maxima. Reference and
optimization metrics keep their qualified precision even when their display updates
less often. Record acquisition/retention, analysis preparation and rendering/encoding
cost separately. Scratch may show more useful diagnostics while doing less total
visual work. No universal speed ratio, frame rate or update interval is fixed yet.

If later release is intended, acquire its bounded observation union before the
corresponding normal audio stages run. An initially cheap scratch layout does not
choose the retained data. A scratch-only acquisition may be smaller, but records
that limitation; promotion checks capabilities and cannot silently rerun audio.
The detailed [V2 observation plan](production-observation-plan.md) maps the stories
to those acquisition and reader obligations.

## Video size changes composition

480p prototypes should favor one readable principal view with scheduled detail.
1080p can pair a principal view with useful context;4K can support more concurrent
regions if their actual content fits.360uses discoverable sectors and ordinary
perspective viewports, not the whole equirectangular frame as a readability oracle.
These are strategies to qualify, not a resolution assigned to each production type.

A complete release includes required coverage **inside that video**, through readable
intervals/regions and explicit abstraction. Companion exports may supplement it.
If duration/space is insufficient, author a different plan or label a preview
partial; do not quietly omit a required mode or call an illegible video complete.
Layout planning does not invent extra music or alter the audio timeline to make
room for pictures. Authored excerpts/delivery scheduling remain explicit.

## Delivery order

V2 establishes story-derived acquisition plans, stage observations and capability
checks. V3 then implements these six purpose presets, scratch/release composition,
mode coverage predicates and schedules. V4/V5 extend visual fidelity and spherical
capacity; V6 qualifies orientation-aware spatial delivery. Existing V1 SVG evidence
and legacy exports keep their current scope.
