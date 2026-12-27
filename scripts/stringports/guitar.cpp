#include <cstdio>
#include "guitar.h"
float externalY, externalZ, observedY, observedZ;
bool isolate;
int main(){
    for(int axis: {0,1,2}) for(float sign: {1.f,-1.f}){
        pajupilli::Guitar g(48000);
        if(g.electric())return 1;
        isolate=axis<2;
        g.bodyClick(isolate?0.f:sign*.0001f);
        for(int i=0;i<1024;i++){
            externalY=(i==0 && axis==0)?sign:0.f;
            externalZ=(i==0 && axis==1)?sign:0.f;
            float out=g.sample();
            std::printf("%.10g %.10g %.10g\n",observedY,observedZ,out);
        }
    }
}
