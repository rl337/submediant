# XA33 · Travel and pitch during a flute attack

## Frozen protocol at df806c6

Test whether a short integer delay search and two local sine fits recover
known travel and carrier change better than a simultaneous 1310 Hz clock.
Use 288 samples at 48 kHz. For each slope −2 and +2 Hz per frame, initial
phase .4 and 1.2 radians, and delay 3, 9 and 15 frames, prescribe a cosine
sweep centered at 1310 Hz at frame 127.5. The receiver sees a .3 multiple
with known delay, including the corresponding prehistory. Require exact
delays, both recovered midpoint frequencies within 20 Hz, signed drift
error within 30 Hz versus 256 Hz for a fixed carrier, and aligned phase
within 1e−8 rad of zero. Compare against the existing 1310 Hz lead.
Require the fixed lead to miss by over .1 rad in every synthetic case.

Freeze an operating rule before analysis. Maximize normalized signed
cross correlation between the first 256 jet samples and a 256-frame
pressure segment at offsets 0–32 inclusive. Compare the lead before and
after alignment at 1310 Hz on that common duration. Select the frequency
explaining most pressure energy in each aligned 128-frame half on the
910–1710 Hz grid every 10 Hz. Recompute lead at that frequency relative
to the same half of the jet. Report change from the 1310 Hz half-window
lead independently of alignment. Use earliest maxima.

Use [Pajupilli](luthier2-sources.md#pajupilli) development attacks only,
[XA20 training](luthier2-hiss.md), seeds 17 and 29, ramps 8 and 32 ms,
aims 0 and 100 µm. Require all eight delay and frequency choices exact
against independent per-offset sums and full least squares, all angular
errors below 1e−8 rad including agreement with the historical fixed full
288-frame clock. Report search bounds and correlation. Development lag
and carrier are descriptive only. No independent propagation truth is
available for these broadband attacks. No forecasts or holdout attacks.
