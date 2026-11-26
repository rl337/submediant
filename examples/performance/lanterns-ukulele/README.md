# Lanterns by the Shore

An original 40-second, 96 BPM Hawaiian-inspired ukulele study authored for
Submediant. It uses a relaxed major-key progression with a D7–G7 turnaround;
no existing melody or recording was copied. It is not presented as traditional
Hawaiian repertoire or a culturally authenticated performance.

- 0–10 seconds: fingerpicked C–Am–F–G7 opening.
- 10–20 seconds: down/up strummed C–F–D7–G7 verse.
- 20–30 seconds: fretted upper-string solo over alternating lower notes.
- 30–40 seconds: upper melody with three-string strums, ending on C.

`song.json` retains ordinary notes and `StrummedChord` data. Physical string order
is high-G, C, E, A; it is not pitch order. Awkward is tagged at beats 24–28 and
GOAT at beats 48–64. Those tags interpret velocity only, without adding notes.
Same-string notes do not overlap, but no mechanical hand-reach solver has
validated every fingering. `sections.json` records form and authorship.

```sh
python3 scripts/instrument_study.py ukulele-native prepare
python3 scripts/instrument_study.py ukulele-native check
python3 scripts/instrument_study.py ukulele-native video --ffmpeg /path/to/ffmpeg
```

`prepare` regenerates these authored examples. `check` renders warm-body,
bright-body and non-expressive comparisons at identical instrument/master gain.
`video` also verifies full decoded ALAC against WAV, CLI equality, frame count
and AAC playback. Outputs stay under `build/ukulele-performance/`.

The model uses a smoothed triangular string pluck, signed normalized endpoint
drive and finite modal damping. The speaking-length fraction of the pluck stays
fixed as pitches change. The separate body is an authored L1-bounded filter,
not a measured or feedback-coupled ukulele. Body modes in the bright variant are
shifted upward by 25%; no reference optimization selected either variant.
Note-off applies a 15 ms release, with all bounded old releases retained. The
body continues ringing after the string drive ends. High-G reentrant tuning and
frets 0–12 are supported; bends, slides and alternate tunings are not yet supported.

The endpoint-force distinction and separate body path follow the modeling
concepts discussed in Julius O. Smith's
[Bridge Modeling](https://www.dsprelated.com/freebooks/pasp/Bridge_Modeling.html).
Our one-way approximation omits the bridge motion feeding back into the strings.
Unknown physical dimensions, calibrated bridge/radiation response and licensed
reference-data fitting remain future evidence work. The synthesis is procedural;
no reference recordings are packaged or required.
