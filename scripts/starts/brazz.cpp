#include <cstdio>
#include "br_engine.h"
int main(){
    for(float drive : {0.2f, 0.8f, 0.5f}) {
        std::array<float,24000> left{},right{};
        br::Voice voice;
        voice.clear(0);
        br::Ctl c;
        c.sr = 48000;
        c.drive = drive;
        c.airNoise = c.vDepth = c.vAir = c.scoop = c.fold = c.detune = c.formant = 0;
        c.bore = 0;
        br::VoiceExpr ex;
        voice.trigger(60, .8f, 0, 1, false, 0.f, 0.f, ex,c);
        for(int i=0;i<24000;i+=48) voice.render(c,ex,left.data()+i,right.data()+i,48);
        fwrite(left.data(),sizeof(float),left.size(),stdout);
    }
}
