# Pale Blue Dot instrument palettes

Working composition notes for choosing a minimal instrument roster chapter by
chapter. These notes do not define Submediant engine requirements or establish
instrument readiness. The game production brief is in the sibling Pale Blue Dot
repository at `docs/design/music.md`.

## Shared musical identity

An expressive chiptune voice introduced in the pod accompanies the player across
the changing chapter palettes. Simple waveforms have performed phrasing,
articulation and timbral expression. A recurring rhythmic chord figure can carry
the identity as well as a melody; it can sit quietly within larger ensembles.

## Chapter 1: escape pod — agreed palette

- Expressive square-wave synth: recurring lead and rhythmic chord figures.
- Soft synth pad and bass: sparse, cold background that gradually warms.
- Marimba: human, playful colour as the pod comes to life.
- Quiet electronic percussion: restrained pulse as power returns.

The synth roles may be different sounds from one playable instrument; this is a
musical roster, not a decision about implementation boundaries. Basic oscillators
already exist, but the readiness of a reusable expressive synth remains to be
assessed. Marimba equipment is already implemented.

## MCV Lantern — agreed palette

- Expressive square-wave synth: travelling motif voice and soft drone.
- Cello: low, uneasy sustained lines.
- Flute: breathy, isolated exploration phrases.
- French horn: spacious arrival calls and warmer military phrases.
- Trumpet: confident figures for military encounters.
- Snare drum: restrained marching rhythms, building during conflict.

The proposed musical arc draws on the mystery of Goldsmith's Alien and the
military urgency of Horner's Aliens: arrival foregrounds synth, cello and flute;
military encounters bring brass and snare forward. Marine NPCs were discussed as
a possible story trigger, not established game content. Exact arrangements and
scene transitions remain open.

Flute, French horn and trumpet are development candidates. The existing cello,
snare and oscillators provide starting points; articulation and expressive synth
readiness still need assessment. The user accepts this roster with compromises
where needed; this does not commit to full acoustic fidelity.

## Hardpan — agreed palette

- Expressive square-wave synth: continuing musical thread.
- Acoustic guitar: fingerpicked exploration and rhythmic strumming.
- Fiddle: principal melodic voice with an Old West frontier feel.
- Bass guitar: warm foundation.
- Drum kit with brushes: relaxed shuffle, stronger during conflict.
- Flute: reused from Lantern for a whistle-like colour.

Fiddle is the principal new instrument candidate. Guitar, bass and drums have
existing foundations; acoustic voicing and brush articulation need assessment.
Banjo and dobro remain optional future colours, outside the agreed minimal set.

## ISV Concordance — agreed palette

- Expressive square-wave synth: continuing musical thread.
- Violin, viola and cello ensemble: broad, moving orchestral foundation.
- French horns and trumpets: leading voices for wonder and optimism.
- Trombones: depth and power beneath the upper brass.
- Flute: lighter, curious phrases.
- Harp: gentle arpeggios.
- Timpani: weight and momentum during conflicts.

The user requested a brass-heavy full-orchestra character. Horn and trumpet
carry over from Lantern; violin builds on Hardpan's fiddle role. Viola,
trombone, harp and timpani are additional development candidates. Ensemble
playing, swells and articulations need assessment across strings and brass;
existing solo instruments do not establish section readiness. Slightly unstable
arrival strings and harp settling as the ship recovers remain an arrangement
idea from the production brief.

## Tethys Ring — agreed palette

- Expressive square-wave synth: continuing voice.
- Synth pads and bass: weightless atmosphere, then a low pulse in the rotating ring.
- Cello: restrained human warmth.
- Metal percussion: people striking metal surfaces, tied to the station's machinery.
- Hand drums: market life and warmth.
- Kalimba: small, intimate melodic voice.

Leave bass out in the zero-gravity hub and introduce it with gravity in the
rotating ring. Metal percussion, hand drums and kalimba are development
candidates. Existing synth, cello and mallet work provides starting points,
without establishing readiness for these new sounds.

## Drezka Waystation — agreed palette

- Expressive square-wave synth: travelling voice, trading phrases with clarinet.
- French horns, trumpets and trombones: swagger and heroic phrases.
- Orchestral strings: movement and wide desert vistas.
- Clarinet: nimble, cheeky lead for the market band.
- Accordion: wheezing frontier-band chords.
- Hand drums and junk-metal percussion: reused from Tethys.
- Snare drum: officialdom and chase scenes.

