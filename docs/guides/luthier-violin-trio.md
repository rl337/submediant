# Provisional violin in Thread of Dusk

The listener preferred body-poles cell `p0.85-s6`: all modal frequencies scaled
by 0.85, with damping ratios preserved, followed by a +6 dB first-order shelf
at 2500 Hz. Preserve this as the current provisional physical setting. The
missing hollow, biting texture remains unresolved.

The preferred reference audition also used a time-varying harmonic correction
derived from that reference performance. That correction is benchmark-only;
it is not a portable instrument model and is excluded from the new-score trio.
The standalone transfer has not yet received listener acceptance.

Reproduce the frozen audition with:

```sh
python3 scripts/instrument_study.py luthier violin-trio register build/luthier-body-poles-v2 build/luthier-violin-candidates-v1/candidates/iowa build/luthier-violin-trio-v1
python3 scripts/instrument_study.py luthier violin-trio run build/luthier-violin-trio-v1
python3 scripts/instrument_study.py luthier violin-trio audit build/luthier-violin-trio-v1
```

Use a new output directory for another run. Registration pins the source,
modal bank, kernel, authored score, studio and baseline; archives implementation;
and freezes the resolved performance identity before rendering. There is no fit.

Thread of Dusk contains 112 violin, 95 viola and 67 cello events. The candidate
consumes the original resolved violin events, including linked bowing, pitch
movement, amplitude and color controls, through the continuous native source.
Its pitched tap precedes the instrument output gain, old body and contact-noise
stages. Apply the authored violin level once, then the selected continuous body
kernel, original fixed recording gain, and shelf. Receiver zero matches the
prior listening convention. The Gaussian contact-noise signal is excluded.

The accepted viola and cello stems, room reflections, routing and master gain
are retained. Reconstructing the original mix from those stems gives exact
sample equality. No stem normalization is used. The final common playback
headroom factor is 1.0; oversampled peak is 0.6111 or less. Duration is
66.7879 seconds. Source block-size replay and repeated kernel rendering are
exact; the extended tail is below 1e-8.

The output includes playable `trio.wav`, diagnostic `violin.wav`, raw stems,
portable offline candidate parameters and body assets, checks and hash audit.
This is an offline adapter, not a promoted native hierarchy definition. Fitted
dimensions and recording gain are hypotheses. Inherited corpus licensing and
recording-chain limits remain; this authored trio supplies no acoustic accuracy
score. The accepted production trio and its checker are unchanged.
