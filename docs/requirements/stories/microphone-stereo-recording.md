# Capture a band through microphones and mix it in stereo

Story ID: `recording_microphones_to_stereo`

Persona: a musician recording a short ensemble.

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
