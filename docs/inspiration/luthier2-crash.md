# HIT09 — Does high-band energy build after release?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

## Frozen question

In the pinned [NESS modal plate](https://github.com/Edinburgh-Acoustics-and-Audio-Group/ness/blob/14c7b47e4cb32eda09bc75ad938cff90d5ff245b/src/ModalPlate.cpp#L1120-L1184), can a local nonlinear integrator recover the rise of the third-mode energy after an initial velocity in the first mode? Use a rectangular three-mode reduction. Keep all residual noise off. Test initial generalized speeds of 0.2 and 0.7 per second. Pilot speeds of 0.1 and 0.6 were used only to establish the fixture.

Freeze a linear independent-mode comparator with energy confined to the seeded mode. Measure third-mode quadratic energy divided by initial energy in 30 consecutive 5 ms means from release. Compare NESS at 96, 192 and 384 kHz, preserving the same three modes. Require the final relative curve change below 1%, smaller than at the prior refinement, exact silence of the antisymmetric second mode and a nonzero, delayed maximum in the stronger case. Otherwise declare the fixture inconclusive. Use the finest grid as target.

For each case require at least 25% lower RMS error than linear, the maximum in the same or an adjacent bin, and no single-step total energy growth above 1e−10 of initial energy. Use 96 kHz fourth-order Runge–Kutta in the local trial. Include nonlinear strain energy when checking passivity. A missing or incompatible fixture leaves the result inconclusive. No retuning after inspection.

## Outcome

**Verified on a temporally refined three-mode NESS plate.** The stronger case reached its largest observed upper-mode fraction in the last 5 ms bin, so the time of a subsequent maximum is unknown. Both predicted maxima fell in the target bin. Total energy decreased at every step. Disabling nonlinear force in the injected control restored zero transfer.

| Initial speed | 96→192 kHz relative change | 192→384 kHz relative change | Linear RMS | Trial RMS | Target maximum and interval |
|---|---|---|---|---|---|
| 0.2 | 0.001078 | 0.000301 | 0.008292 | 0.00000232 | 2.019% at 25–30 ms |
| 0.7 | 0.001246 | 0.000348 | 0.031634 | 0.00001325 | 8.559% at 145–150 ms |

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_crash_study.py) uses the University of Edinburgh [NESS](luthier2-sources.md#ness) simulator at the linked revision under MIT. All benchmark observations were generated locally. The plate is simply supported, 200 by 108 mm and 0.5 mm thick with Young's modulus 200 GPa, Poisson ratio 0.3 and density 7800 kg/m³. Retain three transverse modes by initializing at 1300 Hz, then recompute time-step coefficients at each test rate with the modal inventory fixed. Reflection symmetry leaves the second mode exactly at rest. Use angular frequencies and viscous loss coefficients from the simulator. Initialize the previous displacement using second-order Taylor expansion at release. Use centered velocities in the reference. The force probes use a separate static state, cleared before measuring any trajectory.

The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_crash_trial.py) independently integrates two active generalized coordinates. Evaluate the reference cubic restoring forces at (1,0), (1,1), (1,2), (1,3). Interpolate cubic coefficients and check equality of mixed derivatives before integrating the gradient to a homogeneous quartic potential. Total energy is the sum of quadratic kinetic, linear elastic and quartic terms. Unit modal mass cancels in all ratios. This tests dynamics given measured force coefficients from the same geometry. It cannot establish a full cymbal spectrum, a spatially converged plate or improved equipment playback.

**Retest trigger.** Once the platform has a spatially refinable nonlinear plate and calibrated strike footprint, repeat with increasing transverse and stress-mode counts, center and edge excitation, and a longer observation window. Keep fixed physical band edges and match input energy and duration. Preserve this result as the reduced benchmark.

## Replay

The baseline verifies the external table digest and compares refinement levels. The paired report requires the exact baseline.

```sh
python scripts/instrument_study.py luthier crash-study --output build/luthier2/HIT09/before.json
python scripts/instrument_study.py luthier crash-study --baseline build/luthier2/HIT09/before.json --output build/luthier2/HIT09/after.json
```

Baseline SHA-256 `a07bbf5a14159e06acb53033a9d4f5e875527c2593a99f23b8186fb1c02cf99b`. Paired SHA-256 `233bb1308273309ec96a69e318e335dacdfd0d8c7b48e389cda8585ac85fb9da`.

## Recreate the scalar fixture

Set NESS to an absolute pinned checkout. In an empty directory save this local diagnostic as check.cpp. No source edits or saved simulator states are required. The three frequency/loss pairs precede four restoring-force triples. Each remaining row contains the integration rate, initial speed, 30 mean fractions and largest absolute second-mode displacement.

```cpp
#include "GlobalSettings.h"
#include "ModalPlate.h"
#include <cstdio>
#include <cmath>
void getCacheDirectory(char* s,int){s[0]=0;}
struct Probe: ModalPlate {
 Probe():ModalPlate("probe",5,.2,.108,.0005,.3,2e11,7800,1,9){}
 void measure(int fs,double v){
  delete[] ov; instr_def(fs);
  if (DIM!=3) std::abort();
  if(fs==96000 && v==.2) {
   for(int i=0;i<3;i++) printf("%.12g %.12g\n",ov[3*i],(C[i]/fs-fs)*2);
   for(int j=0;j<=3;j++){
    u1[0]=1;u1[2]=j;
    runTimestep(0);
    printf("%.12g %.12g %.12g\n",G[0]*C[0],G[1]*C[1],G[2]*C[2]);
   }
  }
  for(int i=0;i<DIM;i++) u1[i]=u2[i]=0;
  u2[0]=-v/fs-5*v/fs/fs;
  double sum=0,other=0;
  printf("%d %.1f",fs,v);
  for(int i=0;i<fs*15/100;i++){
   runTimestep(i);
   double vel=(u[2]-u2[2])*fs/2;
   sum+=(vel*vel+ov[6]*ov[6]*u1[2]*u1[2])/(v*v);
   other=std::max(other,std::abs(u1[1]));
   if((i+1)%(fs/200)==0){printf(" %.10g",sum*200/fs);sum=0;}
   swapBuffers(i);
  }
  printf(" %.6g\n",other);
 }
};
int main(){
 auto g=GlobalSettings::getInstance();
 g->setSampleRate(1300);g->setAVXEnabled(false);
 Probe p;
 for(double v:{.2,.7})for(int fs:{96000,192000,384000})p.measure(fs,v);
}
```

Use Bash, Linux and GCC 14.2. Floating point changes require requalification of the reference.

```sh
s="$NESS/src"
g++ -O2 -std=c++14 -ffunction-sections -fdata-sections -I"$s" -I"$s/lib" -c "$s"/{ModalPlate,Component,Logger,SettingsManager,GlobalSettings,MathUtil,Input,Task,TaskWholeComponent,TaskModalPlateEnd,TaskModalPlateRow}.cpp check.cpp
g++ *.o -Wl,--gc-sections -o check
./check | sha256sum
```

Expected SHA-256 `14f458d61be1abb4cc967ebcc7dc2ce5eb5747b69c09550c70d87dc46d253e8a`.
