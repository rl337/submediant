#include <cstdio>
#include "synth.h"
#include "sin.h"
#include "fm_op_kernel.h"
int main() {
    static_assert(N==64);
    Sin::init();
    constexpr int q=1<<24, depth=q*3/16;
    for (int run=0;run<2;++run) {
        int32_t state[2]={}, mod[N], output[N];
        int attack=run?ATTACK:2;
        for (int b=0;b<8;b++) {
            int start=q/2*(b<attack?b:attack)/attack;
            int end=q/2*(b+1<attack?b+1:attack)/attack;
            FmOpKernel::compute_fb(mod,b*N*(q/64),q/64,depth,depth,state,run?FB_SETTING:4,false);
            FmOpKernel::compute(output,mod,b*N*(q/128),q/128,start,end,false);
            std::fwrite(output,sizeof(int32_t),N,stdout);
        }
    }
}
