#!/usr/bin/env bash
# RE29/30. From the project root, set PJ to the pinned Pajupilli checkout.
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
sed -e '15a void tap(double,double,double,double,double,double,double,double);' \
    -e '811a tap(turb,jIn/(w*c),x1/(w*c),pOld,2*x0-pOld,bore_.s.p()[ec_+1],bore_.s.u()[ec_],bore_.interfaceArea(ec_));' \
    "$out/src/flute.cc" >"$out/instrumented.cc"
base=dec7828bb17822aa3d16089fbd4f3302c4fe4e70
git show "$base:scripts/luthier2_jet_forecast.cc" | sed -e '/^#include "crossings.inc"/,$d' \
    -e 's/std::array<double,cutoff> prefix{}/std::array<double,cutoff> jet{}, incoming{}, balance{}, next{}, other{}, flow{}, area{}/' | sed -e 's/double ramp) {/double ramp, int duration) {/' -e 's/i<count;/i<duration;/' >"$out/host.cc"
git show "$base:scripts/luthier2_lag_reference.cc" | sed -n '/^void measure(/,/^}/p' >| sed -e 's/double ramp) {/double ramp, int duration) {/' -e 's/i<count;/i<duration;/' >"$out/host.cc"
cat >| sed -e 's/double ramp) {/double ramp, int duration) {/' -e 's/i<count;/i<duration;/' >"$out/host.cc" <<'CPP'
using Prefix = std::array<double,cutoff>;
const long double omega = 2*std::acos(-1.L)*1310/48000;

void moments(const Prefix& signal) {
  std::printf(",[");
  for (int j=0;j<cutoff;j+=width) {
    double total=0, power=0, x=0, y=0;
    for (int i=j;i<j+width;++i) {
      total+=signal[i];
      power+=signal[i]*signal[i];
      x+=signal[i]*std::cos(double(omega)*(i-j));
      y+=signal[i]*std::sin(double(omega)*(i-j));
    }
    std::printf("%s[%.17g,%.17g,%.17g,%.17g]",j?",":"",total,power,x,y);
  }
  std::printf("]");
}

struct Fit { long double cosine, sine, rms; };

Fit direct(const Prefix& signal, int first, int end) {
  long double cc=0, ss=0, cs=0, x=0, y=0, energy=0;
  for (int i=first;i<end;++i) {
    const long double c=std::cos(omega*i), s=std::sin(omega*i), v=signal[i];
    cc+=c*c;
    ss+=s*s;
    cs+=c*s;
    x+=v*c;
    y+=v*s;
    energy+=v*v;
  }
  const long double det=cc*ss-cs*cs;
  return {(x*ss-y*cs)/det,(y*cc-x*cs)/det,std::sqrt(energy/(end-first))};
}

void target(const Prefix& signal) {
  const Fit first=direct(signal,0,cutoff/2), last=direct(signal,cutoff/2,cutoff);
  const Fit all=direct(signal,0,cutoff);
  const auto initial=std::hypot(first.cosine,first.sine);
  if (!(initial>1e-12L && std::hypot(all.cosine,all.sine)>1e-12L))
    throw std::runtime_error("Unresolved growth or phase");
  const auto growth=std::hypot(last.cosine,last.sine)/initial;
  std::printf(",[%.17g,%.17g,%.17g,%.17g]",double(all.cosine),double(all.sine),
              double(all.rms),double(growth));
}
}

namespace pajupilli {
void tap(double jet,double incoming,double load,double old,double next,double other,double flow,double area) {
  const int i=calls++;
  if (i>=cutoff) return;
  active->jet[i]=jet;
  active->incoming[i]=incoming;
  active->balance[i]=(next-old)*.5+load;
  active->next[i]=next;
  active->other[i]=other;
  active->flow[i]=flow;
  active->area[i]=area;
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
    capture(dry,0,aim,seed,ramp,fresh ? count : cutoff);
    capture(wet,4,aim,seed,ramp,fresh ? count : cutoff);
    if (dry.pressure!=wet.pressure || dry.jet!=wet.jet || dry.incoming!=wet.incoming)
      throw std::runtime_error("Unpaired attacks");
    double residual=0;
    for (int i=0;i<cutoff;++i) {
      if (float(dry.next[i])!=dry.pressure[i] || !std::isfinite(dry.balance[i]))
        throw std::runtime_error("Wrong pressure tap");
      residual=std::max(residual,std::abs(dry.incoming[i]-wet.balance[i]));
    }
    std::printf("%s[%d,%d,%.17g",first?"":",\n",aim,seed,ramp);
    first=false;
    moments(dry.jet);
    moments(dry.incoming);
    target(wet.jet);
    target(wet.balance);
    std::printf(",%.17g",residual);
    if(dry.other!=wet.other || dry.flow!=wet.flow || dry.area!=wet.area)
      throw std::runtime_error("Different face");
    Prefix back{};
    double a=0, b=0, c=0;
    std::printf(",%.17g,[",dry.area[0]);
    for(int i=0;i<cutoff;++i){
      if(dry.area[i]!=dry.area[0]) throw std::runtime_error("Moving grid");
      double p=float(dry.next[i]), d=(p+dry.other[i])*.5;
      std::printf("%s[%.17g,%.17g,%.17g]", i?",":"",p,dry.other[i],dry.flow[i]);
      double curvature=1.5*d-3.5*c+2.5*b-.5*a;
      back[i]=.25*(d+c)-(1+1/(.975*.975))*curvature/16-.5*1.18*349.5/dry.area[i]*dry.flow[i];
      a=b;b=c;c=d;
    }
    std::printf("]");
    moments(back);
    target(back);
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