The port uses an eccentric, swinging small-band arrangement with cantina energy;
the desert opens into strings and brass. These are separate arrangements within
one palette, not a requirement to play every instrument simultaneously. Clarinet
and accordion are the new instrument candidates. The musical material remains
original.

## Bulwark — agreed palette

- Expressive square-wave synth: quieter, exposed travelling voice.
- Solo cello and supporting strings: grief, endurance and warmth.
- Large and medium taiko-style drums: rhythmic foundation and answering patterns.
- Snare drum: military discipline.
- French horn, trombone and occasional solo trumpet: weight, resolve and distant calls.
- Piano: faded ballroom waltz aboard the civilian liner.

Taiko playing includes head, shell and rim strikes, centre and off-centre head
hits, soft strokes, accents and rolls. The large and medium drums are distinct
from timpani: deep membrane resonance and woody impacts rather than a clearly
tuned orchestral sustain. Taiko-style drums and piano are new development
candidates; tom models may provide a starting point, subject to assessment.
Percussion and solo cello are central to this chapter's balance.

## Saffra — agreed palette, voice conditional

- Expressive square-wave synth: small, solitary voice against the landscape.
- Deep synth drone: scale and sustained atmosphere.
- Wordless solo voice and choir: candidate melodic identity, subject to a listening trial.
- Frame drum: fingertip patterns, deeper palm strikes and rolls.
- Cello and strings: sustained, rough-edged textures.
- Hammered dulcimer-like instrument: sparse, bright ornament.

Test whether a Submediant-generated voice can sound convincingly human. If it
cannot, use an expressive synth drone for that role. No live singer has been
selected or assumed. Voice, frame drum and hammered dulcimer are development
candidates; voice remains optional until the trial establishes its usefulness.

## Instrument development inventory through Saffra

This inventory supports soundtrack prioritization by the user. Chapter order
indicates first proposed use, not an implementation schedule. Existing code is a
starting point, not evidence that every required timbre or articulation is ready.

### Existing foundations to reuse and assess

- Basic sine, triangle, square, sawtooth and noise synthesis: pod and later
  electronic voices. Expressive playing, chord rhythm, pads, bass and electronic
  percussion still need sound design and readiness assessment.
- Marimba: pod. See `src/submediant/marimba_equipment.py`.
- Cello: Lantern onward. See `src/submediant/bowed_equipment.py`.
- Guitar and bass equipment: Hardpan. Acoustic guitar voicing needs assessment;
  current electric guitar models do not establish an acoustic guitar sound.
  See `src/submediant/equipment_model.py`.
- Drum kit, including snare and toms: Lantern onward. Brushes, marching
  articulations and any reuse for taiko require assessment.
  See `src/submediant/percussion_models.py`.
- Xylophone and ukulele also exist but have no assigned role in the agreed
  chapter palettes. See `src/submediant/xylophone_equipment.py` and
  `src/submediant/ukulele_equipment.py`.
- Violin candidates exist as experiments; count fiddle and orchestral violin as
  development work until readiness is established. See
  `src/submediant/luthier_violin_candidate.py`.

### New instruments or substantial extensions by first use

- Pod: expressive playable square-wave synth, with companion pad, bass and quiet
  electronic percussion sounds based on existing synthesis.
- Lantern: flute, French horn and trumpet; assess snare articulations.
- Hardpan: fiddle; assess acoustic guitar sound and brushed drums.
- Concordance: orchestral violin and viola, trombone, harp and timpani;
  expressive ensemble strings and brass, including cello, horn and trumpet.
- Tethys: struck-metal percussion, hand drums and kalimba. The particular hand
  drum types remain open.
- Drezka: clarinet and accordion.
- Bulwark: large and medium taiko-style drums, with head, shell and rim hits;
  piano for the civilian liner.
- Saffra: frame drum and hammered dulcimer-like instrument; trial wordless solo
  voice and choir, with expressive synth drone as the fallback.

### Deferred colours

Banjo and dobro are optional Hardpan additions. Lantern's earlier metal-and-bell
sketch was superseded by its agreed flute, strings and brass palette; it does not
add a bell instrument to this inventory. Tethys independently retains metal
percussion. No additional instruments are implied for the remaining chapters
until their palettes are discussed.

## Remaining chapters

Palettes pending discussion, in story order: Deep Harrow, Meridian Concourse,
and Lowtide.
