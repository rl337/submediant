#include "GayageumString.h"
#include <cstdio>

int main() {
    for (bool gradual : {false, true}) {
        G1GayageumString strings[2];
        float slopes[] = {132, 165};
        float positions[] = {.55f, .82f};
        for (int i = 0; i < 2; ++i) {
            auto &s = strings[i];
            s.prepare(44100);
            s.setFrequency(220);
            s.setAnjokSlope(slopes[i]);
            s.setExcitationBlend(0);
            s.trigger(.5);
        }
        for (int t = 0; t < 6144; ++t) {
            for (int i = 0; i < 2; ++i) {
                auto &s = strings[i];
                if (t == 1024*(i+1)) {
                    if (gradual) s.setAnjokPosition(positions[i]);
                    else s.setFrequency(slopes[i]/positions[i]);
                }
                float v = s.processSample(0);
                if (fwrite(&v, sizeof(v), 1, stdout) != 1) return 1;
            }
        }
    }
}
