# Instrument-relative editorial interpretation

Awkward and GOAT describe musical intent. The owning instrument translates that
intent into its available controls; the annotation is not a universal pitch effect.

## PFI-01: Shared intent, native controls

The global mode MUST be owned by typed `PerformanceOptions`, resolved once by the
composition root and constructor-injected. The optional legacy bowed mode alias
MUST agree with an explicitly configured neutral mode. An explicit session mode
MUST preserve other studio calibration. Family implementations MUST remain
replaceable through Config hooks, with effective options and implementation IDs
included in active interpretation identity. Unknown capabilities MUST be traced
as uninterpreted rather than silently guessed.

## PFI-02: Musical preservation

Native guitar/bass interpretation MUST use attack velocity without changing
pitch, bends, timing, duration, voice, slides or finger-lift controls. Native drum
and cymbal interpretation MUST preserve articulation, zone, hat state and choke
semantics while interpreting strike velocity. Existing bowed pressure, color,
contact, amplitude and pitch-control precedence MUST remain unchanged. Resolved
attacks MUST be immutable and MUST NOT be interpreted twice.

## PFI-03: Attack contours and modes

Attack-driven families MUST resolve authored phrase progress, recurring dynamic
accents, intensity and half-open scope before DSP. Simultaneous attacks within a
part/group MUST share an accent ordinal, independent of event order and IDs.
Directions MUST NOT invent pitches or timing jitter. Attack interpretation MUST
be documented as sampling at the onset; it does not imply continuous control of
a held note. Zero intensity MUST retain the selected mode baseline. Non-expressive
MUST preserve authored controls and disable added expression. Normal without
annotations MUST preserve existing audio and inactive identities. Rejected
per-part overlaps and explicit zero-ramp behavior MUST be tested.

## PFI-04: Imported graph derivations

Imported sequence playback MUST remain pinned and unchanged. A separate explicit
authoring adapter MAY derive placement-level dynamics using validated frame
scopes and a complete, unambiguous mapping of placed source references to declared
expression groups. It MUST verify the exact original timeline and approved WAV
before authoring. It MUST preserve source data, assets, event order, bus/routing,
trims, timing, gain modes, room and master settings; only placement gains MAY be
interpreted. Derived execution MUST get a fresh WAV pin and record original source,
algorithm/options identity and interpretation trace. It MUST NOT claim to recover
note data or instrument mechanics from baked graphs.

The explicitly named offline candidate render MAY compute an unpinned draft's
WAV. Normal playback/export MUST still reject missing or incorrect pins. Candidate
runs MUST be independent, and serialized variants MUST verify through ordinary
execution. Unsupported signed gains MUST remain rejected by the imported format.

## PFI-05: Evidence

Regression tests MUST cover native families, explicit technique/control retention,
simultaneous attacks, permutation independence, scoped boundaries, neutral paths,
real injection, source tampering, fresh pins, zero/fractional gains and repeated
candidate independence. End-to-end videos MUST verify full runtime, decoded
lossless sample equality, synchronization and audible AAC playback. Generated
media and caches MUST remain ignored. Accepted bowed audio MUST remain unchanged.

Workflow: [equipment-studio-development](../../.cursor/skills/equipment-studio-development/SKILL.md),
[wiggle-conformance](../../.cursor/skills/wiggle-conformance/SKILL.md).
