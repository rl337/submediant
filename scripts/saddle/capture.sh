#!/bin/bash
set -euo pipefail
umask 077
pj=$1
out=$2
phase=$3
rev=066976b4340ef19eb4c53dccdb098b36f41644bf
mkdir "$out"
mkdir "$out/src"
for src in "$pj"/src/*.{h,cc}; do
  name=${src##*/}
  test "$(git -C "$pj" rev-parse "$rev:src/$name")" = "$(git hash-object "$src")"
  cp "$src" "$out/src/"
done
sed -i 's/^ private:/ public:/' "$out/src/guitar.h"
g++ -std=c++20 -O2 -I"$out/src" scripts/saddle/probe.cpp "$out"/src/{guitar,maqam}.cc -o "$out/probe"
for pass in original repeat; do
  mkdir "$out/$pass"
  take(){
    env -i "$out/probe" "$1" "$2" "$3" >"$out/$pass/$1-$2-$3.f32" 2>>"$out/$pass/coordinates.txt"
  }
  case "$phase" in
    geometry)
      for s in {1..6};do
        for f in 0 6 12; do take "$s" "$f" 130; take "$s" "$f" 91; done
        take "$s" 18 130
      done;;
    transfer)
      for pair in 2-0 1-13 3-3 2-11 4-1 3-10 5-1 4-11 6-2;do take "${pair%-*}" "${pair#*-}" 130;done;;
    *) exit 2;;
  esac
done
diff -qr "$out/original" "$out/repeat"
sha256sum "$out"/{probe,src/guitar.h,original/coordinates.txt}
