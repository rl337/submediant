#include "ModalStiffStringProcessor.h"
#include <cstdio>
int main() {
    for (float position : {.13f, .215f}) {
        ModalStiffStringProcessor core(48000, Global::Strings::kpCelloA3);
        std::fprintf(stderr, "modes %d\n", core.GetModesNumber());
        core.SetGain(1);
        core.SetInputPos(position);
        core.SetReadPos(.37f);
        core.SetBowPressure(2);
        core.SetBowSpeed(.085f);
        core.SetPlayState(true);
        for (int i=0;i<2048;i++) {
            core.ComputeState();
            auto displacement = core.ReadOutput();
            std::fwrite(&displacement,sizeof(float),1,stdout);
        }
    }
}
