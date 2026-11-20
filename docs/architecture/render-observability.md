# One clock, two render paths

Wiggle recipes and manifest hashes define the actual synthesized audio. A track sequence places those assets and applies the drum-room routing and final mix. Video captures a bounded interval on that same 24 kHz frame clock. Video never alters the synthesis or adds audio-domain effects.

A node observation identifies the event occurrence, bundle, asset, canonical node, nested scope, absolute sample position, and captured signal. Node values are before parent gain/trim; track buses show actual placed/mixed samples. Focusing on an asset only inspects the part that contributes inside the excerpt, and tracing has a sample budget. The track-level meters and final output scope remain live regardless of graph focus.

The patchboard design carries over the Wiggle application's labeled appliances, IN/OUT jacks, and cable routing, with the source in [Wiggle's appliance board](https://github.com/rl337/wiggle-dash-token/blob/375b4bade85a879930f89f88077cee7bbbe73d25/src/appliances.mjs). Submediant's offline traces, movie composition, and skins are new. It does not import browser editor state, an existing movie format, or token/account logic.

LED City and Atomcore read the same signal data. Their meter mapping, colors, and embellishments are presentation choices only. Use a local excerpt to review performance and layout before attempting long exports.

Full-song exports use a separate placement observer on the same `replay()` execution as the WAV. It receives read-only rounded event contributions and final buses, never re-executes node graphs, and reduces full-song source arrays to per-frame levels before encoding. Detailed `RenderTrace` observations remain bounded to excerpts. See [full-song video](../production/full-song-video.md) for the cabinet metadata and sample clock.
