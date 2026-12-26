#include "GayageumString.h"
#include <cstdio>
int main(){
    for(float position:{0.f,.55f,.72f}){
        G1GayageumString g;
        g.prepare(44100);
        g.setFrequency(220);
        g.setAnjokSlope(132);
        g.setExcitationBlend(0);
        g.trigger(.5);
        for(int i=0;i<8192;i++){
            if(i==1024 && position) g.setAnjokPosition(position);
            float v=g.processSample(0);
            if(fwrite(&v,sizeof(v),1,stdout)!=1) return 1;
        }
    }
}
