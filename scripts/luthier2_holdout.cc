// Standalone REF14 hosts for the pinned public APIs. Emit 48 kHz mono float32.
#include <cstdio>
#include <cstdlib>
#include <string>
#include "grand/piano.hpp"
#include "guitar.h"
#include "dsp/VinylEngine.h"

int main(int argc, char** argv) {
  if (argc != 4) return 2;
  const std::string kind(argv[1]);
  const int control = std::atoi(argv[2]), velocity = std::atoi(argv[3]);
  float left[48000], right[48000];
  if (kind == "piano") {
    grand::Settings settings;
    settings.room = 0;
    settings.stretch = 0;
    grand::Piano piano(settings);
    piano.noteOn(control, velocity);
    piano.render(left, right, 48000);
  } else if (kind == "pluck") {
    if (control < 1 || control > 6) return 2;
    pajupilli::Guitar guitar(48000);
    if (velocity) guitar.fret(control - 1, velocity); // Optional fret for RE22. REF14 passes zero.
    guitar.pluck(control - 1, .001, .13, 1., .3);
    for (auto& sample : left) sample = guitar.sample();
  } else if (kind == "surface") {
    dustytable::VinylEngine engine;
    engine.prepare(48000);
    dustytable::EngineParams params;
    params.rpmIndex = control;
    params.dustPerMetre = 40;
    engine.setParams(params);
    engine.setArmImmediate(true);
    float b[480], c[480], d[480], e[480];
    for (int i=0; i<100; ++i)
      engine.process(left+480*i, b, c, d, e, 480, i*.01);
  } else return 2;
  return std::fwrite(left, sizeof(float), 48000, stdout) == 48000 ? 0 : 1;
}
