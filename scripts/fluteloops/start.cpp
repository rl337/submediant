#include "flute.h"
#include <cstdio>
int main() {
    flute pipe(440, 44100);
    pipe.activate();
    for (int i = 0; i < 4096; ++i) {
        const double sample = pipe.process(44100);
        pipe.updateStates(sample);
        std::fwrite(&sample, sizeof(double), 1, stdout);
    }
}
