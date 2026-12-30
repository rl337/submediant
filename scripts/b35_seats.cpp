// Numerical taps on an unmodified Resonant Grand Board.
#include "board.hpp"
#include "team.hpp"
#include <cstdio>
using namespace grand::detail;
int main() {
    // Mirror Piano::render on the pinned x86-64 host.
    _mm_setcsr(_mm_getcsr() | 0x8040u);
    Team team;
    for (int key : {52,69,-1,-2,-3}) for (int control : {0,1}) {
        Board board(48000,1,0,false,false,.20);
        const int pin=key>0 ? key-17 : maxPins-1-key;
        for (int n=0;n<48000;++n) {
            float j=0;
            if (!control && !n) j=.001f;
            if (control) j=n==31 ? .0003f : n==241 ? -.0007f : n==1200 ? .0002f : 0;
            board.impulse[pin]=j;
            board.prepare();
            for (int part=0;part<Board::partitions;++part) board.advance(part,false);
            Stereo reflected{};
            Stereo raw=board.finish(nullptr,reflected,team);
            auto out=board.microphone(raw);
            float v=board.velocity[pin];
            const float taps[]={j,v,raw.l,out.l};
            if (fwrite(taps,sizeof(float),4,stdout)!=4) return 1;
        }
    }
}
