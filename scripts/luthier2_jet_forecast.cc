// RE14 and RE15. Compile against a temporary instrumented Pajupilli checkout.
#include "flute.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <stdexcept>

namespace {
constexpr int width=48, cutoff=6*width, count=300*width;
using Trace = std::array<double,count>;
struct Attack {
  Trace pressure{}, output{};
  std::array<double,cutoff> prefix{};
};
int calls;
Attack* active;

void capture(Attack& a, int hiss, int aim, int seed, double ramp) {
  calls=0;
  active=&a;
  setenv("PJ_EDGE", hiss ? "4" : "0", 1);
  auto f=std::make_unique<pajupilli::Flute>();
  if (f->fs()!=48000) throw std::runtime_error("Unexpected rate");
  f->seed(seed);
  f->setHoles("ooooooooooooooooo");
  f->startFresh();
  pajupilli::Embouchure e;
  e.jetLen=.006;
  e.y0=aim*1e-6;
  e.tongue=1;
  for (int i=0;i<count;++i) {
    if (i%24==0) {
      e.lung=500*std::min(1., double(i)/(ramp*width));
      f->setEmbouchure(e);
    }
    float out;
    f->process(&out,1);
    if (calls!=i+1) throw std::runtime_error("Unsynchronized jet");
    a.output[i]=out;
    a.pressure[i]=f->windowPressure();
  }
  active=nullptr;
}

#include "crossings.inc"

void pair(int aim, int seed, double ramp) {
  Attack dry, wet;
  capture(dry,0,aim,seed,ramp);
  capture(wet,4,aim,seed,ramp);
  if (dry.pressure!=wet.pressure) throw std::runtime_error("Unpaired pressure");
  std::printf("[%d,%d,%.1f,[",aim,seed,ramp);
  for (int j=0;j<cutoff;j+=width) {
    double sum=0,power=0;
    long double mean=0,second=0;
    for (int i=j;i<j+width;++i) {
      sum+=dry.prefix[i];
      power+=dry.prefix[i]*dry.prefix[i];
      mean+=wet.prefix[i]/(long double)width;
      second+=wet.prefix[i]*(long double)wet.prefix[i]/width;
    }
    std::printf("%s[%.17g,%.17g,%.17g,%.17g]",j?",":"",sum,power,double(mean),double(std::sqrt(second)));
  }
  std::printf("],");
  measure(dry.pressure,true);
  std::printf(",");
  measure(dry.output,false);
  std::printf(",");
  measure(wet.output,false);
  std::printf("]");
}
}

namespace pajupilli {
void observeJet(double velocity) {
  if (calls<cutoff) active->prefix.at(calls)=velocity;
  ++calls;
}
}

int main() {
  bool first=true;
  auto run=[&](int origin, auto ramps) {
    for (int aim : {0,100}) for (double ramp : ramps) for (int seed=origin; seed<origin+64; ++seed) {
      if (!first) std::puts(",");
      first=false;
      pair(aim,seed,ramp);
    }
  };
  std::puts("[");
  run(1101,std::array{18.5,26.5,34.5,42.5,50.5});
  run(1201,std::array{16.5,24.5,32.5,40.5,48.5,56.5});
  std::puts("\n]");
}
