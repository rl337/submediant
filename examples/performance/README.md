# Porchlight

An original 60-second clean-guitar noodle in C, at 80 BPM in 4/4. The historical
`slide-study.song.json` filename stays stable for existing commands and bindings.
The song contains 170 authored notes across all six strings.

- **0–12 s:** rolling eighth-note C–G–Am–F arpeggios (I–V–vi–IV).
- **12–24 s:** the progression returns with syncopated picking.
- **24–36 s:** upper-register chord tones with fretted slides.
- **36–48 s:** a busier picked variation with alternating bass notes.
- **48–54 s:** an ascending/descending C minor-blues walk: C–Eb–F–Gb–G–Bb.
- **54–60 s:** a bent-note call and response, a final blues run, and a held
  Bb-to-C whole-tone bend over a low C.

Velocities, damping, rests and note lengths are deliberately varied. String
assignments use MIDI tuning E2–A2–D3–G3–B3–E4, with fretted notes within the first
12 frets. The last note ends at 60 seconds; each studio adds its natural tail
(about one second). The same score works with both checked-in studio bindings.

```sh
python -m submediant audio examples/performance/slide-study.song.json build/porchlight.wav \
  --studio studios/cedar-room.equipment.json --binding examples/performance/cedar.binding.json \
  --video build/porchlight.mp4 --fps 12
```

Use the Neon studio and binding for the alternate room/amp treatment. The
verification script renders both, checks lossless decoded audio against the WAV,
and supplies separate AAC playback copies:

```sh
python scripts/check_equipment_performance.py --output-dir build/porchlight-verification
```

The earlier 15-second gesture exercise is retained only as
`tests/fixtures/guitar-techniques.song.json` so routine DSP regression tests stay
small. The minute-long composition is data, not song-specific renderer logic.

The current studio presets use the compact, tilted tabletop hardware view.
The guitar surface has six LED strips, each showing its actual string output;
its label-only internal implementation is omitted. Use `showComponents: true`
and `layoutStyle: "compound"` for detail inspection. Authored bends remain in
this song file. The presets additionally enable a subtle six-cent fretting
pressure dip; set `pressureCents` to zero to disable that instrument behavior.


## Session ensemble

`session-ensemble.song.json` is **After the Count-in**: an 80-second rock arrangement
with a drum fill before the band enters, explicit up/down guitar strums, cedar
lead noodling/bends, white-resin bass with progression/approach lines, articulated
hi-hat/crash/ride, and an ending fill. An eight-bar bass feature (32.5–52.5 seconds) gives the lead
a natural rest while the rhythm guitar backs off; the lead returns afterward.
The reusable environment is
`studios/session-ensemble.equipment.json`; bindings are in
`session-ensemble.binding.json`. The studio uses distinct guitar/bass amp presets,
an eleven-channel mixer, room return and master.

Run from the checkout root:

```sh
python -m submediant audio examples/performance/session-ensemble.song.json build/session-ensemble/session.wav --studio studios/session-ensemble.equipment.json --binding examples/performance/session-ensemble.binding.json --video build/session-ensemble/session.mp4 --fps 12
python scripts/check_session_ensemble.py --reuse
```

The music is 80 seconds, with 2.520833 seconds allocated for complete finite
responses. The verification script checks the full decoded lossless audio,
frame clock, real stems, cover/title fallback proof frames and AAC playback.
This is an authored synthesized session kit, not recordings or a measured
commercial/real-studio recreation. See the equipment design guide for tuning
sources and percussion/strum data notation. Generated media remains in build/.

The revised ensemble routes eight post-kit-level drum/cymbal outputs separately.
Lead is lower and the drums are higher, especially hi-hat/crash/ride. Each has
an actual post-fader console meter; the summed kit output remains available
for compatibility or sends.

`chicago-jazz.song.json` is a 16-second authored swung hi-hat/snare study with
explicit ghost/accent comping. Its reusable `studios/chicago-jazz.equipment.json`
contains the bounded attack-fit controls; musical timing remains in song data.
Run it with `chicago-jazz.binding.json`. See
[the provenance, fitting procedure and held-out results](../../docs/architecture/jazz-percussion-fitting.md).

`grain-and-ember.song.json` is an original 60-second solo cello étude with
Awkward/GOAT passage data, slurs/crossings, double stops, pizzicato and bouncing
strokes. Use `studios/cello-room.equipment.json` and `grain-and-ember.binding.json`.
[Design, reference comparison and verification commands](../../docs/architecture/bowed-performance.md).

The original étude and synthetic held-note probes also exercise
[bow amplitude shaping](../../docs/architecture/bowed-amplitude.md), with no
dependency on an external performance.


`bow-color-and-contact.song.json` is an original eight-second cello component
study: neutral tone, a darkening/contact-shaped note, and an unequal-duration
shared-stroke double stop with two independent pitches. Use `cello-room` and the
`grain-and-ember.binding.json` binding. See
[the composed model](../../docs/architecture/expressive-instrument-components.md).


`performance-modes.song.json` is original unmarked material for comparing
non-expressive, normal, awkward and GOAT at identical notes, timing and velocity.
Use `--performance-mode` with `cello-room` and `grain-and-ember.binding.json`.
[Mode semantics and verification](../../docs/architecture/performance-modes.md).

The **Thread of Dusk** violin/viola/cello audition is the
[accepted bowed-string baseline](../../docs/architecture/accepted-bowed-baseline.md).
That page records the render-only upper-string definitions, exact controls,
verification and frozen local recipe; it does not imply normal serialized
violin/viola equipment registration.

The accepted trio can now be reproduced from checked-in
[`string-trio/`](string-trio/README.md) data with
`python scripts/check_string_trio.py --video`; the helper checks the frozen WAV
hash without requiring any ignored research inputs.


## Cedar Changes

[The Cedar jazz study](cedar-jazz/README.md) is an original thirty-second arpeggiated
solo for the accepted physical Cedar: sixteen swung bars at 128 BPM over ii–V–I
turnarounds. It includes live actual string diagnostics and trailing five-second
recording graph and room plates. Run `scripts/render_cedar_jazz.py` for the complete
retained recording, lossless movie, verified AAC preview and provenance manifests.


## Production purpose gallery

[Six purpose-specific study previews](../../docs/architecture/production-purpose-gallery.md)
reuse Cedar Changes, Lanterns, Wood, Wire and Time and After the Count-in,
including an explicitly authored six-part opening arrangement.
