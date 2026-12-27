// Standalone, unmodified DSP only. Build with GCC -fno-access-control.
#include "AulosEngine.h"
#include <cstdio>
#include <cstdlib>

int main(int argc, char** argv) {
    if (argc != 2) return 1;
    int gap = std::atoi(argv[1]);
    AulosEngine engine;
    AulosVoice pipe;
    pipe.init(48000);
    pipe.a_reedMorph = 1;
    pipe.a_noise = 0;
    pipe.a_bore = 0;
    pipe.a_tone = .5;
    for (int i = 0; i < 1536 + gap; ++i) {
        float v = engine.processVoice(pipe, 48000, i < 1024 || i >= 1024+gap,
                                      .75f, 32.f, 512.f, 0.f, 0.f, 250.f, 250.f,
                                      0.f, .8f, .95f, 0.f, false, 0.f);
        float samples[] = {v, pipe.breathOut, pipe.safetyRMS, pipe.startupGain,
                           pipe.bellLowpassZ1};
        if (std::fwrite(samples, sizeof(float), 5, stdout) != 5) return 2;
    }
}
