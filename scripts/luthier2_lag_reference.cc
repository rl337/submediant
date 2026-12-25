// XA20, XA21, XA22, RE07, RE09, RE12 and RE13. Scalar measurements from the pinned Pajupilli concert flute.
#include "flute.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <stdexcept>
#include <string>

namespace {
constexpr int width = 48, count = 300*width;
using Trace = std::array<double, count>;
struct Attack { Trace pressure{}, output{}; };

Attack capture(int hiss, int aim, int seed, int ramp, int mm) {
  setenv("PJ_EDGE", hiss ? "4" : "0", 1);
  auto f = std::make_unique<pajupilli::Flute>();
  if (f->fs()!=48000) throw std::runtime_error("Unexpected rate");
  f->seed(seed);
  f->setHoles("ooooooooooooooooo");
  f->startFresh();
  pajupilli::Embouchure e;
  e.jetLen = mm*.001;
  e.y0 = aim*1e-6;
  e.tongue = 1;
  Attack a;
  for (int i=0; i<count; ++i) {
    if (i%24==0) {
      e.lung = 500*std::min(1., double(i)/(ramp*width));
      f->setEmbouchure(e);
    }
    float out;
    f->process(&out, 1);
    a.output[i] = out;
    a.pressure[i] = f->windowPressure();
  }
  return a;
}

void measure(const Trace& x, bool center, const Trace* residual=nullptr) {
  Trace energy{};
  for (int i=0; i<=count-width; ++i) {
    double mean=0, sum=0;
    for (int j=0; j<width; ++j) {
      double d=x[i+j]-mean;
      if (center) mean+=d/(j+1);
      sum+=d*(x[i+j]-mean);
      if (residual) sum+=(*residual)[i+j]*(*residual)[i+j];
    }
    energy[i]=sum;
  }
  double late=0;
  for (int i=count-100*width; i<count; i+=width) late+=energy[i]/100;
  if (!(late>0)) throw std::runtime_error("Silence");
  auto score = [&](int i) {
    return std::min({energy[i],energy[i+width],energy[i+2*width]})/late;
  };
  std::printf("[");
  for (int pct : {5,10,20}) {
    double level=pct*pct/10000.;
    std::array<int,width> times{};
    for (int phase=0; phase<width; ++phase) {
      int i=phase;
      while (i<=count-3*width && score(i)<=level) i+=width;
      if (i>count-3*width) throw std::runtime_error("No crossing");
      times[phase]=i;
    }
    auto bounds=std::minmax_element(times.begin(),times.end());
    int t=*bounds.first;
    if (!t) throw std::runtime_error("No left bracket");
    std::printf("%s[%d,%d,%d,%.16g,%.16g]",pct==5?"":",",times[0],t,*bounds.second,
                score(t-1)-level,score(t)-level);
  }
  std::printf("]");
}

int peak(const Trace& x) {
  double best=0;
  int hz=0;
  for (int f=100; f<=3000; f+=10) {
    double a=0,b=0;
    for (int i=count-100*width; i<count; ++i) {
      double phase=2*std::acos(-1.)*f*i/48000;
      a+=x[i]*std::cos(phase);
      b+=x[i]*std::sin(phase);
    }
    if (a*a+b*b>best) { best=a*a+b*b; hz=f; }
  }
  return hz;
}

// XA21. Use the dry crossing as a common origin for both window grids.
void residual_pair(int aim, int seed, int ramp) {
  auto dry=capture(0,aim,seed,ramp,6), wet=capture(4,aim,seed,ramp,6);
  if (dry.pressure!=wet.pressure) throw std::runtime_error("Unpaired pressure");
  Trace residual{};
  for (int i=0;i<count;++i) residual[i]=wet.output[i]-dry.output[i];
  auto power=[](const Trace& x,int start,int length) {
    double sum=0;
    for (int i=start;i<start+length;++i) sum+=x[i]*x[i];
    return sum/length;
  };
  double late=power(wet.output,count-100*width,100*width);
  double limit=.01*power(dry.output,count-100*width,100*width);
  int t=0;
  while (t<=count-3*width && (power(dry.output,t,width)<=limit ||
         power(dry.output,t+width,width)<=limit || power(dry.output,t+2*width,width)<=limit)) ++t;
  if (t<2*width || t+4*width>count || !(late>0)) throw std::runtime_error("Missing support");
  std::printf("[%d,%d,%d,%d,",aim,seed,ramp,t);
  measure(dry.output,false,&residual);
  for (int shift : {0,24}) {
    std::printf(",[");
    for (int j=-2;j<=2;++j) {
      int start=t+j*width+shift;
      double cross=0;
      for (int i=start;i<start+width;++i) cross+=dry.output[i]*residual[i];
      std::printf("%s[%.16g,%.16g,%.16g,%.16g]",j==-2?"":",",
                  power(dry.output,start,width)/late,power(residual,start,width)/late,
                  2*cross/(width*late),power(wet.output,start,width)/late);
    }
    std::printf("]");
  }
  std::printf("]");
}

void pair(int aim, int seed, int ramp, int mm, bool validation) {
  auto dry=capture(0,aim,seed,ramp,mm), wet=capture(4,aim,seed,ramp,mm);
  double delta=0, residual=0;
  for (int i=0;i<count;++i) {
    delta=std::max(delta,std::abs(dry.pressure[i]-wet.pressure[i]));
    residual+=std::pow(wet.output[i]-dry.output[i],2);
  }
  std::printf("[%d,%d,%d,%d,%.12g,%.12g,",aim,seed,ramp,mm,delta,std::sqrt(residual/count));
  measure(dry.pressure,true);
  std::printf(",");
  measure(dry.output,false);
  std::printf(",");
  measure(wet.output,false);
  if (validation) std::printf(",[%d,%d]",peak(dry.output),peak(wet.output));
  std::printf("]");
}
}

int main(int argc, char** argv) {
  if (argc!=2) return 2;
  const std::string mode(argv[1]);
  if (mode!="XA20" && mode!="RE07" && mode!="XA21" && mode!="RE09" && mode!="XA22" && mode!="RE12" && mode!="RE13") return 2;
  bool first=true;
  auto run=[&](auto seeds, auto ramps) {
    for (int aim : {0,100}) for (int seed : seeds) for (int ramp : ramps) for (int mm : {6,10}) {
      if (mode=="XA21" && mm==10) continue;
      if (!first) std::puts(",");
      first=false;
      if (mode=="XA21") residual_pair(aim,seed,ramp);
      else pair(aim,seed,ramp,mm,mode!="XA20");
    }
  };
  std::puts("[");
  if (mode=="XA20" || mode=="XA21") run(std::array{17,29},std::array{8,18,32,46,60});
  else if (mode=="RE07") run(std::array{131,167,211},std::array{10,16,24,34,40,48,56});
  else if (mode=="XA22") run(std::array{401,443,487,523,569,607},std::array{11,15,21,25,31,37,43,49,55});
  else if (mode=="RE12") run(std::array{641,683,727,773,811,853,907,953},std::array{9,13,17,23,27,33,39,45,51,57});
  else if (mode=="RE13") {
    std::array<int,24> seeds{};
    for (int i=0;i<24;++i) seeds[i]=1001+i;
    run(seeds,std::array{14,19,28,35,41,50,54});
  }
  else run(std::array{251,307,379},std::array{12,20,26,30,36,44,52,58});
  std::puts("\n]");
}
