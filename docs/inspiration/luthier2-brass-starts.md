# Brass starts and travelling crests

Absolute agreement protocol frozen on the 88c1144 branch before rendering.
These are independent simulation targets. No historical improvement, acoustic
instrument accuracy or default equipment changes are being tested.

## Attacks

* IR41. Can a reduced resonant lip oscillator driven by settled mouth pressure
  reproduce the start of gazillion101's [Openhorn trumpet](https://github.com/gazillion101/openhorn/tree/7dbf224c3fbf1a5814f445b56cbefd9ba9028d65/rt)
  (Apache 2.0)? Call Voice.sample with trumpet_v3, chain off, zero bend and
  breath 64 and 96 over 127. Reserve 80. Take mean lip_probe[0] over the last
  125 ms in Pa as the native operating condition. Keep the attack itself hidden.
* IR59. Can a hybrid buzz with a resonant return and variable saturation
  reproduce the attack of GreasyCratez's [Brazz voice](https://github.com/GreasyCratez/Brazz/blob/5c122f1f166f64498f68c04e12d691ee62b506aa/src/br_engine.h)
  (MIT)? Trigger Hybrid at velocity 0.8, trumpet, default fixed shock,
  suppress detune, air noise, vibrato, scoop, fold and formant mix.
  Take left before master, blocks of 48. Vary diode drive 0.2, 0.8.
  Reserve 0.5. This is a normalized knob, with no calibrated pressure.

Each voice starts fresh on MIDI 60 at sample zero, mono 48 kHz for 500 ms,
without trimming, fitting, splicing or level matching. Repeat each host
process twice. Require identical bytes locally, finite nonzero settled RMS,
increasing positive pressure and valid synthetic register controls. Keep
every case even when wrong. No parameter fitting on any row.

For each hypothesis all three pairs must pass. Compare first 1 ms RMS bin
above 10% of final 125 ms RMS within 10 ms (1 ms quantization). Compare
Hann power fraction above 2 kHz over last 125 ms within 0.05 absolute
(8 Hz bins, digital output only). Classify twenty centered-for-DC 25 ms
windows at nearest intended period, RMS floor 1% of settled and correlation
0.8. Require at least four of first five labels equal, no two consecutive
octave or twelfth errors in first five on either side and all last five
intended on both. Synthetic silence, fundamental, octave and twelfth plus
a timed step guard classification and onset. No microphone uncertainty.
The gates allow early window ambiguity and modest timbral disagreement.

## P59a

