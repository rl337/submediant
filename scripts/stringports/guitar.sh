set -eu
mkdir "$2/guitar"
cp "$1"/src/*.{h,cc} "$2/guitar"
sed -i -e '1i extern float externalY, externalZ, observedY, observedZ; extern bool isolate;' -e '/The body under the bridge: each/i\  if (isolate) { fy=externalY; fz=externalZ; } observedY=fy; observedZ=fz;' "$2/guitar/guitar.cc"
g++ -std=c++20 -O2 -I"$2/guitar" scripts/stringports/guitar.cpp "$2"/guitar/{guitar,maqam}.cc -o "$2/host"
env -i "$2/host" >"$2/guitar.txt"
env -i "$2/host" >"$2/guitar.repeat"
cmp "$2/guitar.txt" "$2/guitar.repeat"
