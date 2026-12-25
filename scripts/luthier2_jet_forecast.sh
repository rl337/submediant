#!/usr/bin/env bash
# Reuse the historical crossing meter without recompiling unrelated lag studies.
set -euo pipefail
out=build/luthier2/RE14
mkdir -p "$out"
rev=066976b4340ef19eb4c53dccdb098b36f41644bf
test "$(git -C "$PJ" rev-parse HEAD)" = "$rev"
git -C "$PJ" show "$rev:src/flute.cc" | sed -e '15a void observeJet(double);' -e '726a observeJet(turb);' >"$out/instrumented.cc"
sed -n '/^void measure(/,/^}/p' scripts/luthier2_lag_reference.cc >"$out/crossings.inc"
g++ -std=c++17 -O2 -ffunction-sections -fdata-sections -I"$PJ/src" -I"$out" scripts/luthier2_jet_forecast.cc "$out/instrumented.cc" "$PJ"/src/{tube,bore,designs,instruments}.cc -Wl,--gc-sections -o "$out/capture"
env -i "$out/capture" >"$out/observations.json"
env -i "$out/capture" >"$out/repeat.json"
cmp "$out/observations.json" "$out/repeat.json"
sha256sum "$out/observations.json"
