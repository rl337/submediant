/* Private measurement harness for the pinned setBfree source tree. */
#include "tonegen.c"
double SampleRateD = 48000;
void useMIDIControlFunction(void *p,const char *s,void (*f)(void*, unsigned char),void *d){}
void notifyControlChangeByName(void *p,const char *s,unsigned char v){}
void notifyControlChangeById(void *p,int i,unsigned char v){}

int main(int argc, char **argv) {
    if (argc != 4) return 1;
    srand(11);
    struct b_tonegen *t = allocTonegen();
    initToneGenerator(t, NULL);
    int key = atoi(argv[1]), bus = atoi(argv[2]), position = atoi(argv[3]);
    for (int i = 0; i < 9; i++) setDrawBar(t, i, i == bus ? position : 0);
    for (ListElement *e = t->keyTaper[key]; e; e = e->next) {
        if (LE_BUSNUMBER_OF(e) == bus) {
            fprintf(stderr, "%d %g\n", LE_TERMINAL_OF(e), t->drawBarGain[bus]);
        }
    }
    oscKeyOn(t, key, 255);
    float samples[BUFFER_SIZE_SAMPLES];
    for (int n = 0; n < 96000; n += BUFFER_SIZE_SAMPLES) {
        oscGenerateFragment(t, samples, BUFFER_SIZE_SAMPLES);
        fwrite(samples, sizeof(float), BUFFER_SIZE_SAMPLES, stdout);
    }
    freeToneGenerator(t);
}
