// Only the scalar processor is built. No GUI, plugin or JUCE runtime.
#pragma once
#include <atomic>
#include <cmath>
#include <cstdlib>
#include <string>
#include <vector>
#define JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR(T)
#define jassertfalse std::abort()
namespace juce {
using String = std::string;
template<class T> struct MathConstants { static constexpr T pi = T(3.141592653589793); };
}
