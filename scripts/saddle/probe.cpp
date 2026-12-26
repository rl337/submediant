#include <cstdio>
#include <cstdlib>
#include "guitar.h"

int main(int argc, char** argv) {
    if (argc!=4) return 1;
    int string=std::atoi(argv[1])-1, fret=std::atoi(argv[2]), distance=std::atoi(argv[3]);
    if(string<0||string>=6||fret<0||fret>19||distance<1) return 2;
    pajupilli::Guitar guitar(48000);
    if (fret) guitar.fret(string, fret);
    guitar.pluck(string, .001, distance*.001, 1., .3);
    auto& state=guitar.str_[string];
    std::fprintf(stderr,"%d %d %d %.17g %.17g %.17g %.17g\n",string+1,state.fret,distance,
                 guitar.spec().str[string].f0,guitar.spec().scale,state.len,state.fromBridge);
    for(int i=0;i<48000;i++) {
        float y=guitar.sample();
        if(std::fwrite(&y,sizeof(float),1,stdout)!=1) return 3;
    }
}
