#include <chrono>
#include <cstdio>
#include <memory>
#include <thread>
#include "grand-engine.h"

using namespace forte::grand;
void observe(double v,double h,double longitudinal,double output) {
    double row[]={v,h,longitudinal,output};
    std::fwrite(row,sizeof(row),1,stdout);
}
int main(){
    for(int key : {60,84}) for(double gain : {0.,1.,.37}){
        auto model=std::make_unique<GrandEngine>(48000.);
        std::vector<double> settings(p::count);
        for(int i=0;i<p::count;i++) settings[i]=kParams[i].def;
        settings[p::pickH]=gain;
        model->setParams(settings.data());
        for(int i=0; i<5000 && !model->ready(key); ++i)
            std::this_thread::sleep_for(std::chrono::milliseconds(1));
        if(!model->ready(key)) return 2;
        model->noteOn(key,.7);
        float l[128],r[128];
        for(int block=0;block<64;++block) model->process(l,r,128);
    }
}
