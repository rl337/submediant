// Private measurement host. The pinned implementations are read at build time.
#include <cmath>
#include <cstdio>
#include <tuple>
#include <array>
#include <algorithm>
#include <chowdsp_wdf/chowdsp_wdf.h>
#define JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR(x)
namespace juce { template<class T> struct MathConstants { static constexpr T twoPi = 6.283185307179586; }; }
#include "hat.h"

void ports(int scenario, int mode, std::array<int,3> order) {
    wdft::ResistorT<double> a{1000}, b{2000};
    wdft::CapacitorT<double> c{1e-8,48000};
    wdft::WDFSeriesT<double,decltype(a),decltype(b)> pair{a,b};
    wdft::WDFSeriesT<double,decltype(pair),decltype(c)> total{pair,c};
    wdft::IdealVoltageSourceT<double,decltype(total)> drive{total};
    double capacitance = scenario ? 4.7e-9 : 22e-9;
    auto update = [&] {
        for (auto k : order) {
            if (k==0) a.setResistanceValue(scenario ? 330 : 2000);
            if (k==1) b.setResistanceValue(scenario ? 820 : 500);
            if (k==2) c.setCapacitanceValue(capacitance);
        }
    };
    int frame = 0;
    for (double v : {1., .5, 0., -.375, 0., 0., 0., 0.}) {
        if (frame==3) {
            if (!mode) update();
            else {
                {wdft::ScopedDeferImpedancePropagation hold(a,b,c); update();}
                if (mode==1) pair.propagateImpedanceChange();
            }
        }
        drive.setVoltage(-v);
        drive.incident(total.reflected());
        total.incident(drive.reflected());
        auto voltage=wdft::voltage<double>(c);
        printf("port %d %d %d%d%d %d %.17g %.17g %.17g %.17g %.17g\n",scenario,mode,order[0],order[1],order[2],frame,
               pair.wdf.R,total.wdf.R,c.wdf.a,c.wdf.b,0.5*(frame<3 ? 1e-8 : capacitance)*voltage*voltage);
        ++frame;
    }
}

struct FloatVectorOperations {
    static void negate(float* out,float* in,int n){ for(int i=0;i<n;i++) out[i]=-in[i]; }
    static void add(float* x,float a,int n){ for(int i=0;i<n;i++) x[i]+=a; }
};
struct Table {
    float nodes[1024];
    template<class F> void initialise(F f,float low,float high,int n){
        for (int i=0;i<n;i++) nodes[i]=f(low+(high-low)*float(i)/(n-1));
    }
};
struct Scanner {
    Table tapMixTable[9];
    Scanner(){
        #include "tables.inc"
    }
    void run(int k) {
        const int numSamples=1;
        float modData01[1]={float(k)/1023};
        for(int ch=0;ch<2;ch++){
            if(ch){
                #include "invert.inc"
            }
            int node=std::lround(modData01[0]*1023);
            printf("scan %d %d",k,ch);
            for(auto& t:tapMixTable) printf(" %.17g",t.nodes[node]);
            puts("");
        }
    }
};

void hat(int axis,int gap,double pulse,int kind){
    HatResonatorWDF h;
    h.prepare(48000);
    h.setParameters(82000,680,27e-9f);
    if(axis==1) h.C4.incident(1);
    if(axis==2) h.C58.incident(1);
    if(axis==3) h.C59.incident(1);
    for(int i=0;i<(axis>=0?1:gap+16);i++){
        float x=(axis>=0 ? axis==0 : i==0 && kind!=2 ? 1 : i==gap && kind!=1 ? pulse : 0);
        auto y=h.processSample(x);
        printf("hat %d %d %.3f %d %d %.17g %.17g %.17g %.17g\n",axis,gap,pulse,kind,i,
               h.C4.wdf.a,h.C58.wdf.a,h.C59.wdf.a,y);
    }
}
int main(){
    std::array<int,3> order{0,1,2};
    do {
        for(int k:{0,1}) for (int mode:{0,1,2}) ports(k,mode,order);
    } while(std::next_permutation(order.begin(),order.end()));
    Scanner scanner;
    for(int k:{0,16,63,64,95,191,255,384,512,640,767,895,959,1023}) scanner.run(k);
    for(int axis=0;axis<4;axis++) hat(axis,0,0,0);
    for(int gap:{3,11,23}) for(double pulse:{-.375,.625}) for(int kind:{0,1,2}) hat(-1,gap,pulse,kind);
}
