#!/bin/bash
set -eu
# Run in a disposable directory. Argument is the absolute NESS src directory.
src=$1
host=$(dirname "$0")/network.cpp
gcc -O2 -I"$src/lib" -c "$src"/lib/{arralloc,csrmatrix,banded,pcg}.c
g++ -O2 -std=c++17 -I"$src" -I"$src/lib" "$host" "$src"/{GuitarString,Connection,ConnectionZero,ConnectionP2P,GlobalSettings,SettingsManager,Logger,Component,Component1D,Input,Profiler,Task,TaskWholeComponent,TaskWholeConnection,MathUtil,BreakpointFunction}.cpp *.o -o pair
./pair > pair.txt
