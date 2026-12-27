set -eu
src=$1
dst=$2
sed -n '90,105p' "$src/ResonantFilter.cpp" > "$dst/calc.inc"
sed -n '53,73p' "$src/ResonantFilterProcs.h" > "$dst/proc.inc"
g++ -std=c++20 -O2 -ffp-contract=off -I"$dst" scripts/kick23/host.cpp -o "$dst/kick"
"$dst/kick" > "$dst/kick.f32"
