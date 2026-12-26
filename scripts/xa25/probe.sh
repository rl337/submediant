#!/usr/bin/env bash
# Run at the Submediant repository root with PJ naming the Pajupilli checkout.
set -euo pipefail
out=${1:?fresh output directory required}
mkdir -p "$out"
mkdir "$out/src"
rev=066976b4340ef19eb4c53dccdb098b36f41644bf
git -C "$PJ" ls-tree "$rev:src" | while read -r mode kind hash name; do
  if [[ "$kind" == blob ]]; then
    cp "$PJ/src/$name" "$out/src/$name"
    test "$(git hash-object "$out/src/$name")" = "$hash"
  fi
done
sed -e '15a extern int condition; void tap(double,double,double,double,double,double);' \
    -e '790a const double uncut=jIn; if (condition==2) jIn=0;' \
    -e '810a tap(turb,jIn/(w*c),uncut/(w*c),x1/(w*c),pOld,2*x0-pOld);' \
    -e '821s/eq_/(condition==3 ? 0. : eq_)/' \
    -e '823s/eq_/(condition==3 ? 0. : eq_)/' \
    "$out/src/flute.cc" >"$out/instrumented.cc"
base=dec7828bb17822aa3d16089fbd4f3302c4fe4e70
git show "$base:scripts/luthier2_jet_forecast.cc" | sed -e '/^#include "crossings.inc"/,$d' \
    -e 's/std::array<double,cutoff> prefix{}/std::array<double,cutoff> jet{}, pressureIn{}, uncut{}, load{}, old{}, next{}/' \
    -e '/^namespace {$/i namespace pajupilli { int condition; }' \
    -e 's/e.lung=500/e.lung=(pajupilli::condition==1 ? 0 : 500)/' >"$out/host.cc"
git show "$base:scripts/luthier2_lag_reference.cc" | sed -n '/^void measure(/,/^  std::printf("\[");/p' | \
    sed -e 's/^void measure/int onset/' -e 's/throw std::runtime_error("Silence")/return -1/' \
    -e '/^  std::printf("\[");/d' >>"$out/host.cc"
cat >>"$out/host.cc" <<'CPP'
  for (int i=0;i<=count-3*width;++i) if (score(i)>.0025) return i;
  return -1;
}
void emit(const char* name, const std::array<double,cutoff>& signal) {
  std::printf(",\"%s\":[", name);
  bool first=true;
  for (double v:signal) {
    if (!std::isfinite(v)) throw std::runtime_error("Invalid signal");
    std::printf("%s%.17g",first?"":",",v);
    first=false;
  }
  std::printf("]");
}
}
namespace pajupilli {
void tap(double jet,double pressure,double uncut,double load,double old,double next) {
  const int i=calls++;
  if (i>=cutoff) return;
  active->jet[i]=jet;
  active->pressureIn[i]=pressure;
  active->uncut[i]=uncut;
  active->load[i]=load;
  active->old[i]=old;
  active->next[i]=next;
}
}
int main() {
  const char* labels[]={"intact","silence","open","off"};
  bool first=true;
  std::puts("[");
  for (int aim:{0,100}) for(int seed:{17,29}) for(int ramp:{8,18,32,46,60})
  for (int mode=0;mode<4;mode++) {
    pajupilli::condition=mode;
    Attack a;
    capture(a,0,aim,seed,ramp);
    for(int i=0;i<cutoff;i++)
      if (float(a.next[i])!=a.pressure[i]) throw std::runtime_error("Wrong pressure tap");
    std::printf("%s{\"aim\":%d,\"seed\":%d,\"ramp\":%d,\"condition\":\"%s\",\"pressure_onset\":%d,\"output_onset\":%d",
                first?"":",\n",aim,seed,ramp,labels[mode],onset(a.pressure,true),onset(a.output,false));
    first=false;
    emit("jet",a.jet); emit("pressure",a.pressureIn); emit("uncut",a.uncut);
    emit("load",a.load); emit("old",a.old); emit("new",a.next);
    std::printf("}");
  }
  std::puts("\n]");
}
CPP
g++ -std=c++17 -O2 -ffunction-sections -fdata-sections -I"$out/src" "$out/host.cc" "$out/instrumented.cc" "$out"/src/{tube,bore,designs,instruments}.cc -Wl,--gc-sections -o "$out/probe"
env -i "$out/probe" >"$out/observations.json"
env -i "$out/probe" >"$out/repeat.json"
cmp "$out/observations.json" "$out/repeat.json"
sha256sum "$out"/{observations.json,repeat.json,host.cc,instrumented.cc}
