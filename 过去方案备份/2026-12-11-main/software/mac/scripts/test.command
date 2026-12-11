#!/bin/zsh
set -e
source "${0:A:h}/python-env.sh"
cd -- "$MAC_ROOT"
"$MAC_PYTHON" -m unittest discover -s tests -v
mkdir -p build
c++ -std=c++17 -O2 tests/check_crc.cpp -o build/check_crc
build/check_crc
