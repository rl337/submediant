#include <stdio.h>
#include <stdlib.h>
#include "kalimba.c"

int main(int argc, char **argv) {
    if (argc != 2) return 1;
    km_init();
    par[P_BODY] = BODY_BOX;
    par[P_WAH] = atoi(argv[1]);
    knob_now = par[P_WAH] * .01f;
    body_coefs();
    muf_gain = muf_g;
    for (int i = 0; i < 2048; i += 8) {
        if (fread(mono, sizeof(float), 8, stdin) != 8) return 1;
        for (int j = 0; j < 8; ++j) mixl[j] = mixr[j] = mono[j];
        render_body(8);
        if (fwrite(mixl, sizeof(float), 8, stdout) != 8) return 1;
    }
}