Brazz [shape-dependent delay](https://github.com/GreasyCratez/Brazz/blob/5c122f1f166f64498f68c04e12d691ee62b506aa/src/br_engine.h#L754-L774)
suggests testing where brightness forms. In a lossless uniform tube, can
transport of a pure tone recover both the advancing positive peak and rising
second harmonic at intermediate stations? Compare one 500 Hz period at
1024 samples per cycle, 100, 2000 and 4000 Pa, distances 0, 0.5, 1 and
2 m in retarded time (subtract x/c). Air density 1.2 kg/m³, sound speed
343 m/s and nonlinearity 1.2. Freeze independent Bessel–Fubini values.
For sigma = 2πf β A x / (ρ c³) below one, the nth harmonic amplitude
relative to A is 2 Jn(n sigma)/(n sigma), with the linear limit at zero.
The crest advances sigma/(2π) cycles. Require every absolute H2/H1 error
≤ 0.0001 and peak time error ≤ 2 samples (discrete maximum within half
a sample before interpolation). At each amplitude the measured ratio must
increase with distance. A brighter input carrying the endpoint H2 throughout
and an output-only H2 insertion matching it at exit must each miss both
intermediate ratios at every amplitude. No loss, reflection, shock formation
or identification of the internal Brazz wave is inferred.

## Findings

Native references are isolated services in [brass_attack.py](../../src/submediant/brass_attack.py).
The lip uses a single locked mode with saturating amplitude growth and
unilateral closure. The hybrid combines this lip at 3000 Pa with a finite
harmonic ramp, a period delay and saturation. These are independent
reductions of the cited ideas. They omit variable fingering, pitch capture,
the full bore geometry and the detailed Brazz shock and filter chain.

The last control in each group was held out. All 20 register labels on
both sides were intended on every row. Deltas are local minus external.
High means fraction of power above 2 kHz.

| Voice | Setting | Pa | External ms | Δ ms | External high | Δ high |
|---|---:|---:|---:|---:|---:|---:|
| Openhorn | 64 | 2696.041 | 6 | −2 | 0.001131 | −0.000877 |
| Openhorn | 96 | 3512.328 | 6 | −2 | 0.003817 | −0.003526 |
| Openhorn | 80 | 3165.224 | 6 | −2 | 0.002290 | −0.002003 |
| Brazz | 0.2 | — | 4 | −1 | 0.082892 | −0.053354 |
| Brazz | 0.8 | — | 2 | +1 | 0.082730 | −0.054762 |
| Brazz | 0.5 | — | 4 | −1 | 0.079905 | −0.051281 |

**IR41 verified within the declared gates.** The model is consistently
darker, and the 0.05 absolute gate is broad relative to Openhorn's small
upper band. A locked mode cannot establish natural overblowing.

**IR59 refuted.** The local voice lost too much upper-band energy at all
three settings. Recovering brightness by increasing drive alone is doubtful
given the small observed change across the sweep. A future retry should
separate bell transfer from diode filtering and measure both before tuning.
The runnable story retains the failure. A 10% control reduction additionally
checks that each native voice responds to its input.

**P59a verified for a single pre-shock pulse.** The native solver maps each
sample to its own arrival time and interpolates back to the uniform clock,
refusing crossings. Crest in samples and amplitude ratio are analytic
targets. Deltas are native minus analytic, rounded.

| Pa | m | Crest | Δ samples | H2/H1 | Δ ratio |
|---:|---:|---:|---:|---:|---:|
| 100 | 0 | 256 | 0 | 0 | 0 |
| 100 | 0.5 | 255.3656 | −0.36561 | 0.0019463 | −1e−8 |
| 100 | 1 | 254.7312 | 0.26878 | 0.0038925 | −1e−8 |
| 100 | 2 | 253.4624 | −0.46243 | 0.0077848 | −4e−8 |
| 2000 | 0 | 256 | 0 | 0 | 0 |
| 2000 | 0.5 | 243.3122 | −0.31216 | 0.0388767 | −1.6e−7 |
| 2000 | 1 | 230.6243 | 0.37567 | 0.0774589 | −2.5e−7 |
| 2000 | 2 | 205.2487 | −0.24865 | 0.1525727 | −5.1e−7 |
| 4000 | 0 | 256 | 0 | 0 | 0 |
| 4000 | 0.5 | 230.6243 | 0.37567 | 0.0774589 | −2.5e−7 |
| 4000 | 1 | 205.2487 | −0.24865 | 0.1525727 | −5.1e−7 |
| 4000 | 2 | 154.4973 | −0.49730 | 0.2867241 | −7.9e−7 |

Growth was monotone in each group. Both controls matched all three exit
ratios yet missed every intermediate one. A bright output alone cannot
locate the nonlinearity.

## Replay

The [frozen hosts](https://github.com/rl337/submediant/tree/5a442373067075cb14f00066aad478c59d0a4cf0/scripts/starts)
include the input schedule and extraction. The [numeric targets](../../tests/fixtures/wind/brass-starts.json)
retain SHA-256 per raw row. Renders stay private. From that revision
use an ignored build/luthier2/starts folder on Linux x86-64.

1. In a host subdirectory place the archived Cargo files, upstream
   rt/trumpet_v3.json and rt/alto_v9.json. In host/src place archived
   main.rs and upstream rt/src/{engine,voice,chain,control,string}.rs.
   Use Rust 1.85.1 with `cargo build --release --locked`. From host run
   `target/release/wind_start ../openhorn.raw` and repeat to openhorn.repeat.
   Each row is interleaved f64 little endian output and pressure.
2. In brazz place upstream src/br_engine.h and a br_params.h containing
   only `#include <array>` to omit unused plugin UI declarations. Compile
   the archived brazz.cpp with GCC 14.2, `-std=c++17 -O2 -ffp-contract=off`
   and this include directory. Redirect stdout to brazz.raw in the starts
   folder and repeat to brazz.repeat. Each row is mono f32 little endian.
3. At the archived repository root run
   `PYTHONPATH=src:tests python scripts/starts/measure.py`.
   Cross-platform byte identity is untested. The current
   [stages](../../tests/fixtures/acceptance/starts) read only the pinned
   numerical targets. Run `PYTHONPATH=src:tests python -m acceptance run`
   with taloneth_lip_start, taloneth_hybrid_start or taloneth_crest_travel.
