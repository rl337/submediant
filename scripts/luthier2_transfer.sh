#!/usr/bin/env bash
# Pinned R01 hosts, fresh pitches, course and velocity controls.
set -euo pipefail
umask 077
root=${1:?REF15 inputs}
out=${2:?new private outputs}
bash scripts/luthier2_holdout.sh "$root" "$out"
for pass in original repeat; do
  for pair in 48-76 57-76 63-76 72-76 60-32 60-116; do
    "$out/host" piano "${pair%-*}" "${pair#*-}" >"$out/$pass/piano-$pair.f32"
  done
  for pair in 1-12 2-7 3-2 2-2 2-4 2-9; do
    "$out/host" pluck "${pair%-*}" "${pair#*-}" >"$out/$pass/pluck-$pair.f32"
  done
done
for file in "$out"/original/*; do cmp "$file" "$out/repeat/${file##*/}"; done
