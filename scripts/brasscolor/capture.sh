set -eu
work=$1
header=$2
mkdir -p "$work"
echo '#include <array>' >"$work/br_params.h"
cp "$header" "$work/br_engine.h"
{
cat <<'CPP'
#include <cstdio>
#include "br_engine.h"
using namespace br;
int main(){
    struct {float flare=.75f, drive=.2f; bool bBend=false; float bDiode=0;} c;
    float input[4096];
    if(fread(input,sizeof(float),4096,stdin)!=4096)return 1;
    float bellHp=0;
    for(float boreIn:input){
CPP
sed -n '782,784p' "$header"
cat <<'CPP'
        fwrite(&horn,sizeof(float),1,stdout);
    }
    for(float level:{.2f,.8f,.5f}){
        c.drive=level;
        Svf diode;
        diode.set(3800.f,1.4f,48000.f);
        for(float horn:input){
CPP
sed -n '813,814p;821,824p' "$header"
cat <<'CPP'
            fwrite(&sLp,sizeof(float),1,stdout);
        }
    }
}
CPP
} >"$work/probe.cpp"
g++ -std=c++17 -O2 -ffp-contract=off "$work/probe.cpp" -o "$work/probe"
