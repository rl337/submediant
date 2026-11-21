# String-family auditions

These short C–G–Am–F arpeggios end in a slide and Bb-to-C bend. Bass families
share one score; the guitar score is the same phrase one octave higher.
Four-string basses and six-string electrics share one procedural string engine.
Cedar enables 4x/1/4x layers; the simpler family reduces upper content and uses
more pressure detuning/lift resonance. No recorded instrument samples are needed.
These are authored voicings, not measured material simulations.

From the checkout root:

```sh
python -m submediant audio examples/performance/string-families/bass-phrase.song.json build/cedar-bass.wav --studio examples/performance/string-families/cedar-bass.equipment.json --binding examples/performance/string-families/family.binding.json
python -m submediant audio examples/performance/string-families/bass-phrase.song.json build/solid-wood-bass.wav --studio examples/performance/string-families/solid-wood-bass.equipment.json --binding examples/performance/string-families/family.binding.json
python -m submediant audio examples/performance/string-families/guitar-phrase.song.json build/cedar-electric.wav --studio examples/performance/string-families/cedar-electric.equipment.json --binding examples/performance/string-families/family.binding.json
python -m submediant audio examples/performance/string-families/guitar-phrase.song.json build/simple-electric.wav --studio examples/performance/string-families/simple-electric.equipment.json --binding examples/performance/string-families/family.binding.json
```

Append `--video build/model.mp4 --fps 12` for a movie of the actual string output
strips. These audition studios send raw instruments directly to master; amp,
room and family finish/skin modeling remains separate. Existing renderers are
used here, not the planned white resin/amp/mixer finishes.

The device kind supplies validated default strings. To customize them, provide
an explicit `strings` array of exactly the concrete model's declared count:

```json
{"id":"string-1","openPitch":28,"voicing":{"pressure_depth_cents":9,"fourth_harmonic_level":0,"quarter_frequency_level":0,"lift_level":0.022}}
```

Each string's omitted voicing fields inherit the selected family template.
Provide all four/six records; IDs must be consecutive. The bass has volume and
tone only, and rejects bridge settings. New voicing records use domain snake_case
names; the existing flat `kind: guitar` format retains camelCase names.
