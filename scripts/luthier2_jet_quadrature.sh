#!/usr/bin/env bash
# Run at the repository root. Extract pinned sources into a fresh build directory.
set -euo pipefail
out=build/luthier2/XA24/prefix
mkdir -p build/luthier2/XA24
mkdir "$out" "$out/src"
rev=066976b4340ef19eb4c53dccdb098b36f41644bf
git -C "$PJ" ls-tree "$rev:src" | while read -r mode kind hash name; do
  if [[ "$kind" == blob ]]; then
    cp "$PJ/src/$name" "$out/src/$name"
    test "$(git hash-object "$out/src/$name")" = "$hash"
  fi
done
sed -e '15a void observeJet(double);' -e '726a observeJet(turb);' "$out/src/flute.cc" >"$out/instrumented.cc"
sed '/^int main()/,$d' scripts/luthier2_jet_turbulence.cc >"$out/prefix.inc"
g++ -std=c++17 -O2 -ffunction-sections -fdata-sections -I"$out" -I"$out/src" scripts/luthier2_jet_quadrature.cc "$out/instrumented.cc" "$out"/src/{tube,bore,designs,instruments}.cc -Wl,--gc-sections -o "$out/probe"
env -i "$out/probe" >"$out/observations.json"
env -i "$out/probe" >"$out/repeat.json"
cmp "$out/observations.json" "$out/repeat.json"
sha256sum "$out/observations.json"
