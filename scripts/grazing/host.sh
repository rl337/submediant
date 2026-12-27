set -eu
base="$1"/GutterSynth
echo "e54fde992b4ed6ec161bed0b74946010d00c62b441cfcb20ff6cc065a24fd146  $base.cpp
708789eda3daf900fcb898acac924e9d61ea0129b6fff80d7b640a3f0ba08a94  $base.hpp" | sha256sum -c -
{
cat <<'CPP'
#include <cmath>
#include <array>
#include <algorithm>
#include <iomanip>
#include <iostream>
using namespace std;
#define sc_min min
#define sc_max max
double zapgremlins(double x) {return (abs(x)>1e-15 && abs(x)<1e15)?x:0;}
CPP
sed -n '16,59p' "$base.hpp"
sed -n '38,82p' "$base.cpp"
cat <<'CPP'
default: abort(); }}
int main(){
 for(double gain:{0.5,1.5,1.1}){
   GutterState s{};
   InitGutterState(s,48000);
   s.filterCount=1; s.a0[0][0]=1./3; s.a2[0][0]=-1./3; s.b2[0][0]=1./3;
   s.distortionType=DistortionType::Clipping;
   s.enableAudioInput=true; s.singleGain=gain; s.smoothing=3;
   s.c=0.25; s.gamma=0.35;
   float out1[256];
   for(int i=0;i<256;i++){
    float inputSample=i%17?0:(i%34?-1:1);
CPP
sed -n '237,273p' "$base.cpp"
echo '    float osBuffer[1]={float(s.duffX)}; int k=0;'
sed -n '281p' "$base.cpp"
echo '    s.duffX = osBuffer[0];'
sed -n '285,286p' "$base.cpp"
cat <<'CPP'
    if(!isfinite(s.duffX)||!isfinite(out1[i]))abort();
    cout<<setprecision(17)<<s.duffX<<" "<<out1[i]<<"\n";
   }
 }
}
CPP
} >unit.cpp
g++ -O2 -std=c++17 -ffp-contract=off unit.cpp -o unit
./unit >probe.txt
