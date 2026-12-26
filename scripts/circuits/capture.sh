#!/bin/bash
# From the project root. Supply the parent of the three pinned Git checkouts and a fresh output directory.
set -euo pipefail
src=$1
out=$2
mkdir -p "$out"/{chowdsp_wdf,chowdsp_simd}
git -C "$src/chowdsp_wdf" show 1df5843aef2c8ba85ef2f8022bdc463c0cb0f1f1:single_include/chowdsp_wdf/chowdsp_wdf.h > "$out/chowdsp_wdf/chowdsp_wdf.h"
git -C "$src/WaveDigitalFilters" show f391774967fa29aa595de6b594077167a9502765:TR_808/HatResonator/src/HatResonatorWDF.h > "$out/hat.h"
git -C "$src/BYOD" show 1cf22b6ac802b9dc33cfc9f8dd6af5b3c3e40bc9:src/processors/modulation/scanner_vibrato/ScannerVibrato.cpp > "$out/scanner.cpp"
sed -n '/static constexpr auto o16/,/uiOptions.backgroundColour/{ /uiOptions.backgroundColour/!p; }' "$out/scanner.cpp" > "$out/tables.inc"
sed -n '/\/\/ invert right phase/,/\/\/ recompute mod mix data/p' "$out/scanner.cpp" > "$out/invert.inc"
# No SIMD or plugin framework needed for the scalar WDF. Expose capacitor states for observation and initialization.
touch "$out/chowdsp_simd/chowdsp_simd.h"
sed -i 's/^private:/public:/' "$out/hat.h"
g++ -std=c++17 -O2 -ffp-contract=off -I"$out" scripts/circuits/probe.cpp -o "$out/probe"
"$out/probe" > "$out/reference.txt"
"$out/probe" > "$out/repeat.txt"
cmp "$out/reference.txt" "$out/repeat.txt"
sha256sum "$out"/{reference.txt,scanner.cpp,hat.h,chowdsp_wdf/chowdsp_wdf.h}
