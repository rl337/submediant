# Visual rig definitions

The instrument view can be used with any supported Submediant sequence. With no rig definition, it discovers source devices from the sequence's assets and placements. It does not infer that a source is a kick, or create a fixed kit. A profile can explicitly group devices into named enclosures and give them readable labels.

Pass `--rig rig.json` to `submediant video`, or store the same object under the sequence's optional `visualRig` key. The sidecar option leaves the native sequence bytes, album pins, and WAV hash untouched. The video settings do not change audio playback.

```json
{
  "version": 1,
  "groups": [
    {
      "id": "handmade",
      "label": "Tabletop Percussion",
      "kind": "drum",
      "channels": [
        {
          "id": "stone-tap",
          "label": "Stone Tap",
          "sources": [{"bundle": "rhythm", "asset": "stone-tap"}]
        }
      ]
    }
  ]
}
```

- Group kinds are `music` and `drum`; they represent the sequence's two source buses.
- A selector names an exact bundle and asset. Omit `node` for the asset output; provide an exact `node` ID for a subgraph tap. A channel can declare multiple taps across assets/phrases. These taps are for the display and need not equal isolated legacy stems.
- Groups and channel labels describe the custom enclosure and panel labels. Unspecified sources can still be shown without instrument-name guesses.
- View layout is derived from the declared channels, not the number of devices in a bundled song. Larger layouts page through channels with visible page counts. Music devices patch into the **Voice Mixer**. Its output is the actual music bus, connected to the master alongside the drum path. The final monitor still uses the master PCM.
- The room's detailed circuit remains available with `--view circuit`.

Run the included, non-album example in either mode:

```sh
submediant video examples/tabletop.sequence.json tabletop.mp4 --duration 4
submediant video examples/tabletop.sequence.json grouped.mp4 --rig examples/tabletop.rig.json --duration 4
```

## Component faces

Define reusable component faces in `components` and attach one to a channel with `"component": "<component id>"`. The referenced sources must belong to one native asset for a face attachment. The same definition can describe more than one asset if their native node IDs and boundary ports match.

A component declares ordered `sections`; each has an `id`, `label`, and exact `nodeIds`. For example, an exciter, envelope, and tone filter can be separate labeled sections of one drum device. Each section is backed by actual stage settings. In Atomcore, sections stay in fixed panel positions rather than flipping with playback, and the channel’s output is shown on a moving needle meter. No cables are drawn between sections in the same face. The audio graph still retains every underlying connection.

Optional `ports` name the actual cabinet boundary. Each has `id`, `label`, `direction` (`in` or `out`), `section`, and `node`. An incoming edge identifies its named native `port`; a native external-input node does not require a `port`. An outgoing port must be a native graph output or cross the cabinet boundary. A graph link between nodes assigned to the same component is internal and cannot be declared an exposed port. The example in `examples/tabletop.rig.json` reuses one three-section face for the three custom percussion channels.

These definitions are presentation metadata, not extra DSP or user-editable knobs in a rendered video. Asset digests and rendered audio do not change.
