# Thread of Dusk — accepted string trio audition

This is the accepted 274-note violin/viola/cello arrangement with authored
Awkward/GOAT passages, bow-color/contact development and late-note pitch bounces.
The score and extracted family profiles come from the original Submediant research
fixture at `eb16c7e061943068775a5942e4defe1ffa2e06f0`, with adaptations recorded in
[the acceptance manifest](../../../docs/architecture/accepted-bowed-baseline.json).
The profile evidence pins identify that revision's `harmonic-fit.json` and
`pizz_profiles.json`; no recordings or ignored build inputs are needed for playback.

From the checkout root, with normal project dependencies and FFmpeg installed:

```sh
python scripts/check_string_trio.py --video
```

Omit `--video` to verify just the accepted WAV. Generated files stay in ignored
`build/string-trio/`; the WAV hash is checked against the acceptance manifest.
The audition helper composes typed upper-string definitions through the normal
Config-injected equipment path. It does not register production violin/viola JSON
kinds. Upper-string modal body stages remain bypassed; cello retains its body.
See [scope, exact settings and evidence](../../../docs/architecture/accepted-bowed-baseline.md).
