// AIR02 diagnostic. Link against the pinned Pajupilli sources in luthier2-jet.md.
// Emit scalar observations only. Each instrument starts with fresh state.
#include "flute.h"
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <stdexcept>

int main() {
  constexpr int block = 48, ms = 300, tail = 100;
  for (int hiss : {4, 0}) {
    setenv("PJ_EDGE", hiss ? "4" : "0", 1);
    for (int ramp : {20, 5, 25, 50}) {
      for (int mm : {8, 6, 10}) {
        if ((ramp == 20) != (mm == 8)) continue;
        auto f = std::make_unique<pajupilli::Flute>();
        if (f->fs() != 48000) throw std::runtime_error("Unexpected sample rate");
        f->setHoles("ooooooooooooooooo");
        f->startFresh();
        pajupilli::Embouchure e;
        e.jetLen = mm * 0.001;
        e.tongue = 1;
        std::array<float, block * ms> y{};
        double energy[ms]{}, late = 0, speed = 0;
        for (int i = 0; i < ms * block; ++i) {
          if (i % 24 == 0) {
            e.lung = 500 * std::min(1., double(i) / (ramp * block));
            f->setEmbouchure(e);
          }
          f->process(&y[i], 1);
          if (i + 1 == ramp * block / 2) speed = f->jetVelocity();
          energy[i / block] += double(y[i]) * y[i];
        }
        for (int i = ms - tail; i < ms; ++i) late += energy[i] / tail;
        int onset = -1, run = 0;
        for (int i = 0; i < ms; ++i) {
          run = energy[i] > late * .01 ? run + 1 : 0;
          if (run == 3) { onset = i - 2; break; }
        }
        if (!(late > 0 && speed > 0 && onset >= 0)) throw std::runtime_error("Missing attack");
        double best = 0;
        int peak = 0;
        for (int hz = 100; hz <= 3000; hz += 10) {
          double a = 0, b = 0;
          for (int i = (ms-tail)*block; i < ms*block; ++i) {
            double phase = 2 * std::acos(-1.) * hz * i / 48000;
            a += y[i] * std::cos(phase);
            b += y[i] * std::sin(phase);
          }
          if (a*a+b*b > best) { best = a*a+b*b; peak = hz; }
        }
        std::printf("%d,%d,%d,%.8f,%d,%d\n", hiss, ramp, mm, speed, onset, peak);
      }
    }
  }
}
