#pragma once
#include <array>
#include <algorithm>
#include <cmath>
#include <cstdlib>
namespace juce {
template<class T> T jmin(T a,T b){return std::min(a,b);}
template<class T> T jmax(T a,T b){return std::max(a,b);}
template<class T> T jlimit(T a,T b,T x){return std::clamp(x,a,b);}
}
