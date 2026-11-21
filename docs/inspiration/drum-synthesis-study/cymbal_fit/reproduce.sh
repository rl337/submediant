#!/usr/bin/env bash
set -euo pipefail
# Exact Submediant code at 122cdc86719d0b819dd15e66b72bfa13ee4409f2.
# Python environment: Python 3.12, NumPy 2.3.5, SciPy 1.17.0.
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
src=${1:-"$here/../cymbal-study/current"}
refs=${2:-"$here/../cymbal_refs"}
out=${3:-"$here/rock"}
export OPENBLAS_NUM_THREADS=1
for v in hat crash ride; do
  python "$here/fit_current.py" "$v" --source "$src" --refs "$refs/raw_wav" --out "$out" --iters 27 \
    --independent "hhc=$refs/salamander/hihatClosed_OH_F_1.wav" \
    "hho=$refs/salamander/hihatOpen_OH_F_1.wav" \
    "crash=$refs/salamander/crash1_OH_FF_1.wav" "ride=$refs/salamander/ride1_OH_MP_1.wav"
done
python "$here/summarize.py" "$out"
if [[ "${PROBE:-0}" == "1" ]]; then
  for pair in 'hhc:hihatClosed_OH_F_1' 'hho:hihatOpen_OH_F_1' 'ride:ride1_OH_MP_1' 'crash:crash1_OH_FF_1'; do
    v=${pair%:*}; f=${pair#*:}
    python "$here/fit_band_probe.py" "$v" --refs "$refs/raw_wav" --out "$out" --iters 20 \
  \
    --independent "independent-heldout=$refs/salamander/$f.wav" \
      "matched-mic-check=$refs/raw_oh/${v}_vl2_rr1.wav"
  done
  python "$here/preset_pack.py" create "$out" "$out/experimental-kit-presets.json"
  alternate=$(mktemp -d)
  trap 'rm -rf "$alternate"' EXIT
  cp "$out/hhc-native-baseline.wav" "$out/hhc-native-fit.wav" "$alternate/"
  python "$here/fit_band_probe.py" hhc --refs "$refs/raw_wav" --out "$alternate" --iters 24 \
    --fit-extra "$refs/raw_oh/hhc_vl2_rr1.wav" \
    --independent "independent-heldout=$refs/salamander/hihatClosed_OH_F_1.wav"
  cp "$alternate/hhc-band-probe.wav" "$out/hhc-band-probe-balanced.wav"
  cp "$alternate/hhc-band-probe.json" "$out/hhc-band-probe-balanced.json"
  python "$here/preset_pack.py" create "$out" "$out/experimental-kit-presets-balanced.json" \
    --closed-hat-report "$out/hhc-band-probe-balanced.json"
  python "$here/heldout_more.py" "$out" "$refs/salamander" "$out/extra-heldout.json"
fi
