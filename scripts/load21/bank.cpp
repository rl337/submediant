#include "WaveguideKernel.h"
#include <array>
#include <iostream>
#include <iomanip>
using namespace resonarium::waveguide;

int main() {
    std::cout << std::setprecision(10);
    for (int size : {32,128}) for (int mute=0; mute<3; ++mute) {
        WaveguideKernel kernel;
        if (!kernel.prepare(48000,size)) return 1;
        WaveguideControlFrame controls;
        controls.soloResonator=0;
        for(int offset=0;offset<1536;offset+=size) {
            for(int i=0;i<4;++i) {
                auto& lane=controls.lanes[i];
                lane.enabled=true;
                lane.frequencyHz=i<2?440:660;
                lane.gain=offset>=256 && offset<768 && i/2<mute ? 0 : 1;
            }
            kernel.update(controls,size);
            if(!offset) {
                auto& c=kernel.getControlCache().lanes[0];
                std::cout<<c.delaySamples<<" "<<c.decayCoefficient<<" "
                         <<c.loopFilter.outputGain<<" "<<c.postFilter.outputGain;
            }
            float pulse[128]={}, scratch[2][128]={}, out[2][128]={}, solo[128]={};
            if(!offset) pulse[0]=1;
            WaveguideProcessView view;
            view.exciter={pulse,pulse};
            view.bankInput={scratch[0],scratch[1]};
            view.output={out[0],out[1]};
            view.solo={solo,nullptr};
            view.numSamples=size;
            kernel.process(view);
            for(int i=0;i<size;++i) std::cout<<" "<<solo[i];
        }
        std::cout<<"\n";
    }
}
