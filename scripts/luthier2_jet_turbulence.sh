#!/usr/bin/env bash
# Run at the repository root, PJ pointing to the pinned external checkout.
set -eu
out=build/luthier2/XA23
mkdir -p "$out"
rev=066976b4340ef19eb4c53dccdb098b36f41644bf
test "$(git -C "$PJ" rev-parse HEAD)" = "$rev"
git -C "$PJ" show "$rev:src/flute.cc" | sed -e '15a void observeJet(double);' -e '726a observeJet(turb);' >"$out/instrumented.cc"
g++ -std=c++17 -O2 -ffunction-sections -fdata-sections -I"$PJ/src" scripts/luthier2_jet_turbulence.cc "$out/instrumented.cc" "$PJ"/src/{tube,bore,designs,instruments}.cc -Wl,--gc-sections -o "$out/capture"
python3 - <<'PY' >"$out/keys"
import json
from pathlib import Path
for grid in ('xa20','re07','re09','xa22','re12','re13'):
    for aim,seed,ramp,edge,*_ in json.loads(Path('src/submediant/data/luthier',grid+'-pajupilli.json').read_bytes()):
        if edge == 6:
            print(aim,seed,ramp)
PY
env -i "$out/capture" <"$out/keys" >"$out/observations.json"
env -i "$out/capture" <"$out/keys" >"$out/repeat.json"
cmp "$out/observations.json" "$out/repeat.json"
sha256sum "$out/observations.json"
