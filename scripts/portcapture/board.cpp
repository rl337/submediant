// Raw simultaneous observations, no changes to the pinned host.
#include "board.hpp"
#include "team.hpp"
#include <cstdio>
using namespace grand::detail;
int main() {
    Team team;
    for (int note: {40,64,82}) for (float slope: {1.f,.45f}) {
        Board board(48000,slope,0,false,false,.20);
        const auto port=board.bridge(note,0,48000);
        for (int n=0; n<8448; ++n) {
            const float kick=n==0 ? .001f : 0;
            float velocity=0;
            Stereo raw{}, reflected{};
            if (n<8192) {
                board.apply(port,kick);
                board.prepare();
                for (int part=0; part<Board::partitions; ++part)
                    board.advance(part,false);
                raw=board.finish(nullptr,reflected,team);
                velocity=port.a*board.velocity[port.first]+port.b*board.velocity[port.first+1];
            }
            const Stereo out=board.microphone(raw);
            const float row[]={kick,velocity,raw.l,raw.r,out.l,out.r};
            if (fwrite(row,sizeof(float),6,stdout)!=6) return 1;
        }
    }
}
