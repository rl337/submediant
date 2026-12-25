// XA24. Reuse XA23's prefix-only capture with two fresh instrument instances.
#include "prefix.inc"
#include "luthier2_jet_quadrature.h"

int main() {
  bool first=true;
  std::puts("[");
  for (int aim : {0,100}) for (int seed : {17,29}) for (int ramp : {8,18,32,46,60}) {
    auto dry=capture(0,aim,seed,ramp), wet=capture(4,aim,seed,ramp);
    if (!first) std::puts(",");
    first=false;
    std::printf("[%d,%d,%d,",aim,seed,ramp);
    quadrature(dry,wet);
    std::printf("]");
  }
  std::puts("\n]");
}
