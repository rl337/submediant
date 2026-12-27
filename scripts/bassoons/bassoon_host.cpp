// Original isolated host for an external MIT Breathz engine, see the IR75 study.
#include "bz_engine.h"
#include <cstdio>
#include <cstdlib>
int main(int argc, char** argv) {
    if (argc != 2) return 2;
    bz::Voice v;
    bz::Tube t;
    bz::Drive d{};
    t.lenA=400;
    d.driver=bz::kDouble; d.body=bz::kTaper; d.bore=true;
    d.loopGain=.982f; d.lpK=.6f;
    d.emb=.48f; d.bright=.70f; d.slope0=.56f;
    d.outGain=1.35f; d.trim=1;
    d.qK=1-std::exp(-bz::kTwoPi*180/48000);
    auto filter=[](float hz, float damping, float& a, float& b, float& c) {
        float w=std::tan(bz::kPi*hz/48000);
        a=1/(1+w*(w+damping)); b=w*a; c=w*b;
    };
    filter(1490,.45f,d.formA1,d.formA2,d.formA3);
    d.formG=.3645f;
    auto body=bz::kBore[bz::kTaper-bz::kOpen];
    filter(std::atof(argv[1]),body.k1,d.r1A1,d.r1A2,d.r1A3);
    filter(body.f2,body.k2,d.r2A1,d.r2A2,d.r2A3);
    d.r1G=body.k1*body.g1; d.r2G=body.k2*body.g2;
    d.even=body.even; d.topOn=true;
    filter(480*(.55f+.75f*d.bright),1.25f,d.tA1,d.tA2,d.tA3);
    for(int i=0;i<4096;i++) {
        float y=v.run(t,d,.78f);
        float pair[]={t.dcy,y};
        if (std::fwrite(pair,sizeof(float),2,stdout)!=2) return 1;
    }
}
