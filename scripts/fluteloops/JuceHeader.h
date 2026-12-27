// Only the headless types referenced from flute.h and flute.cpp.
#pragma once
#include <cmath>
#include <cstdlib>
#include <vector>
constexpr double double_Pi = 3.14159265358979323846;
namespace juce {
class Graphics {};
struct Component {
    virtual ~Component() = default;
    virtual void paint(Graphics&) = 0;
    virtual void resized() = 0;
};
}
#define JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR(x)
