#!/usr/bin/env bash
# Run at repository root. Supply the four pinned checkouts and verified table.
set -euo pipefail
umask 077
root=${1:?path to REF15 build inputs}
out=${2:?new private capture directory}
pin() { test "$(git -C "$root/$1" rev-parse HEAD)" = "$2"; }
pin ResonantGand 1f0ba8f7daed7e1bf708101642479e5c3047859d
pin pajupilli 066976b4340ef19eb4c53dccdb098b36f41644bf
pin DustyTable 95db756f1563b50ee120641cd7686458130ffbd2
pin pms e788369a3627d0229de073af0173968975e3efc7
table=${GRAND_TABLE:-"$root/generated"}
echo "33ad70bf067d07240dc4f6c95b2ce9f4e33397b9d9668610b1151c35d99641cb  $table/instrument.inc" | sha256sum -c -
mkdir "$out"
g++ -std=c++20 -O2 -pthread -I"$table" -I"$root/ResonantGand/include" \
  -I"$root/pajupilli/src" -I"$root/DustyTable/Source" scripts/luthier2_holdout.cc \
  "$root/ResonantGand/src"/{piano,board,flight}.cpp "$root/pajupilli/src"/{guitar,maqam}.cc \
  "$root/DustyTable/Source/dsp"/{Mechanics,VinylEngine}.cpp -o "$out/host"
rustc --edition=2021 --crate-name pms_education --crate-type rlib -C opt-level=2 \
  "$root/pms/src/lib.rs" -o "$out/libpms_education.rlib"
rustc --edition=2021 -C opt-level=2 "$root/pms/src/main.rs" \
  --extern "pms_education=$out/libpms_education.rlib" -o "$out/cello"
for pass in original repeat; do
  dir="$out/$pass"
  mkdir "$dir"
  for pair in 60-76 55-76 67-76 60-48 60-104; do
    "$out/host" piano "${pair%-*}" "${pair#*-}" >"$dir/piano-$pair.f32"
  done
  for course in {1..6}; do "$out/host" pluck "$course" 0 >"$dir/pluck-$course.f32"; done
  for rpm in 0 1; do "$out/host" surface "$rpm" 0 >"$dir/surface-$rpm.f32"; done
  for pitch in {50..54}; do
    "$out/cello" render --instrument cello --note "$pitch" --dur 1 --players 1 \
      --vib 0 --ambience 0 --out "$dir/bow-$pitch.wav"
  done
done
for file in "$out"/original/*; do cmp "$file" "$out/repeat/${file##*/}"; done
