# Record microphones into a stereo console

The current rock example performs the same 80-second score through four shared-room
microphones and a four-strip stereo console. One microphone captures the whole drum
kit aggregate. Guitar and bass amplifier outputs are explicitly designated as
simplified audible speaker emitters; this does not add a calibrated cabinet model.

```sh
.venv/bin/python -m submediant audio examples/performance/session-ensemble.song.json build/recording-ensemble/session.wav --studio studios/session-ensemble.equipment.json --binding examples/performance/session-ensemble.binding.json --video build/recording-ensemble/session.mp4 --fps 6
.venv/bin/python scripts/check_recording_ensemble.py
```

FFmpeg with libx264 and ALAC is needed for video. Audio-only rendering remains
independent of FFmpeg/Pillow. Use the normal local environment described in
[runtime setup](../sphinx/runtime-setup.rst). The verification script produces the
master WAV, verified ALAC movie, an AAC playback movie, proof PNGs and a report
under ignored `build/recording-ensemble/`. `--audio-only` omits movies but still
generates panel proofs using Pillow. The direct CLI audio-only path needs neither.

## Object model

- `RecordingStudioDefinition` extends the existing immutable equipment definition.
  Version-2 JSON adds `emitters` (each with `source: [device, port]` and `room`) and
  `masterRight`. `master` selects left; `masterRight` selects a distinct output on
  the same device. The runtime composition root remains `EquipmentStudio`.
- `MicrophoneDefinition` owns a room, `MicrophonePattern`, sensitivity, low/high
  cutoffs and a tuple of `MicrophoneArrival` objects. An arrival owns its ID,
  source endpoint, distance and incidence. Explicit authored distances/angles are
  authoritative here; there is no second geometry definition.
- `routing` includes electrical connections plus derived `AcousticConnection`
  records. Each microphone has exactly one arrival from every emitter in its room.
  Validation, planning and drawing consume the effective routes. Electrical
  connections are still authored separately in `connections`.
- Each arrival delays its source and applies signed directional/distance gain.
  The arrival components feed a pressure sum and finite capsule filter. These
  outputs remain actual individually observed signals. Mic outputs are mono.
- `StereoMixerDefinition` holds `StereoMixerChannel` strips. Existing mono input,
  trim, three-band EQ and fader arithmetic precedes independent `left` and `right`
  gains. L/R buses have separate signals. Paired vertical meters and L/R sliders
  compose existing typed widgets into the stereo strip interface.
- Config exposes `get_microphone_factory_class()` and
  `get_stereo_mixer_factory_class()`. Custom factory IDs participate in identity.

Ideal first-order patterns use published pressure/gradient coefficients, including
the inverted rear lobe of figure-eight, supercardioid and hypercardioid patterns.
They are useful approximations rather than measured responses of commercial mics.
The common response is a finite causal high-pass/low-pass cascade. The near-field
gain is bounded at 25 cm; propagation uses the actual distance and 343 m/s. The
declared model supports centimetre distance precision up to 9.99 m, integer-degree
incidence, and linear interpolation between adjacent delay samples. Its fractional
delay is approximate, particularly near Nyquist. [DPA polar equations](https://www.dpamicrophones.com/dictionary/0-9/1st-order-pattern/)

## Views and output

The component view shows dotted acoustic edges. The routing legend identifies
each source/receiver pair with its distance and angle; receiver panels repeat
those capture settings. Dotted edges have no electrical cable length or coils.
Ordinary cables connect microphones to the console. Layout positions are display
coordinates and do not affect acoustic delay or gain. A static physical room view,
surface treatment and reflected paths remain subsequent work.

The sample clock remains 24 kHz and final PCM is signed 16-bit. Mono results keep
shape `(frames,)`; recording results have shape `(frames, 2)` and L/R interleaving.
Signal observations remain mono float64 arrays, including separate stereo ports.
Disk-backed readers count time frames, and `pcm.tobytes()` returns interleaved
samples. Returned signal readers and temporary WAVs expire when the result closes.
Lossless movie audio is the same stereo PCM; the AAC copy is a lossy derivative.
Native 48 kHz qualification and durable recording publication are not delivered here.

The original arrangement is retained in `studios/session-ensemble-mono.equipment.json`.
Run `scripts/check_session_ensemble_mono.py` for its original per-drum routing checks.
`scripts/check_session_ensemble.py` now delegates to the recording verification.
The preserved mono fixture was also compared sample-exactly against an isolated
pre-change HEAD render. Both produced WAV SHA-256
`ea93a91bd86497bd2cbfe421875f5ec7cf9642d74e211560efc6f08f736a0e40`
and 2,014,100 frames. The older `5361b5...` report in the equipment-studio notes is
historical evidence, not the current baseline; it was not rewritten to bless a
changed waveform. Verification details live in
`build/recording-ensemble/legacy-mono-verification.json`.

Requirements: [REC-01 through REC-07](../requirements/recording-capture.md).
