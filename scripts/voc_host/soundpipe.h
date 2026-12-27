/* No glottal input. The tract needs only the sample rate. */
typedef double SPFLOAT;
typedef struct { int sr; } sp_data;
#define SP_RANDMAX 2147483647
#define SP_OK 1
static int sp_rand(sp_data *sp) { (void)sp; abort(); }
