// Local dry quadrature sums and independent direct wet coefficients for the first 6 ms.
#pragma once
#include <cmath>
#include <cstdio>

template<class Velocity>
void quadrature(const Velocity& dry, const Velocity& wet) {
    constexpr int width=48, length=288;
    const long double omega=2*std::acos(-1.L)*1310/48000;
    long double cc=0, ss=0, cs=0, x=0, y=0;
    std::printf("[");
    for (int j=0;j<length;j+=width) {
      double total=0, power=0, local_x=0, local_y=0;
      for (int i=j;i<j+width;++i) {
        total+=dry[i];
        power+=dry[i]*dry[i];
        local_x+=dry[i]*std::cos(double(omega)*(i-j));
        local_y+=dry[i]*std::sin(double(omega)*(i-j));
        auto c=std::cos(omega*i), s=std::sin(omega*i);
        cc+=c*c;
        ss+=s*s;
        cs+=c*s;
        x+=wet[i]*c;
        y+=wet[i]*s;
      }
      std::printf("%s[%.17g,%.17g,%.17g,%.17g]",j?",":"",total,power,local_x,local_y);
    }
    long double det=cc*ss-cs*cs;
    std::printf("],[%.17g,%.17g]",double((x*ss-y*cs)/det),double((y*cc-x*cs)/det));
}
