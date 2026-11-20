# Build full-length song video into Submediant

Implemented by the normal `audio ... --video ...` path. See the [full-song video guide](full-song-video.md) for setup, metadata, and verification. The text below preserves the original handoff acceptance criteria.

The per-single `render-patchboard.py` files are working reference implementations, not the final runtime API:

- [Tumble of the Bumblebee](../../songs/nikolai-rimsky-korsakov/flight-of-the-bumblebee/arrangements/tumble-of-the-bumblebee/README.md)
- [In the Hall of the Mountain King (Violin Harmony)](../../songs/edvard-grieg/in-the-hall-of-the-mountain-king/arrangements/violin-harmony/README.md)

## Target behavior

Add an opt-in video output to normal song execution. One practical CLI shape is
`python -m submediant audio song/sequence.json song.wav --video song.mp4`.
Keep audio-only behavior unchanged. Keep the existing video command and excerpt
options compatible; a full-length mode may reuse the same implementation.

Use the serialized graph and the verified playback sample clock as the source of
truth. The video should observe the actual dry instrument and drum lanes,
effects returns, and final mix. Lift the shared full-length render machinery
into the package, not into more per-song Python scripts. Move song-specific
labels, grouping, layout and chapter cues into declarative, validated metadata
or a sidecar. Use a useful graph-driven default for songs without a custom rig.
Discover adjacent `cover.png`; retain the existing labeled jewel-case fallback.

## Verification

- Preserve exact approved WAV digests for both fixtures. Compare the decoded
  lossless video PCM to the sequence WAV sample for sample. Any optional AAC
  web export must be labeled as such.
- Render both full songs and verify first/final frames, cover placement, stable
  device groups, synchronization, and that the output is not capped at 12 seconds.
- Retain short excerpts, existing layout/skin support, and old JSON playback.
  Report missing visual dependencies clearly; do not overwrite an audio master or
  leave a deceptively usable partial video if the encoder fails.
- Use bounded frame streaming, readable progress, and fast automated smoke tests
  plus an explicit full-render check. Do not check in generated WAV/MP4/MP3,
  caches, binaries from build output, or a duplicated copy of the runtime.
- Document the command and macOS/Linux dependencies. Guarantee audio parity,
  not cross-system MP4 byte parity unless fonts, renderer and encoder versions
  are pinned and the output was compared.
