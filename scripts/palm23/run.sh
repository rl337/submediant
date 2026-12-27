#!/bin/bash
# Run with the five pinned sources in the working directory.
set -eu
cat >Tao.h <<'HEADER'
#pragma once
#include <iostream>
class TaoAccessPoint;
struct Tao {
    struct { bool active=false; void displayAccessPoint(TaoAccessPoint&) {} } graphicsEngine;
};
HEADER
sed -n '627,662p;786,805p' TaoInstrument.cc > dynamics.inc
g++ -std=c++14 -O2 -I. "$(dirname "$0")/host.cpp" TaoAccessPoint.cc TaoCell.cc -o probe
./probe > original.txt
