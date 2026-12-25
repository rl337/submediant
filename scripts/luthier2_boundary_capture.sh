#!/usr/bin/env bash
# Private fixtures from pinned STK, PeakPickingTools and calcimp-R source trees.
set -euo pipefail
umask 077
stk=${1:?STK checkout}
peak=${2:?PeakPickingTools checkout}
calc=${3:?calcimp-R checkout}
out=${4:?fresh output directory}
test "$(git -C "$stk" rev-parse HEAD)" = 6aacd357d76250bb7da2b1ddf675651828784bbc
test "$(git -C "$peak" rev-parse HEAD)" = 89485c46ae5287f5248b9983a706f129877a24b0
test "$(git -C "$calc" rev-parse HEAD)" = 8d4b96f608fa0f7f54fd5e22381f1fccdfd2d8ae
mkdir "$out"
git -C "$stk" archive HEAD include src | tar -x -C "$out"
git -C "$peak" show HEAD:PeakPickingTools.m | sed -n '839,889p' >"$out/FindAmplitudes.m"
git -C "$calc" show HEAD:src/acoustic_constants.h >"$out/acoustic_constants.h"
git -C "$calc" show HEAD:src/zmensur.c | sed -n '1284,1331p' >"$out/boundary.h"
cat >"$out/probe.cc" <<'CPP'
#include "Bowed.h"
#include <cstdio>
struct Probe : stk::Bowed {
  void measure(int cc) {
    noteOn(240, .5);
    controlChange(4, 16);
    controlChange(2, cc);
    adsr_.setValue(1);
    for (int i=0; i<2400; ++i) {
      tick();
      printf("%.17g\n", bridgeDelay_.lastOut());
    }
  }
};
int main() {
  stk::Stk::setSampleRate(24000);
  for (int cc : {32,64,96}) Probe().measure(cc);
}
CPP
cat >"$out/loads.c" <<'C'
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <complex.h>
#include "acoustic_constants.h"
#define PI M_PI
#define PI2 (2*M_PI)
#define Rprintf printf
double struve(int order, double x) {
  double term=2*x*x/(3*M_PI), sum=term;
  for(int k=1;k<=20;k++){
    term*=-x*x/((2*k+1)*(2*k+3));
    sum+=term;
  }
  return sum;
}
#include "boundary.h"
int main(void){
  acoustic_constants ac={.c0=344, .rhoc0=1.2*344};
  double freqs[]={250,1000,2500};
  for(int mode=NONE;mode<=BUFFLE;mode++)for(int j=0;j<3;j++){
    ac.rad_calc=mode;
    double complex z=0;
    rad_imp(freqs[j],.02,&z,&ac);
    printf("%.17g %.17g\n",creal(z),cimag(z));
  }
}
C
cat >"$out/doublets.m" <<'MAT'
global s
s.freq=350:475;
s.select=true(size(s.freq));
s.modesC=true;
w=2i*pi*s.freq;
for upper=[410,424]
  p=2*pi*[400,upper];
  d=[.01,.012];
  s.Ze=(2*w+400)./(w.^2+2*d(1)*p(1)*w+p(1)^2)+(1.5*w-200)./(w.^2+2*d(2)*p(2)*w+p(2)^2);
  [res,a,b]=FindAmplitudes(p,d);
  for k=1:2
    pole=p(k)*(-d(k)+1i*sqrt(1-d(k)^2));
    r=(a(k)*pole+b(k))/(2i*imag(pole));
    f=round(p(k)/(2*pi))+(-4:4);
    v=2i*pi*f;
    [~,idx]=max(abs((a(k)*v+b(k))./(v.^2+2*d(k)*p(k)*v+p(k)^2)));
    printf("%d %.17g %.17g\n",f(idx),real(r),imag(r));
  end
end
MAT
cd "$out"
g++ -std=c++17 -O2 -Iinclude probe.cc src/{Bowed,Stk,DelayL,OnePole,BiQuad,ADSR,SineWave}.cpp -o probe
gcc -O2 loads.c -lm -o loads
for pass in original repeat; do
  mkdir "$pass"
  ./probe >"$pass/bridge"
  ./loads >"$pass/loads"
  octave-cli -qf doublets.m >"$pass/doublets"
done
for key in bridge loads doublets; do cmp original/"$key" repeat/"$key"; sha256sum original/"$key"; done
