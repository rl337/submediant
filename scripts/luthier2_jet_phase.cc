// RE18 and RE19. Same controls and crossings as RE14 and RE15.
#include "capture.inc"
#include "luthier2_jet_quadrature.h"

int main() {
  int aim, seed, fresh;
  double ramp;
  bool first=true;
  std::puts("[");
  while (std::scanf("%d%d%lf%d",&aim,&seed,&ramp,&fresh)==4) {
    Attack dry, wet;
    capture(dry,0,aim,seed,ramp);
    capture(wet,4,aim,seed,ramp);
    if (dry.pressure!=wet.pressure) throw std::runtime_error("Unpaired pressure");
    if (!first) std::puts(",");
    first=false;
    std::printf("[%d,%d,%.2f,",aim,seed,ramp);
    quadrature(dry.prefix,wet.prefix);
    if (fresh) {
      std::printf(",");
      measure(dry.pressure,true);
      std::printf(",");
      measure(dry.output,false);
      std::printf(",");
      measure(wet.output,false);
    }
    std::printf("]");
  }
  std::puts("\n]");
}
