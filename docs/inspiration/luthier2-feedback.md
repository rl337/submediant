# AIR09 — Two-operator feedback across host partitions

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Frozen prediction.** For 4096 numeric samples, compare a 223-bin carrier and 31-bin modulator using phase modulation in cycles. Ratio is 10 log10 of power in the four bins ±31 and ±62 from the carrier divided by carrier power, rectangular DFT. A continuous two-sample feedback history with an independent 64-step gain clock must improve mean absolute ratio error against pinned Pajupilli over history cleared per host block. Require errors below 0.001 dB in all partitions with feedback enabled, zero-feedback output within 1e−10 of direct evaluation, and byte-identical state trajectories across host partitions. Hold routing fixed. Separately disable gain interpolation to check cadence sensitivity. For the fixed-level isolated carrier require exact phase at two retriggers in both reset and free mode within 1e−12 cycles.

**Verified for the isolated operator pair.** The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_feedback_study.py) freezes a local block-reset comparator. Existing chip and Wiggle paths have no equivalent feedback graph and remain unchanged. The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_feedback_trial.py) keeps state across host calls. These are numerical observations only. We used no factory voice data or recordings.

## P28a — Feedback memory

The reference is the 6 → 5 branch of [Pajupilli algorithm 5](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/fmsynth.cc#L386-L441), with local parameters. Both previous modulator values get weight 0.25 cycles. Operator phases advance by 31/4096 and 223/4096 cycles per step. The carrier gain is one. Keep a linear gain ramp from 1/16 to 3/16 over 64 steps and back, updating before evaluation. The reference ratio is −4.3454488265 dB. Binary64 trial against upstream Q24 arithmetic gave −4.3454468263 dB in every partition.

| Host lengths | History cleared at each boundary, absolute error (dB) | Continuous history, absolute error (dB) |
|---|---:|---:|
| 4096 | 0.000002 | 0.000002 |
| 64 | 0.016426 | 0.000002 |
| 1 | 0.093292 | 0.000002 |
| 7, 52, 128, 3 repeating | 0.019597 | 0.000002 |

All state paths had identical hashes across host partitions. The injected reset control reproduced the original errors. Zero feedback matched direct phase evaluation within 2.26e−13. This verifies the isolated recurrence only.

## P27a — Cadence and attribution

With the same feedback and routing, holding each 64-step gain at its endpoint instead of interpolating gave −4.477140 dB, a 0.132 dB shift. The subject here is the interpolation clock on one fixed route. [Dexed](luthier2-sources.md#dexed) credits [Music Synthesizer for Android](luthier2-sources.md#music-synthesizer-for-android). Pajupilli cites this lineage too. We count one implementation as a numerical target. This does not establish agreement across engines or additional operator routings.

## XA18 — Key synchronization

After 64 steps, leave an unmodulated carrier unobserved for 17 or 137 steps. The next measured phases were 0.409912109375 and 0.943115234375 cycles in free mode. Both reset phases were zero. All four exactly matched elapsed-time predictions for this fixed-level phase counter.

## External diagnostic

Point PJ to [Pajupilli 066976b](https://github.com/jyrkialakuijala/pajupilli/tree/066976b4340ef19eb4c53dccdb098b36f41644bf) (Apache-2.0). The following Bash probe selects only the sine lookup and two operators from that checkout and accumulates five DFT bins. It prints the ratio in dB. The 0.001 dB gate covers finite lookup, fixed-point and printed precision. Tested with GCC 14.2 on Linux.

```sh
mkdir -p build/luthier2/AIR09
set -e
src=${PJ}/src/fmsynth.cc
echo "f14e859594dd43e2a54a210d5f3dd7180fe0aa88beb4abae2c78b36d231dd2af  $src" | sha256sum -c -
{
cat <<'CPP'
#include <cmath>
#include <complex>
#include <cstdint>
#include <cstdio>
CPP
sed -n '137,150p' "$src"
cat <<'CPP'
int main() {
  constexpr int N=64, fbShift=1;
  const int bins[]={161,192,223,254,285};
  std::complex<double> z[5]{};
  struct Osc { uint32_t phase, freq; } op[6]={{0,31<<12},{0,223<<12}};
  bool on[6]={true,true};
  int32_t y=0,y0=0;
  for(int block=0;block<64;block++){
    int32_t gg[6]={(block%2?3:1)<<20,1<<24};
    int32_t dg[6]={(block%2?-1:1)*32768};
CPP
sed -n '410,423p' "$src"
cat <<'CPP'
      for(int i=0;i<2;i++) op[i].phase+=op[i].freq;
      for(int i=0;i<5;i++)
        z[i]+=double(out)*std::polar(1.,-2*M_PI*bins[i]*(block*N+s)/4096);
    }
  }
  double power=0;
  for(int i: {0,1,3,4}) power+=std::norm(z[i]);
  printf("%.10f\n",10*std::log10(power/std::norm(z[2])));
}
CPP
} | g++ -O2 -std=c++17 -x c++ - -o build/luthier2/AIR09/probe
build/luthier2/AIR09/probe
```

## Replay

Use fresh paths for the Luthier reports.

```sh
python scripts/instrument_study.py luthier feedback-study --output build/luthier2/AIR09/before.json
python scripts/instrument_study.py luthier feedback-study --baseline build/luthier2/AIR09/before.json --output build/luthier2/AIR09/after.json
```

Baseline SHA-256 `3706bd297785b600991268f40ce4d72f584b2e60520e00e91de6a443fe56383f`. Paired SHA-256 `cbf7771d19df31c62f1213fc643332a49aaeedb18ef4cb1ff7a1b30533612ce9`.
