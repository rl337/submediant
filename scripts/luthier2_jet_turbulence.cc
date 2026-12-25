// XA23. Link only to a locally instrumented copy of the pinned flute.
#include "flute.h"
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <stdexcept>

namespace {
constexpr int width=48, length=6*width;
using Prefix = std::array<double,length>;
int calls;
Prefix samples;

Prefix capture(int hiss, int aim, int seed, int ramp) {
  calls=0;
  setenv("PJ_EDGE",hiss ? "4" : "0",1);
  auto flute=std::make_unique<pajupilli::Flute>();
  if (flute->fs()!=48000) throw std::runtime_error("Unexpected rate");
  flute->seed(seed);
  flute->setHoles("ooooooooooooooooo");
  flute->startFresh();
  pajupilli::Embouchure e;
  e.jetLen=.006;
  e.y0=aim*1e-6;
  e.tongue=1;
  for (int i=0;i<length;++i) {
    if (i%24==0) {
      e.lung=500*std::min(1.,double(i)/(ramp*width));
      flute->setEmbouchure(e);
    }
    float unused;
    flute->process(&unused,1);
    if (calls!=i+1) throw std::runtime_error("Unsynchronized jet");
  }
  return samples;
}
}

namespace pajupilli {
void observeJet(double velocity) {
  samples.at(calls++)=velocity;
}
}

int main() {
  int aim,seed,ramp;
  bool first=true;
  std::puts("[");
  while (std::scanf("%d%d%d",&aim,&seed,&ramp)==3) {
    auto dry=capture(0,aim,seed,ramp), wet=capture(4,aim,seed,ramp);
    if (!first) std::puts(",");
    first=false;
    std::printf("[%d,%d,%d",aim,seed,ramp);
    for (int start=0;start<length;start+=width) {
      double sum=0,power=0;
      long double mean=0,second=0;
      for (int i=start;i<start+width;++i) {
        sum+=dry[i];
        power+=dry[i]*dry[i];
        mean+=wet[i]/(long double)width;
        second+=wet[i]*(long double)wet[i]/width;
      }
      std::printf(",[%.17g,%.17g,%.17g,%.17g]",sum,power,double(mean),double(std::sqrt(second)));
    }
    std::printf("]");
  }
  std::puts("\n]");
}
