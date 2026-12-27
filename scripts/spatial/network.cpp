// Build with NESS sources at 14c7b47e4cb32eda09bc75ad938cff90d5ff245b.
#include "GuitarString.h"
#include "ConnectionZero.h"
#include "GlobalSettings.h"
#include <cstdio>

int main() {
    auto settings = GlobalSettings::getInstance();
    settings->setSampleRate(24000);
    settings->setLossMode(0);
    for(double end : {.32, .56, .18}) {
        GuitarString a("a",.65,2e11,70,.0003,7850,10,10);
        GuitarString b("b",.65,2e11,70,.0003,7850,10,10);
        a.setBarrierParams(1e6,1,0);
        a.setFingerParams(.005,2e4,1,0);
        std::vector<double> t{0,384./24000}, x{.32,end}, f{1,1};
        a.addFinger(0,0,&t,&x,&f);
        ConnectionZero bridge(&a,&b,.75,0,0,.75,0,0,500,0,1);
        int count = a.getStateSize();
        fprintf(stderr, "%d points\n", count);
        for (int i=0;i<384;++i) {
            a.runTimestep(i);
            b.runTimestep(i);
            bridge.runTimestep(i);
            printf("%.17g %.17g %.17g\n",a.getU()[count/2], b.getU()[count/2], a.getU()[count]);
            a.swapBuffers(i);
            b.swapBuffers(i);
        }
    }
}
