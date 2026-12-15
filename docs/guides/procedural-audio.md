# Reuse procedural audio in a local production

Submediant supplies two independent building blocks: event-triggered
`SoundEffectDefinition` layers rendered by `SoundEffectRenderer`, and typed
`ChipScore`/`ChipStudioDefinition` values rendered by `ChipMusicRenderer`.
Use `SoundEffectConfig` or `ChipStudioConfig` to replace the actual renderer.
Neither engine loads a game catalog or authors a song by name.

Keep instantiated definitions, authored scores, arrangement generators, browser
soundboards and project-specific exporters in the local music repository. The
Pale Blue Dot source edition uses its own `pale_blue_dot_production` package and
imports these engines from the installed Submediant package. Its production tests
belong there; the public suite uses small independent fixtures.

The Lanterns by the Shore arrangement and authoring program likewise live in a
private `lanterns_production` package. Install that source edition to author or
render the piece. Reusable ukulele synthesis, calibration and authored-bend
behavior remain in Submediant. Calibration commands receive a score project and
baseline WAV explicitly rather than depending on a particular piece in examples/.
Historical registered source editions and render manifests remain intact.

Write new renders, exports and logs below a fresh
`build/projects/<project-id>/runs/<run-id>/` path. Record source edition, command,
inputs and the actual installed engine version. Keep full catalogs and delivery
bundles out of the library wheel. Small deliberately distributed original test
fixtures are separate from complete production assets.

The event engine produces bounded mono/stereo float audio at 24 kHz. A periodic
bed uses circular spectral shaping, not a measured acoustic filter. The chip
engine has finite electronic voices and wraps their complete release and delay
tails into the declared score period. It does not emulate a specific console.
Delivery conversion, meters, artistic balance and export manifests remain the
responsibility of the producer using these building blocks.

Requirements: [FOL-01–04](../requirements/procedural-audio.md) and
[native ukulele](../requirements/ukulele-equipment.md).
