#include <stdio.h>
#include "voc.c"

int main(void) {
    const int times[] = {7, 11, 14, 14};
    sp_data sp = {48000};
    for (int i=0; i<4; ++i) {
        sp_voc voice = {0};
        sp_voc_init(&sp, &voice);
        sp_voc_set_velum(&voice, i == 3 ? .30 : .01);
        SPFLOAT *target = sp_voc_get_tract_diameters(&voice);
        target[36] = 0;
        double energy[4] = {0};
        int onset = -1;
        for (int frame=0; frame<512*(times[i]+2); ++frame) {
            SPFLOAT input = 0, out;
            if (frame == 512*times[i]) target[36] = 1.5;
            sp_voc_tract_compute(&sp, &voice, &input, &out);
            if (out != 0 && onset == -1) onset = frame;
            if (frame >= 512*(times[i]+1))
                energy[(frame%512)/128] += out*out;
        }
        printf("%d %d", times[i], onset);
        for (int n=0; n<4; ++n) printf(" %.17g", energy[n]);
        puts("");
    }
}
