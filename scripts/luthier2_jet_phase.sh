#!/usr/bin/env bash
# Reuse XA24's pinned and instrumented sources, after running its capture script.
set -euo pipefail
src=build/luthier2/XA24/prefix
out=build/luthier2/RE18/phase
mkdir -p build/luthier2/RE18
mkdir "$out"
cmp "$src/observations.json" src/submediant/data/luthier/xa24-pajupilli.json
sed -n '/^void measure(/,/^}/p' scripts/luthier2_lag_reference.cc >"$out/crossings.inc"
sed '/^void pair(/,/^}/d; /^int main()/,$d' scripts/luthier2_jet_forecast.cc >"$out/capture.inc"
g++ -std=c++17 -O2 -ffunction-sections -fdata-sections -I"$out" -I"$src/src" scripts/luthier2_jet_phase.cc "$src/instrumented.cc" "$src"/src/{tube,bore,designs,instruments}.cc -Wl,--gc-sections -o "$out/probe"
python3 - <<'PY' >"$out/keys"
import json
from pathlib import Path
from itertools import product
for name in ('xa23','re14-re15'):
    for row in json.loads(Path(f'src/submediant/data/luthier/{name}-pajupilli.json').read_bytes()):
        print(*row[:3],0)
for start,ramps in ((1301,[18.25,26.25,34.25,42.25,50.25]),(1401,[16.75,24.75,32.75,40.75,48.75,56.75])):
    for key in product((0,100),range(start,start+64),ramps):
        print(*key,1)
PY
env -i "$out/probe" <"$out/keys" >"$out/observations.json"
env -i "$out/probe" <"$out/keys" >"$out/repeat.json"
cmp "$out/observations.json" "$out/repeat.json"
sha256sum "$out/observations.json"
