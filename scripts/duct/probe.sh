#!/usr/bin/env bash
# RE32. From the project root, set PJ to the pinned Pajupilli checkout.
# Reuse the historical attack controller and crossing measurement, tapping
# the same jet velocity and midpoint pressure contribution as XA25.
set -euo pipefail
out=${1:?fresh output directory required}
keys=${2:?expected lines of aim_um seed ramp_ms fresh}
mkdir -p "$out"
mkdir "$out/src"
rev=066976b4340ef19eb4c53dccdb098b36f41644bf
git -C "$PJ" ls-tree "$rev:src" | while read -r mode kind hash name; do
  if [[ "$kind" == blob ]]; then
    cp "$PJ/src/$name" "$out/src/$name"
    test "$(git hash-object "$out/src/$name")" = "$hash"
  fi
done
sed -e '15a void tap(double,double,double,double,double);' \
    -e '811a tap(turb,bore_.s.u()[ec_],bore_.interfaceArea(ec_),bore_.s.p()[ec_+1],bore_.s.p()[ec_]);' \
    "$out/src/flute.cc" >"$out/instrumented.cc"
base=dec7828bb17822aa3d16089fbd4f3302c4fe4e70
git show "$base:scripts/luthier2_jet_forecast.cc" | sed -e '/^#include "crossings.inc"/,$d' \
    -e 's/std::array<double,cutoff> prefix{}/std::array<double,cutoff> jet{}, incoming{}, balance{}, next{}/' >"$out/host.cc"
git show "$base:scripts/luthier2_lag_reference.cc" | sed -n '/^void measure(/,/^}/p' >>"$out/host.cc"
cat >>"$out/host.cc" <<'CPP'
using Prefix = std::array<double,cutoff>;
const long double omega = 2*std::acos(-1.L)*1310/48000;

}

namespace pajupilli {
void tap(double jet,double incoming,double load,double old,double next) {
  const int i=calls++;
  if (i>=cutoff) return;
  active->jet[i]=load;
  active->incoming[i]=incoming;
  active->balance[i]=old;
  active->next[i]=next;
}
}

int main() {
  int aim, seed, fresh;
  double ramp;
  bool first=true;
  std::puts("[");
  int fields;
  while ((fields=std::scanf("%d%d%lf%d",&aim,&seed,&ramp,&fresh))==4) {
    if (!(ramp>0 && std::isfinite(ramp)) || (fresh!=0 && fresh!=1))
      throw std::runtime_error("Invalid control");
    Attack dry, wet;
    capture(dry,0,aim,seed,ramp);
    capture(wet,4,aim,seed,ramp);
    if (dry.pressure!=wet.pressure || dry.jet!=wet.jet || dry.incoming!=wet.incoming || dry.balance!=wet.balance)
      throw std::runtime_error("Unpaired attacks");
    double residual=0;
    for (int i=0;i<cutoff;++i) {
      if (float(dry.next[i])!=dry.pressure[i] || !std::isfinite(dry.balance[i]))
        throw std::runtime_error("Wrong pressure tap");
      residual=std::max(residual,std::abs(dry.incoming[i]-wet.balance[i]));
    }
    std::printf("%s[%d,%d,%.17g",first?"":",\n",aim,seed,ramp);
    first=false;
    std::printf(",%.17g,[",dry.jet[0]);
    for(int i=0;i<cutoff;++i)
      std::printf("%s[%.17g,%.17g,%.17g]",i?",":"",dry.next[i],dry.balance[i],dry.incoming[i]);
    std::printf("]");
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
  if (fields!=EOF || first) throw std::runtime_error("Malformed or empty keys");
  std::puts("\n]");
}
CPP
g++ -std=c++17 -O2 -ffunction-sections -fdata-sections -I"$out/src" "$out/host.cc" "$out/instrumented.cc" "$out"/src/{tube,bore,designs,instruments}.cc -Wl,--gc-sections -o "$out/probe"
env -i "$out/probe" <"$keys" >"$out/observations.json" &
pid=$!
env -i "$out/probe" <"$keys" >"$out/repeat.json"
wait "$pid"
cmp "$out/observations.json" "$out/repeat.json"
sha256sum "$keys" "$out"/{observations.json,repeat.json,host.cc,instrumented.cc}
