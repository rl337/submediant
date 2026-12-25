// RE04. Build against the pinned Pajupilli checkout in luthier2-envelope.md.
// Export scalar calibration and timing observations only.
#include "flute.h"
#include "vmath.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <stdexcept>

namespace {
constexpr int frames = 48, duration = 300, tail = 100;
using Energy = std::array<double, duration>;

int crossing(const Energy& energy, double fraction) {
  double late = 0;
  for (int i = duration-tail; i < duration; ++i) late += energy[i]/tail;
  if (!(late > 0)) return -1;
  int run = 0;
  for (int i = 0; i < duration; ++i) {
    run = energy[i] > late*fraction*fraction ? run+1 : 0;
    if (run == 3) return i-2;
  }
  return -1;
}

void capture(int hiss, int aim, int seed, int ramp, int mm) {
  setenv("PJ_EDGE", hiss ? "4" : "0", 1);
  auto f = std::make_unique<pajupilli::Flute>();
  if (f->fs() != 48000) throw std::runtime_error("Unexpected sample rate");
  f->seed(seed);
  f->setHoles("ooooooooooooooooo");
  f->startFresh();
  pajupilli::Embouchure e;
  e.jetLen = mm*.001;
  e.y0 = aim*1e-6;
  e.tongue = 1;
  double offset = -e.y0/(.4*e.lipH+.1*e.jetLen);
  auto probe = [&](double x) {
    return pajupilli::fastTanh(offset+x)-pajupilli::fastTanh(offset);
  };
  Energy output{}, pressure{};
  std::array<float, frames*duration> y{};
  double speed = 0;
  for (int ms = 0; ms < duration; ++ms) {
    double mean = 0, sum = 0;
    for (int j = 0; j < frames; ++j) {
      int i = ms*frames+j;
      if (i % 24 == 0) {
        e.lung = 500*std::min(1., double(i)/(ramp*frames));
        f->setEmbouchure(e);
      }
      f->process(&y[i], 1);
      if (i+1 == ramp*frames/2) speed = f->jetVelocity();
      output[ms] += double(y[i])*y[i];
      double p = f->windowPressure();
      double delta = p-mean;
      mean += delta/(j+1);
      sum += delta*(p-mean);
    }
    pressure[ms] = sum;
  }
  double best = 0;
  int peak = 0;
  for (int hz = 100; hz <= 3000; hz += 10) {
    double a = 0, b = 0;
    for (int i = (duration-tail)*frames; i < duration*frames; ++i) {
      double phase = 2*std::acos(-1.)*hz*i/48000;
      a += y[i]*std::cos(phase);
      b += y[i]*std::sin(phase);
    }
    if (a*a+b*b > best) { best = a*a+b*b; peak = hz; }
  }
  std::printf("[%d,%d,%d,%d,%d,%.8f,%d,%d,%d,%d,%.12f,%.12f]",
              hiss, aim, seed, ramp, mm, speed, crossing(output,.1), peak,
              crossing(pressure,.01), crossing(pressure,.1), probe(.5), probe(-.5));
}
}  // namespace

int main() {
  bool first = true;
  std::puts("[");
  for (int hiss : {4, 0})
    for (int aim : {0, 100})
      for (int seed : {17, 29})
        for (int ramp : {8, 60, 18, 32, 46})
          for (int mm : {6, 10}) {
            if (seed != 17 && (ramp == 8 || ramp == 60)) continue;
            if (!first) std::puts(",");
            first = false;
            capture(hiss, aim, seed, ramp, mm);
          }
  std::puts("\n]");
}
