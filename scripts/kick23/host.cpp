#include <cmath>
#include <cstdio>
#include <tuple>
#include <numbers>
using Vec=float;
namespace xsimd {using std::sin; using std::cos;}
template<typename T> struct MathConstants {static constexpr T twoPi=2*std::numbers::pi_v<T>;};
struct ResonantFilter {
    float a[3], b[3], fs = 24000;
    void calcCoefs(Vec,float,float);
};
#include "calc.inc"
#include "proc.inc"

int main(){
    ResonantFilter resonator;
    resonator.calcCoefs(160,.5f,.02f);
    for(int n : {24,72,48}) for(int triangle : {0,1}) {
        float z[3]={};
        for(int i=0;i<2400;++i) {
            float x=0.f;
            if(i<n) x=triangle?2.f*(1.f-std::abs(2.f*(i+.5f)/n-1.f))/n:1.f/n;
            float sample=LinearFilterProc{}(x,resonator.b,resonator.a,z,0,0,0);
            std::fwrite(&sample,sizeof(float),1,stdout);
        }
    }
}
