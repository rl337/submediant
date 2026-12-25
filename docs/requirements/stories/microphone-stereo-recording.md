# Capture a band through microphones and mix it in stereo

Story ID: `recording_microphones_to_stereo`

Persona: [Pete](../../personas.md#pete--studio-engineer) — a musician recording a short ensemble.

I am recording a band in one room and want listeners to hear where the players
sit. A drum can reach the singer’s microphone as well as its own, so turning
one channel up may move more than one instrument in the stereo image.
I place microphone captures around the band's sound sources, choose their pickup
patterns and frequency responses, and hear each microphone through a stereo mixing
board. One microphone captures the whole drum kit. Each microphone also hears
other sources in its room according to their authored distance and direction. I
can set each channel's left and right levels and see the actual stereo levels.

Implementation: immutable recording definitions, microphone arrivals, signed polar
patterns, injected microphone DSP, stereo channel strips and separate L/R buses.
The compact component diagram identifies acoustic paths with dotted connections
and capture labels. Static room illustration remains later work.

Validation: the analytic pattern/capture matrix and public stereo recording tests,
followed by full rock ensemble export with four microphone channels, one dedicated
drum microphone, unchanged score bytes, stereo ALAC equality and an AAC playback
copy. Corrupt configuration, cross-room arrivals, failed export and protected
destination cases reject without publishing a partial result.

See [recording requirements and acceptance anchors](../recording-capture.md) and
[recording studio guide](../../architecture/recording-studios.md).

Compact-view acceptance: each microphone has one actual mono output display and
plain source/distance/incidence summaries, including clearly rounded geometric
direct-path values and reflected-path counts. The console lays out its input
channels side by side in authored order, with master controls alongside. Internal
capture observations stay available and unchanged. Readable controls do not shrink
to fit an overflowing console. Validation: `test_recording_panel_layout.py` and the
single-execution mastering preview, including exact audio/observation parity.

Stereo-widget acceptance: paired L/R readings occupy one mono meter width and use
independent actual signals on one fixed scale. Three-digit mixer values retain
signs/decimal points, and each strip's sliders fit abreast without clipping labels
or units. Parent display selection, JSON and compact/text modes retain both signal
references. Validation: `test_stereo_level_widget.py` and REC-12.
