set -eu
# Run in a scratch directory containing unmodified production sources.
sed '1i void observe(double,double,double,double);
338a ::observe(fv,fh,yl,y);' grand-engine.cpp >tapped.cpp
g++ -std=c++20 -I. -O2 -pthread -ffunction-sections -fdata-sections -Wl,--gc-sections piezo.cpp tapped.cpp grand-model.cpp tuning.cpp fdlibm.cpp -o piezo
./piezo >p1
./piezo >p2
cmp p1 p2
sha256sum p1
